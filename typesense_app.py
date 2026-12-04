"""TypeSense local grammar correction desktop application for Windows."""
from __future__ import annotations

import os
import queue
import re
import sys
import threading
import ctypes
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import uiautomation as automation
from pynput import keyboard
from PySide6.QtCore import QObject, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication, QFrame, QLabel, QPushButton, QVBoxLayout, QWidget


ROOT = Path(__file__).resolve().parent
MODEL_DIR = ROOT / "models" / "gec-t5_small"
QUIET_PAUSE_MS = 750
PUNCTUATION_PAUSE_MS = 240
MAX_SENTENCE_CHARS = 900
MAX_DOCUMENT_CHARS = 12000
SUPPORTED_CONTROL_TYPES = {"EditControl", "DocumentControl", "ComboBoxControl"}

# Keep UIA calls short: the app only probes a field after a typing pause.
automation.OPERATION_WAIT_TIME = 0.05
automation.TIME_OUT_SECOND = 0.35


@dataclass
class TargetSnapshot:
    """Volatile reference to one exact accessible sentence and its document."""

    control: object
    value_pattern: Optional[object]
    text_pattern: Optional[object]
    process_id: int
    runtime_id: tuple[int, ...]
    original: str
    document_value: str
    range_start: int
    range_end: int


def _identity(control: object) -> tuple[int, tuple[int, ...]]:
    return int(control.ProcessId), tuple(control.Element.GetRuntimeId())


def _control_text(control: object, value_pattern: Optional[object], text_pattern: Optional[object]) -> Optional[str]:
    """Read an edit value using whichever UIA text interface it supports."""
    if text_pattern is not None:
        try:
            value = text_pattern.DocumentRange.GetText(MAX_DOCUMENT_CHARS + 1)
            if value is not None:
                return value
        except Exception:
            pass
    try:
        if value_pattern is not None and not value_pattern.IsReadOnly:
            return value_pattern.Value
    except Exception:
        return None
    return None


def _single_sentence_value(value: Optional[str]) -> Optional[str]:
    if not value or len(value) > MAX_SENTENCE_CHARS:
        return None
    sentence = value.rstrip("\r\n")
    trailing = value[len(sentence):]
    if (
        not sentence
        or trailing not in ("", "\r", "\n", "\r\n")
        or "\n" in sentence
        or "\r" in sentence
        or sentence != sentence.strip()
    ):
        return None
    if len(list(re.finditer(r"[.!?](?:\s|$)", sentence))) > 1:
        return None
    return sentence


def _sentence_at_caret(value: str, caret: int) -> Optional[tuple[str, int, int]]:
    """Find only the sentence containing the current collapsed caret."""
    if not value or len(value) > MAX_DOCUMENT_CHARS or not 0 <= caret <= len(value):
        return None
    separators = re.finditer(r"[.!?](?=[ \t\r\n]|$)[ \t]*|[\r\n]+", value)
    start = 0
    spans: list[tuple[int, int, int]] = []
    for match in separators:
        end = match.start() + 1 if match.group(0)[0] in ".!?" else match.start()
        spans.append((start, end, match.end()))
        start = match.end()
    spans.append((start, len(value), len(value)))

    for raw_start, raw_end, after_separator in spans:
        start = raw_start
        end = raw_end
        while start < end and value[start].isspace():
            start += 1
        while end > start and value[end - 1].isspace():
            end -= 1
        if start == end:
            continue
        # Include the whitespace immediately after a terminator when deciding
        # which sentence the caret belongs to, but never include it in the edit.
        if start <= caret <= after_separator:
            candidate = value[start:end]
            if len(candidate) <= MAX_SENTENCE_CHARS and _single_sentence_value(candidate):
                return candidate, start, end
    # If Enter moved the caret onto a new empty line immediately after a
    # completed sentence, keep that preceding sentence as the active target.
    if not value[caret:].strip():
        for raw_start, raw_end, _ in reversed(spans):
            start = raw_start
            end = raw_end
            while start < end and value[start].isspace():
                start += 1
            while end > start and value[end - 1].isspace():
                end -= 1
            if start < end and end <= caret and not value[end:caret].strip():
                candidate = value[start:end]
                if len(candidate) <= MAX_SENTENCE_CHARS and _single_sentence_value(candidate):
                    return candidate, start, end
    return None


def _sentence_at_document_tail(value: str) -> Optional[tuple[str, int, int]]:
    """Use the trailing sentence when a focused editor exposes no caret range."""
    return _sentence_at_caret(value, len(value))


class _GUITHREADINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("hwndActive", wintypes.HWND),
        ("hwndFocus", wintypes.HWND),
        ("hwndCapture", wintypes.HWND),
        ("hwndMenuOwner", wintypes.HWND),
        ("hwndMoveSize", wintypes.HWND),
        ("hwndCaret", wintypes.HWND),
        ("rcCaret", wintypes.RECT),
    ]


def _caret_offset_from_windows(control: object, document_value: str) -> Optional[int]:
    """Read a collapsed caret offset from standard Edit/RichEdit controls."""
    try:
        if len(document_value.encode("utf-16-le")) // 2 != len(document_value):
            return None
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        user32.GetWindowThreadProcessId.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.DWORD))
        user32.GetWindowThreadProcessId.restype = wintypes.DWORD
        user32.GetGUIThreadInfo.argtypes = (wintypes.DWORD, ctypes.POINTER(_GUITHREADINFO))
        user32.GetGUIThreadInfo.restype = wintypes.BOOL
        user32.SendMessageW.argtypes = (
            wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t
        )
        user32.SendMessageW.restype = ctypes.c_ssize_t

        target = control
        hwnd = 0
        for _ in range(8):
            if target is None:
                break
            hwnd = int(target.NativeWindowHandle or 0)
            if hwnd:
                break
            target = target.GetParentControl()
        if not hwnd:
            return None
        owner_pid = wintypes.DWORD()
        thread_id = user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner_pid))
        if not thread_id or owner_pid.value != int(control.ProcessId):
            return None
        info = _GUITHREADINFO()
        info.cbSize = ctypes.sizeof(info)
        if not user32.GetGUIThreadInfo(thread_id, ctypes.byref(info)) or not info.hwndCaret:
            return None
        caret_pid = wintypes.DWORD()
        if user32.GetWindowThreadProcessId(info.hwndCaret, ctypes.byref(caret_pid)) != thread_id:
            return None
        selection_start = wintypes.DWORD()
        selection_end = wintypes.DWORD()
        start_ptr = ctypes.cast(ctypes.byref(selection_start), ctypes.c_void_p).value or 0
        end_ptr = ctypes.cast(ctypes.byref(selection_end), ctypes.c_void_p).value or 0
        user32.SendMessageW(info.hwndCaret, 0x00B0, start_ptr, end_ptr)  # EM_GETSEL
        if selection_start.value != selection_end.value:
            return None
        # Unsupported controls leave the out parameters at zero. Treat that as
        # unavailable rather than guessing that the caret is at document start.
        if selection_end.value == 0 and document_value:
            return None
        if selection_end.value > len(document_value):
            return None
        return int(selection_end.value)
    except Exception:
        return None


def _extract_single_sentence() -> Optional[tuple[str, TargetSnapshot]]:
    """Read only the sentence at the caret in a focused, non-password field.

    Some editors (including current Windows Notepad) report a paragraph or
    text child as focused rather than the editable document itself. Walk a
    short way up the UIA tree to find the value-bearing edit control.
    """
    try:
        control = automation.GetFocusedControl()
        for _ in range(8):
            if control is None or control.IsPassword:
                return None
            if (
                int(control.ProcessId) != os.getpid()
                and control.ControlTypeName in SUPPORTED_CONTROL_TYPES
            ):
                try:
                    value_pattern = control.GetPattern(automation.PatternId.ValuePattern)
                    if value_pattern is not None and value_pattern.IsReadOnly:
                        value_pattern = None
                except Exception:
                    value_pattern = None
                try:
                    text_pattern = control.GetPattern(automation.PatternId.TextPattern)
                except Exception:
                    text_pattern = None
                value = _control_text(control, value_pattern, text_pattern)
                document_value = None
                if text_pattern is not None:
                    try:
                        document_value = text_pattern.DocumentRange.GetText(MAX_DOCUMENT_CHARS + 1)
                    except Exception:
                        text_pattern = None
                        value = _control_text(control, value_pattern, None)
                if value and len(value) <= MAX_DOCUMENT_CHARS and text_pattern is not None:
                    document = text_pattern.DocumentRange
                    if document_value is None:
                        control = control.GetParentControl()
                        continue
                    try:
                        if value_pattern is not None and value_pattern.Value != document_value:
                            value_pattern = None
                    except Exception:
                        value_pattern = None
                    # A one-sentence document is unambiguous even when a UIA
                    # provider does not expose a reliable caret range. Avoid
                    # making correction detection depend on caret geometry.
                    single_sentence = _single_sentence_value(document_value)
                    if single_sentence is not None:
                        process_id, runtime_id = _identity(control)
                        snapshot = TargetSnapshot(
                            control, value_pattern, text_pattern, process_id, runtime_id,
                            single_sentence, document_value, 0, len(single_sentence),
                        )
                        return single_sentence, snapshot
                    # Prefer the native caret offset. Some Notepad UIA providers
                    # return a stale text selection after an earlier correction.
                    caret_offset = _caret_offset_from_windows(control, document_value)
                    found = (
                        _sentence_at_caret(document_value, caret_offset)
                        if caret_offset is not None else None
                    )
                    if found is None:
                        found = _sentence_at_document_tail(document_value)
                    if found is None:
                        control = control.GetParentControl()
                        continue
                    sentence, range_start, range_end = found
                    process_id, runtime_id = _identity(control)
                    snapshot = TargetSnapshot(
                        control, value_pattern, text_pattern, process_id, runtime_id,
                        sentence, document_value, range_start, range_end,
                    )
                    return sentence, snapshot
                elif value_pattern is not None:
                    sentence = _single_sentence_value(value)
                    if sentence is not None:
                        process_id, runtime_id = _identity(control)
                        snapshot = TargetSnapshot(
                            control, value_pattern, None, process_id, runtime_id,
                            sentence, value, 0, len(sentence),
                        )
                        return sentence, snapshot
                    caret_offset = _caret_offset_from_windows(control, value)
                    found = _sentence_at_caret(value, caret_offset) if caret_offset is not None else None
                    if found is None:
                        found = _sentence_at_document_tail(value)
                    if found is not None:
                        sentence, range_start, range_end = found
                        process_id, runtime_id = _identity(control)
                        snapshot = TargetSnapshot(
                            control, value_pattern, None, process_id, runtime_id,
                            sentence, value, range_start, range_end,
                        )
                        return sentence, snapshot
            control = control.GetParentControl()
    except Exception:
        # Unsupported UIA controls and transient focus changes fail closed.
        return None
    return None


class InferenceThread(QThread):
    ready = Signal(bool)
    result = Signal(int, str)

    def __init__(self) -> None:
        super().__init__()
        self.requests: queue.Queue[Optional[tuple[int, str]]] = queue.Queue()
        self.stopping = threading.Event()

    def submit(self, request_id: int, sentence: str) -> None:
        # Keep at most the newest pending request; sentence text exists only in RAM.
        while True:
            try:
                self.requests.get_nowait()
            except queue.Empty:
                break
        self.requests.put((request_id, sentence))

    def stop(self) -> None:
        self.stopping.set()
        self.requests.put(None)

    def run(self) -> None:
        try:
            import torch
            from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

            if not (MODEL_DIR / "config.json").is_file() or not (MODEL_DIR / "pytorch_model.bin").is_file():
                self.ready.emit(False)
                return
            torch.set_num_threads(max(1, min(4, torch.get_num_threads())))
            tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR, local_files_only=True)
            model = AutoModelForSeq2SeqLM.from_pretrained(MODEL_DIR, local_files_only=True)
            model.eval()
        except Exception:
            self.ready.emit(False)
            return

        self.ready.emit(True)
        while not self.stopping.is_set():
            try:
                item = self.requests.get(timeout=0.15)
            except queue.Empty:
                continue
            if item is None:
                break
            request_id, sentence = item
            try:
                encoded = tokenizer("gec: " + sentence, return_tensors="pt", truncation=True, max_length=128)
                with torch.inference_mode():
                    generated = model.generate(
                        **encoded,
                        max_new_tokens=128,
                        num_beams=5,
                        early_stopping=True,
                    )
                corrected = tokenizer.decode(generated[0], skip_special_tokens=True).strip()
                self.result.emit(request_id, corrected)
            except Exception:
                self.result.emit(request_id, "")


class ActivitySignals(QObject):
    typing = Signal(bool)


class TypeSenseWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("TypeSense")
        self.setMinimumWidth(360)
        self.setMaximumWidth(420)
        self.setWindowFlag(Qt.WindowStaysOnTopHint, False)

        self.signals = ActivitySignals()
        self.signals.typing.connect(self.on_typing_activity)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.check_sentence)
        self.worker = InferenceThread()
        self.worker.ready.connect(self.on_model_ready)
        self.worker.result.connect(self.on_inference_result)
        self.worker.start()

        self.listener: Optional[keyboard.Listener] = None
        self.model_ready = False
        self.busy = False
        self.pending_check = False
        self.request_id = 0
        self.target: Optional[TargetSnapshot] = None
        self._build_ui()
        self._start_keyboard_activity_listener()

    def _build_ui(self) -> None:
        self.setStyleSheet("""
            QWidget { background: #f7f8fa; color: #20242b; font-family: Segoe UI; }
            QLabel#brand { font-size: 22px; font-weight: 700; }
            QLabel#status { color: #25824d; font-size: 12px; font-weight: 600; }
            QLabel#eyebrow { color: #5b6470; font-size: 10px; font-weight: 700; letter-spacing: 1px; }
            QLabel#body { color: #38404a; font-size: 13px; }
            QFrame#suggestion { background: white; border: 1px solid #d9dee5; border-radius: 8px; }
            QPushButton { border: 0; border-radius: 6px; padding: 8px 16px; font-weight: 600; }
            QPushButton#accept { background: #1769e0; color: white; }
            QPushButton#dismiss { background: #e7eaf0; color: #20242b; }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)

        header = QWidget(self)
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(2)
        brand = QLabel("TypeSense")
        brand.setObjectName("brand")
        status = QLabel("Enabled")
        status.setObjectName("status")
        header_layout.addWidget(brand)
        header_layout.addWidget(status)
        layout.addWidget(header)

        usage = QLabel("USER TYPES IN ANY SUPPORTED APP")
        usage.setObjectName("eyebrow")
        layout.addWidget(usage)

        self.pause_label = QLabel("Detect sentence pause")
        self.pause_label.setObjectName("body")
        layout.addWidget(self.pause_label)

        self.suggestion_panel = QFrame(self)
        self.suggestion_panel.setObjectName("suggestion")
        panel_layout = QVBoxLayout(self.suggestion_panel)
        panel_layout.setContentsMargins(12, 12, 12, 12)
        panel_layout.setSpacing(8)

        original_title = QLabel("Original sentence")
        original_title.setObjectName("eyebrow")
        self.original_label = QLabel()
        self.original_label.setObjectName("body")
        self.original_label.setWordWrap(True)
        correction_title = QLabel("SUGGESTED CORRECTION")
        correction_title.setObjectName("eyebrow")
        self.correction_label = QLabel()
        self.correction_label.setObjectName("body")
        self.correction_label.setWordWrap(True)

        buttons = QWidget(self.suggestion_panel)
        from PySide6.QtWidgets import QHBoxLayout
        button_layout = QHBoxLayout(buttons)
        button_layout.setContentsMargins(0, 2, 0, 0)
        button_layout.addStretch(1)
        self.accept_button = QPushButton("Accept")
        self.accept_button.setObjectName("accept")
        self.dismiss_button = QPushButton("Dismiss")
        self.dismiss_button.setObjectName("dismiss")
        self.accept_button.clicked.connect(self.accept_correction)
        self.dismiss_button.clicked.connect(self.dismiss_correction)
        button_layout.addWidget(self.accept_button)
        button_layout.addWidget(self.dismiss_button)

        panel_layout.addWidget(original_title)
        panel_layout.addWidget(self.original_label)
        panel_layout.addWidget(correction_title)
        panel_layout.addWidget(self.correction_label)
        panel_layout.addWidget(buttons)
        layout.addWidget(self.suggestion_panel)
        self.suggestion_panel.hide()
        self.adjustSize()

    def _start_keyboard_activity_listener(self) -> None:
        def on_press(key: keyboard.Key | keyboard.KeyCode) -> None:
            # The hook never records or forwards key values. It emits only a
            # transient punctuation flag to select the debounce interval.
            try:
                is_terminator = isinstance(key, keyboard.KeyCode) and key.char in ".!?"
            except Exception:
                is_terminator = False
            self.signals.typing.emit(is_terminator)

        try:
            self.listener = keyboard.Listener(on_press=on_press)
            self.listener.start()
        except Exception:
            self.listener = None
            self.pause_label.setText("Keyboard monitoring unavailable")

    def on_model_ready(self, ok: bool) -> None:
        self.model_ready = ok
        if not ok:
            self.pause_label.setText("Local model unavailable")

    def on_typing_activity(self, punctuation: bool) -> None:
        self.timer.start(PUNCTUATION_PAUSE_MS if punctuation else QUIET_PAUSE_MS)

    def check_sentence(self) -> None:
        if not self.model_ready:
            return
        if self.suggestion_panel.isVisible():
            # Keep accepting typing while a suggestion is shown. If the source
            # field changed, discard that stale suggestion and inspect the new
            # sentence after the usual pause.
            if self.target is not None and self._target_still_matches(self.target):
                return
            self._clear_suggestion()
        if self.busy:
            self.pending_check = True
            return
        captured = _extract_single_sentence()
        if captured is None:
            return
        sentence, snapshot = captured
        self.request_id += 1
        self.target = snapshot
        self.busy = True
        self.worker.submit(self.request_id, sentence)

    def _target_still_matches(self, snapshot: TargetSnapshot) -> bool:
        try:
            if snapshot.control.IsPassword:
                return False
            if _identity(snapshot.control) != (snapshot.process_id, snapshot.runtime_id):
                return False
            value_pattern = snapshot.control.GetPattern(automation.PatternId.ValuePattern)
            if value_pattern is not None and value_pattern.IsReadOnly:
                value_pattern = None
            text_pattern = snapshot.control.GetPattern(automation.PatternId.TextPattern)
            value = _control_text(snapshot.control, value_pattern, text_pattern)
            return value == snapshot.document_value
        except Exception:
            return False

    @staticmethod
    def _same_after_spacing_normalization(left: str, right: str) -> bool:
        return " ".join(left.split()) == " ".join(right.split())

    def on_inference_result(self, request_id: int, corrected: str) -> None:
        self.busy = False
        snapshot = self.target
        if request_id == self.request_id and snapshot is not None and corrected:
            if (
                not self._same_after_spacing_normalization(snapshot.original, corrected)
                and self._target_still_matches(snapshot)
            ):
                self.original_label.setText(snapshot.original)
                self.correction_label.setText(corrected)
                self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
                self.show()
                self.suggestion_panel.show()
                self.adjustSize()
                self.raise_()
                self.activateWindow()
                return
        self.target = None
        if self.pending_check:
            self.pending_check = False
            QTimer.singleShot(0, self.check_sentence)

    def _clear_suggestion(self) -> Optional[TargetSnapshot]:
        snapshot = self.target
        self.target = None
        self.suggestion_panel.hide()
        self.adjustSize()
        if self.windowFlags() & Qt.WindowStaysOnTopHint:
            self.setWindowFlag(Qt.WindowStaysOnTopHint, False)
            self.show()
        return snapshot

    def accept_correction(self, checked: bool = False) -> None:
        snapshot = self.target
        corrected = self.correction_label.text()
        if snapshot is None or not corrected or not self._target_still_matches(snapshot):
            self.dismiss_correction(restore_focus=False)
            return
        try:
            control = snapshot.control
            try:
                value_pattern = control.GetPattern(automation.PatternId.ValuePattern)
                if value_pattern is not None and value_pattern.IsReadOnly:
                    value_pattern = None
            except Exception:
                value_pattern = None
            if value_pattern is not None:
                source = snapshot.document_value
                start, end = snapshot.range_start, snapshot.range_end
                if start < 0 or end < start or end > len(source) or source[start:end] != snapshot.original:
                    self.dismiss_correction(restore_focus=False)
                    return
                replacement = source[:start] + corrected + source[end:]
                try:
                    set_ok = value_pattern.SetValue(replacement, waitTime=0.0)
                except Exception:
                    set_ok = False
                if set_ok:
                    try:
                        current_value_pattern = control.GetPattern(automation.PatternId.ValuePattern)
                        if current_value_pattern is not None and current_value_pattern.Value == replacement:
                            self._clear_suggestion()
                            control.SetFocus()
                            return
                    except Exception:
                        pass
                # Fall back to the text range only if SetValue left the entire
                # original document untouched.
                if not self._target_still_matches(snapshot):
                    self.dismiss_correction(restore_focus=False)
                    return
            if snapshot.text_pattern is not None:
                # Some editors (including current Notepad) expose editable text
                # through TextPattern but no writable ValuePattern. Select only
                # the verified current-sentence range, then type without using the
                # clipboard. Every check happens again after focus changes.
                control.SetFocus()
                if not self._target_still_focused(snapshot) or not self._target_still_matches(snapshot):
                    self.dismiss_correction(restore_focus=False)
                    return
                document = snapshot.text_pattern.DocumentRange
                current_document = document.GetText(MAX_DOCUMENT_CHARS + 1)
                if (
                    current_document != snapshot.document_value
                ):
                    self.dismiss_correction(restore_focus=False)
                    return
                selected = document.Clone()
                endpoint = automation.TextPatternRangeEndpoint
                if (
                    selected.MoveEndpointByUnit(
                        endpoint.Start, automation.TextUnit.Character,
                        snapshot.range_start, waitTime=0.0,
                    ) != snapshot.range_start
                    or selected.MoveEndpointByUnit(
                        endpoint.End, automation.TextUnit.Character,
                        snapshot.range_end - len(current_document), waitTime=0.0,
                    ) != snapshot.range_end - len(current_document)
                    or selected.GetText(MAX_SENTENCE_CHARS + 1) != snapshot.original
                    or not selected.Select(waitTime=0.0)
                ):
                    self.dismiss_correction(restore_focus=False)
                    return
                selection = snapshot.text_pattern.GetSelection()
                if (
                    len(selection) != 1
                    or selection[0].GetText(MAX_SENTENCE_CHARS + 1) != snapshot.original
                    or not self._target_still_focused(snapshot)
                    or not self._target_still_matches(snapshot)
                ):
                    self.dismiss_correction(restore_focus=False)
                    return
                keyboard.Controller().type(corrected)
            else:
                self.dismiss_correction(restore_focus=False)
                return
            self._clear_suggestion()
            control.SetFocus()
        except Exception:
            self.dismiss_correction(restore_focus=False)

    def dismiss_correction(self, checked: bool = False, restore_focus: bool = True) -> None:
        snapshot = self._clear_suggestion()
        if restore_focus and snapshot is not None and self._target_still_matches(snapshot):
            try:
                snapshot.control.SetFocus()
            except Exception:
                pass

    @staticmethod
    def _target_still_focused(snapshot: TargetSnapshot) -> bool:
        """Check focus without retaining any keyboard content."""
        try:
            focused = automation.GetFocusedControl()
            for _ in range(8):
                if focused is None or focused.IsPassword:
                    return False
                if _identity(focused) == (snapshot.process_id, snapshot.runtime_id):
                    return True
                focused = focused.GetParentControl()
        except Exception:
            return False
        return False

    def closeEvent(self, event) -> None:
        self.timer.stop()
        if self.listener is not None:
            self.listener.stop()
            self.listener = None
        if self.worker.isRunning():
            self.worker.stop()
            self.worker.wait(7000)
        event.accept()


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("TypeSense")
    app.setQuitOnLastWindowClosed(True)
    window = TypeSenseWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())

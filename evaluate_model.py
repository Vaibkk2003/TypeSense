"""Reproducible local evaluation runner for Unbabel/gec-t5_small."""
import json
import threading
import time
from pathlib import Path

import psutil
import torch
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

ROOT = Path(__file__).parent
DATASET = ROOT / "evaluation_dataset.json"
MODEL_DIR = ROOT / "models" / "gec-t5_small"
OUTPUT = ROOT / "evaluation_results.json"


def main():
    dataset = json.loads(DATASET.read_text(encoding="utf-8"))
    if sum(map(len, dataset["categories"].values())) != 100:
        raise ValueError("Expected exactly 100 evaluation sentences")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cpu":
        torch.set_num_threads(max(1, torch.get_num_threads()))

    process = psutil.Process()
    peak_rss = [process.memory_info().rss]
    sample = True

    def monitor():
        while sample:
            peak_rss[0] = max(peak_rss[0], process.memory_info().rss)
            time.sleep(0.05)

    monitor_thread = threading.Thread(target=monitor, daemon=True)
    monitor_thread.start()
    tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR, local_files_only=True)
    model = AutoModelForSeq2SeqLM.from_pretrained(MODEL_DIR, local_files_only=True).to(device)
    model.eval()

    # One warm-up call is excluded from per-sentence timing.
    warmup = tokenizer(dataset["prompt_prefix"] + "Warm up the model.", return_tensors="pt").to(device)
    with torch.inference_mode():
        model.generate(**warmup, max_new_tokens=64, num_beams=5, early_stopping=True)
    if device == "cuda":
        torch.cuda.synchronize()

    rows = []
    for category, sentences in dataset["categories"].items():
        for index, original in enumerate(sentences, start=1):
            encoded = tokenizer(dataset["prompt_prefix"] + original, return_tensors="pt", truncation=True, max_length=128).to(device)
            if device == "cuda":
                torch.cuda.synchronize()
            started = time.perf_counter()
            with torch.inference_mode():
                generated = model.generate(**encoded, max_new_tokens=128, num_beams=5, early_stopping=True)
            if device == "cuda":
                torch.cuda.synchronize()
            elapsed = time.perf_counter() - started
            corrected = tokenizer.decode(generated[0], skip_special_tokens=True).strip()
            rows.append({"category": category, "category_index": index, "original": original, "output": corrected, "generation_seconds": elapsed})

    sample = False
    monitor_thread.join()
    result = {
        "model": dataset["model"],
        "device": device,
        "device_name": torch.cuda.get_device_name(0) if device == "cuda" else "CPU",
        "prompt_prefix": dataset["prompt_prefix"],
        "generation_parameters": {"num_beams": 5, "max_new_tokens": 128, "warmup_calls_excluded": 1},
        "peak_process_ram_mib": round(peak_rss[0] / (1024 ** 2), 1),
        "total_generation_seconds": round(sum(row["generation_seconds"] for row in rows), 3),
        "mean_generation_seconds": round(sum(row["generation_seconds"] for row in rows) / len(rows), 3),
        "rows": rows,
    }
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "rows"}, indent=2))
    print(f"Saved all 100 unmodified model outputs to {OUTPUT}")


if __name__ == "__main__":
    main()

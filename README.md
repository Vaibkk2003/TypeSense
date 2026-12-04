# TypeSense

TypeSense is a Windows desktop prototype that checks typed sentences with the locally stored `Unbabel/gec-t5_small` grammatical error correction model. The application uses the existing TypeSense interface and launcher. It does not fine-tune the model.

## Requirements

- Windows 10 or 11
- Python 3.11 (64-bit recommended)
- Git LFS to clone this repository, because the model weight file is stored with Git LFS
- Internet access during initial environment setup if Python packages are not already installed

The model runs locally after setup. The model repository is licensed under Apache-2.0; see `models/gec-t5_small/README.md` and the upstream [Hugging Face model page](https://huggingface.co/Unbabel/gec-t5_small).

## Setup and run

1. Install Git for Windows with Git LFS enabled, then clone this repository:

   ```powershell
   git lfs install
   git clone https://github.com/Vaibkk2003/TypeSense.git
   cd TypeSense
   ```

   If the model file was not downloaded during clone, run `git lfs pull` from the repository directory.

2. Create the isolated Python environment and install dependencies:

   ```powershell
   py -3.11 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install --upgrade pip
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

3. Start the controller:

   ```powershell
   .\start.bat
   ```

   Choose `1` to start TypeSense. The launcher starts one background application instance and displays the existing TypeSense window. Choose `2` to stop it; choose `3` to exit the launcher. Run `start.bat` again whenever you want to start or stop TypeSense.

## How it works

The background application watches keyboard activity to detect a sentence boundary or typing pause. When supported Windows UI Automation information is available for the focused editable field, it reads the relevant text and sends it to the local GEC-T5-small model. A suggestion appears only when the model proposes a change. Accept attempts to replace that sentence through the supported accessibility interface; Dismiss leaves the text as it was. The model and application logic are in separate parts of `typesense_app.py`.

Text fields and applications that do not expose suitable Windows UI Automation text patterns may not be supported. In those cases TypeSense is designed to avoid unsafe replacement. Compatibility is not universal and has not been verified for every application. Do not use it in password fields or other sensitive text entry.

## Existing model test and evaluation

The repository includes the original model test and 100-sentence evaluation materials:

- `model_test.py` — local single-sentence model test
- `evaluation_dataset.json` — reproducible evaluation inputs
- `evaluate_model.py` — evaluation runner
- `evaluation_results.json` and `evaluation_report.md` — recorded evaluation outputs

These files are included as existing project artifacts; running the evaluation is separate from launching the desktop app.

## Privacy and resource notes

The application is intended to perform correction locally and does not intentionally persist or transmit typed text. The Python dependencies and model must be present locally before using the app. Model inference uses system memory and CPU; performance varies by computer. This prototype's keyboard monitoring and UI Automation behavior should be reviewed and tested in each target application before relying on it.

## Troubleshooting

- If the launcher says the model is unavailable, confirm that `models/gec-t5_small/config.json` and `models/gec-t5_small/pytorch_model.bin` exist. For a fresh Git clone, run `git lfs pull`.
- If startup fails due to a missing Python package, activate the environment or run the setup commands above again.
- If no correction appears, try a plain editable field in a supported application and wait briefly after a complete sentence. Some controls do not expose text through UI Automation.


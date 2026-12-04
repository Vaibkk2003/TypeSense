"""Run Unbabel/gec-t5_small locally on one sentence or the built-in examples."""
import argparse
import threading
import time
from pathlib import Path

import psutil
import torch
from huggingface_hub import snapshot_download
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer


MODEL_ID = "Unbabel/gec-t5_small"
MODEL_DIR = Path(__file__).parent / "models" / "gec-t5_small"
INCORRECT = [
    "She don't know how to solve this problem.",
    "He go to college every day.",
    "I has completed my assignment.",
    "They was playing cricket yesterday.",
    "She is good in mathematics.",
]
CORRECT = [
    "She knows how to solve this problem.",
    "I completed my assignment yesterday.",
    "They are playing cricket.",
    "Machine learning is useful in healthcare.",
    "I am studying artificial intelligence.",
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sentence", nargs="?", help="Sentence to correct; omit to run all ten examples")
    args = parser.parse_args()

    MODEL_DIR.parent.mkdir(parents=True, exist_ok=True)
    snapshot_download(MODEL_ID, local_dir=str(MODEL_DIR))
    total_bytes = sum(p.stat().st_size for p in MODEL_DIR.rglob("*") if p.is_file())
    tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR, local_files_only=True)
    model = AutoModelForSeq2SeqLM.from_pretrained(MODEL_DIR, local_files_only=True)
    model.eval()

    sentences = [args.sentence] if args.sentence else INCORRECT + CORRECT
    process = psutil.Process()
    peak = [process.memory_info().rss]
    sampling = True

    def sample_memory():
        while sampling:
            peak[0] = max(peak[0], process.memory_info().rss)
            time.sleep(0.05)

    sampler = threading.Thread(target=sample_memory, daemon=True)
    sampler.start()
    outputs = []
    elapsed = []
    for sentence in sentences:
        prompt = "gec: " + sentence
        inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=128)
        start = time.perf_counter()
        with torch.inference_mode():
            result = model.generate(**inputs, max_new_tokens=128, num_beams=5, early_stopping=True)
        elapsed.append(time.perf_counter() - start)
        outputs.append(tokenizer.decode(result[0], skip_special_tokens=True).strip())
    sampling = False
    sampler.join()

    print(f"{'Original':<58} | Model output")
    print("-" * 110)
    for original, output in zip(sentences, outputs):
        print(f"{original:<58} | {output}")
    print(f"\nModel: {MODEL_ID} (local CPU inference)")
    print(f"Checkpoint files on disk: {total_bytes / 1_000_000:.1f} MB")
    print(f"Inference time: {sum(elapsed):.2f} s total; {sum(elapsed) / len(elapsed):.2f} s/sentence average")
    print(f"Peak process RAM during inference: {peak[0] / (1024 ** 2):.1f} MiB")


if __name__ == "__main__":
    main()

"""Fetch and verify the two pinned Apache 2.0 model artifacts before starting services."""

import hashlib
from pathlib import Path

import httpx

BASE = "https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/resolve/e8f8c211226b894fcb81acc59f3b34ba3efd5f42/"
FILES = {
    "tokenizer.json": (
        "tokenizer.json",
        "2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8",
    ),
    "model.onnx": (
        "onnx/model_quint8_avx2.onnx",
        "98a01d88b7de996cdea58c32ca71208c09968d143798814b2ea09d3439dc334f",
    ),
}


def checksum(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def prepare():
    Path("models").mkdir(exist_ok=True)
    for name, (suffix, digest) in FILES.items():
        dest = Path("models", name)
        if dest.exists() and checksum(dest) == digest:
            continue
        tmp = dest.with_suffix(".part")
        with (
            httpx.stream("GET", BASE + suffix, follow_redirects=True, timeout=120) as resp,
            tmp.open("wb") as out,
        ):
            resp.raise_for_status()
            for block in resp.iter_bytes():
                out.write(block)
        if checksum(tmp) != digest:
            raise ValueError("Model checksum mismatch")
        tmp.replace(dest)
    print("Verified pinned multilingual MiniLM artifacts.")


if __name__ == "__main__":
    prepare()

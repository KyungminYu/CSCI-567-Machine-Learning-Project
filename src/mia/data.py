"""Benchmark loaders. Every loader returns a list of `Example(text, label)`, label 1 = member."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

WIKIMIA_LENGTHS = (32, 64, 128, 256)


@dataclass(frozen=True)
class Example:
    text: str
    label: int  # 1 = member (seen in pretraining), 0 = non-member


def load_wikimia(length: int) -> list[Example]:
    """WikiMIA (Shi et al. 2024): members = Wikipedia events before 2017, non-members = events after 2023."""
    from datasets import load_dataset

    if length not in WIKIMIA_LENGTHS:
        raise ValueError(f"WikiMIA length must be one of {WIKIMIA_LENGTHS}, got {length}")
    ds = load_dataset("swj0419/WikiMIA", split=f"WikiMIA_length{length}")
    return [Example(text=row["input"], label=int(row["label"])) for row in ds]


def load_jsonl(path: str | Path, text_key: str = "input", label_key: str = "label") -> list[Example]:
    """Custom benchmarks (e.g. paraphrased or contamination sets) stored as one JSON object per line."""
    with open(path) as f:
        rows = [json.loads(line) for line in f if line.strip()]
    return [Example(text=r[text_key], label=int(r[label_key])) for r in rows]


def load_benchmark(name: str, length: int | None = None) -> list[Example]:
    if name == "wikimia":
        return load_wikimia(length or 32)
    if name.endswith(".jsonl"):
        return load_jsonl(name)
    raise ValueError(f"unknown benchmark {name!r} (use 'wikimia' or a .jsonl path)")


def benchmark_tag(name: str, length: int | None) -> str:
    """Short, filesystem-safe id used in result directory names."""
    if name == "wikimia":
        return f"wikimia{length}"
    return Path(name).stem

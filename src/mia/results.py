"""Result files. Layout: results/<benchmark>/<run>/{scores.csv, metrics.json, config.json}.

scores.csv keeps per-example scores so new metrics or plots never need a model re-run.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from .metrics import evaluate


def model_slug(name: str) -> str:
    return name.split("/")[-1]


def save_run(out_dir: Path, texts, labels, scores: dict[str, np.ndarray], config: dict) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame({"text": texts, "label": labels, **scores})
    df.to_csv(out_dir / "scores.csv", index=False)
    labels = np.asarray(labels)
    metrics = {name: evaluate(s, labels) for name, s in scores.items()}
    (out_dir / "metrics.json").write_text(json.dumps(metrics, indent=2))
    (out_dir / "config.json").write_text(json.dumps(config, indent=2))
    return metrics


def load_all(results_dir: Path) -> pd.DataFrame:
    """Long table: one row per (benchmark, run, method)."""
    rows = []
    for path in sorted(Path(results_dir).glob("*/*/metrics.json")):
        bench, run = path.parent.parent.name, path.parent.name
        for method, m in json.loads(path.read_text()).items():
            rows.append({"benchmark": bench, "run": run, "method": method, **m})
    return pd.DataFrame(rows)

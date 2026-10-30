"""Model-free baselines on WikiMIA (alternative hypothesis H1: temporal shift).

  mia-blind --lengths 32 64 128 256
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from ..blind import BLIND_METHODS, latest_year
from ..data import benchmark_tag, load_benchmark
from ..results import save_run


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--benchmark", default="wikimia")
    p.add_argument("--lengths", type=int, nargs="+", default=[32, 64, 128, 256])
    p.add_argument("--folds", type=int, default=5)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--out", default="results")
    args = p.parse_args(argv)

    lengths = args.lengths if args.benchmark == "wikimia" else [None]
    for length in lengths:
        data = load_benchmark(args.benchmark, length)
        texts, labels = [e.text for e in data], np.array([e.label for e in data])
        tag = benchmark_tag(args.benchmark, length)

        scores = {name: fn(texts, labels, args.folds, args.seed) for name, fn in BLIND_METHODS.items()}
        scores["blind_latest_year"], coverage = latest_year(texts)
        config = {**vars(args), "length": length, "year_coverage": coverage}
        metrics = save_run(Path(args.out) / tag / "blind", texts, labels.tolist(), scores, config)
        summary = "  ".join(f"{k}={v['auc']:.3f}" for k, v in metrics.items())
        print(f"[{tag}] n={len(texts)}  {summary}  (year mentioned in {coverage:.0%})")


if __name__ == "__main__":
    main()

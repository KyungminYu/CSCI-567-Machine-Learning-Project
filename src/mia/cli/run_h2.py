"""H2 (lexical rarity) analysis on saved per-example scores; no model re-run needed.

For each results/<benchmark>/<run>/scores.csv:
  1. AUC of each LM-free rarity feature alone (does rarity predict membership?)
  2. Spearman correlation of Min-K% with rarity, within each class
  3. Residual AUC: Min-K% after removing a label-blind linear fit on rarity features
  4. Rarity-matched AUC: Min-K% on 1:1 propensity-matched subsets, 5 matching seeds

  mia-h2 --runs results/wikimia64/pythia-2.8b results/pileiid64/pythia-2.8b
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score

from ..metrics import bootstrap_auc_ci
from ..rarity import FEATURES, crossfit_residual, matched_indices, rarity_features

SCORES = ["mink_20", "loss", "zlib", "minkpp_20"]


def analyse(run_dir: Path, tokenizer, seeds: int) -> dict:
    df = pd.read_csv(run_dir / "scores.csv")
    y = df["label"].to_numpy()
    feats = rarity_features(df["text"].tolist(), tokenizer)
    X = feats[FEATURES].to_numpy()
    out: dict = {"n": int(len(y)), "feature_auc": {}, "spearman_within_class": {}, "scores": {}}

    for f in FEATURES:
        # rarer text -> predicted non-member, so score = -feature
        out["feature_auc"][f] = float(roc_auc_score(y, -feats[f]))

    for s in SCORES:
        if s not in df:
            continue
        v = df[s].to_numpy(float)
        resid, r2 = crossfit_residual(v, X)
        lo, hi = bootstrap_auc_ci(resid, y)
        matched = []
        for seed in range(seeds):
            idx = matched_indices(X, y, seed)
            matched.append((roc_auc_score(y[idx], v[idx]), len(idx) // 2,
                            max(abs(roc_auc_score(y[idx], -X[idx, k]) - 0.5) for k in range(X.shape[1]))))
        m = np.array(matched)
        out["scores"][s] = {
            "auc": float(roc_auc_score(y, v)),
            "rarity_r2": r2,
            "residual_auc": float(roc_auc_score(y, resid)), "residual_auc_lo": lo, "residual_auc_hi": hi,
            "matched_auc_mean": float(m[:, 0].mean()), "matched_auc_std": float(m[:, 0].std(ddof=1)),
            "matched_pairs_mean": float(m[:, 1].mean()),
            "matched_max_feature_imbalance": float(m[:, 2].max()),  # max |AUC-0.5| of any feature after matching
        }
    v = df["mink_20"].to_numpy(float)
    for f in FEATURES:
        out["spearman_within_class"][f] = {
            str(c): float(spearmanr(v[y == c], feats[f][y == c]).statistic) for c in (0, 1)}
    return out


def main(argv=None):
    from transformers import AutoTokenizer

    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--runs", nargs="+", required=True)
    p.add_argument("--tokenizer", default="EleutherAI/pythia-70m")
    p.add_argument("--seeds", type=int, default=5)
    p.add_argument("--out", default="results/summary/h2_rarity.json")
    args = p.parse_args(argv)

    tok = AutoTokenizer.from_pretrained(args.tokenizer)
    results = {}
    for r in args.runs:
        key = f"{Path(r).parent.name}/{Path(r).name}"
        results[key] = res = analyse(Path(r), tok, args.seeds)
        mk = res["scores"]["mink_20"]
        print(f"[{key}] n={res['n']}  Min-K% AUC={mk['auc']:.3f}  rarity R2={mk['rarity_r2']:.2f}  "
              f"residual AUC={mk['residual_auc']:.3f}  matched AUC={mk['matched_auc_mean']:.3f}±{mk['matched_auc_std']:.3f} "
              f"({mk['matched_pairs_mean']:.0f} pairs)  best rarity-feature AUC={max(max(a, 1 - a) for a in res['feature_auc'].values()):.3f}")
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()

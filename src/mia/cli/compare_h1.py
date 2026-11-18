"""H1 discriminating experiment: same attacks, same Pythia models, same domain (Wikipedia),
with vs. without a temporal shift between members and non-members.

  WikiMIA   members = pre-2017 events, non-members = post-2023 events (temporal shift)
  PileIID   members = Pile-train Wikipedia, non-members = Pile-test Wikipedia (random split, no shift)

Variability: AUC mean +- std over `--seeds` random 50% subsamples (stratified), plus a
bootstrap 95% CI on the full set and a bootstrap CI on the WikiMIA - PileIID AUC gap.

  mia-compare-h1
  -> results/summary/h1_temporal_vs_iid.{md,csv}, results/summary/h1_auc_vs_size.png
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from ..metrics import bootstrap_auc_ci

MODELS = ["pythia-160m", "pythia-410m", "pythia-1.4b", "pythia-2.8b"]
PARAMS = {"pythia-160m": 0.16, "pythia-410m": 0.41, "pythia-1.4b": 1.4, "pythia-2.8b": 2.8}
METHODS = {"mink_20": "Min-K% (k=20)", "loss": "PPL (loss)", "zlib": "Zlib", "ref": "Ref (smaller LM)",
           "minkpp_20": "Min-K%++ (k=20)", "blind_tfidf_lr": "Blind: TF-IDF + LR"}


def subsample_aucs(scores: np.ndarray, labels: np.ndarray, seeds: int, frac: float = 0.5) -> np.ndarray:
    out = []
    for s in range(seeds):
        rng = np.random.default_rng(s)
        idx = np.concatenate([rng.choice(np.where(labels == c)[0], int(frac * (labels == c).sum()), replace=False)
                              for c in (0, 1)])
        out.append(roc_auc_score(labels[idx], scores[idx]))
    return np.array(out)


def gap_ci(a: tuple[np.ndarray, np.ndarray], b: tuple[np.ndarray, np.ndarray], n: int = 2000, seed: int = 0):
    """Bootstrap CI of AUC(a) - AUC(b) for two independent datasets."""
    rng = np.random.default_rng(seed)
    d = []
    for _ in range(n):
        ia, ib = rng.integers(0, len(a[1]), len(a[1])), rng.integers(0, len(b[1]), len(b[1]))
        d.append(roc_auc_score(a[1][ia], a[0][ia]) - roc_auc_score(b[1][ib], b[0][ib]))
    return np.quantile(d, [0.025, 0.975])


def load(results: Path, bench: str, run: str) -> pd.DataFrame | None:
    p = results / bench / run / "scores.csv"
    return pd.read_csv(p) if p.exists() else None


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--results", default="results")
    p.add_argument("--lengths", type=int, nargs="+", default=[32, 64, 128, 256])
    p.add_argument("--seeds", type=int, default=5)
    p.add_argument("--out", default="results/summary")
    args = p.parse_args(argv)
    res, out = Path(args.results), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    rows = []
    for L in args.lengths:
        for run in MODELS + ["blind"]:
            dfs = {b: load(res, f"{b}{L}", run) for b in ("wikimia", "pileiid")}
            if any(d is None for d in dfs.values()):
                continue
            for m in METHODS:
                if m not in dfs["wikimia"] or m not in dfs["pileiid"]:
                    continue
                rec = {"length": L, "run": run, "method": m}
                arrs = {}
                for b, d in dfs.items():
                    s, y = d[m].to_numpy(float), d["label"].to_numpy(int)
                    arrs[b] = (s, y)
                    sub = subsample_aucs(s, y, args.seeds)
                    lo, hi = bootstrap_auc_ci(s, y)
                    rec |= {f"{b}_auc": roc_auc_score(y, s), f"{b}_lo": lo, f"{b}_hi": hi,
                            f"{b}_sub_mean": sub.mean(), f"{b}_sub_std": sub.std(ddof=1), f"{b}_n": len(y)}
                rec["gap"] = rec["wikimia_auc"] - rec["pileiid_auc"]
                rec["gap_lo"], rec["gap_hi"] = gap_ci(arrs["wikimia"], arrs["pileiid"])
                rows.append(rec)
    df = pd.DataFrame(rows)
    df.to_csv(out / "h1_temporal_vs_iid.csv", index=False)

    fmt = lambda r, b: f"{r[f'{b}_auc']:.3f} [{r[f'{b}_lo']:.3f}, {r[f'{b}_hi']:.3f}]"
    md = ["| length | model | method | WikiMIA AUC [95% CI] | PileIID AUC [95% CI] | gap [95% CI] |", "|---|---|---|---|---|---|"]
    for _, r in df.iterrows():
        md.append(f"| {r.length} | {r.run} | {METHODS[r.method]} | {fmt(r, 'wikimia')} | {fmt(r, 'pileiid')} | "
                  f"{r.gap:+.3f} [{r.gap_lo:+.3f}, {r.gap_hi:+.3f}] |")
    (out / "h1_temporal_vs_iid.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))
    plot(df, out / "h1_auc_vs_size.png", args.lengths)


def plot(df: pd.DataFrame, path: Path, lengths: list[int]):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, len(lengths), figsize=(3.2 * len(lengths), 3.0), sharey=True)
    axes = np.atleast_1d(axes)
    styles = {"wikimia": ("#c0392b", "WikiMIA (temporal split)"), "pileiid": ("#2c6fbb", "Pile IID split")}
    for ax, L in zip(axes, lengths):
        d = df[(df.length == L) & (df.method == "mink_20") & (df.run != "blind")].copy()
        d["x"] = d.run.map(PARAMS)
        d = d.sort_values("x")
        for b, (c, lab) in styles.items():
            ax.errorbar(d.x, d[f"{b}_sub_mean"], yerr=d[f"{b}_sub_std"], color=c, marker="o", capsize=3,
                        label=f"Min-K%, {lab}")
            blind = df[(df.length == L) & (df.method == "blind_tfidf_lr") & (df.run == "blind")]
            if len(blind):
                ax.axhline(blind[f"{b}_auc"].iloc[0], color=c, ls=":", lw=1.2,
                           label=f"Blind TF-IDF (no LM), {lab}")
        ax.axhline(0.5, color="grey", lw=0.8)
        ax.set_xscale("log")
        ax.minorticks_off()
        ax.set_xticks(list(PARAMS.values()), ["160M", "410M", "1.4B", "2.8B"])
        ax.set_xlim(0.12, 3.6)
        ax.set_title(f"{L}-word excerpts")
        ax.set_xlabel("Pythia model size")
    axes[0].set_ylabel("AUC (mean ± sd, 5 subsamples)")
    axes[0].set_ylim(0.45, 1.0)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, fontsize=8, frameon=False)
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    fig.savefig(path, dpi=200)
    print(f"saved {path}")


if __name__ == "__main__":
    main()

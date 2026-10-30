"""Collect results/*/*/metrics.json into comparison tables (Markdown + LaTeX).

  mia-summarize --metric auc
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from ..results import load_all

# Rows shown in the headline table, in paper order (Table 1 of Shi et al.).
HEADLINE = ["loss", "ref", "zlib", "lowercase", "mink_20", "minkpp_20",
            "blind_bow_nb", "blind_tfidf_lr", "blind_latest_year"]
PRETTY = {
    "loss": "PPL (loss)", "ref": "Ref (smaller LM)", "zlib": "Zlib", "lowercase": "Lowercase",
    "mink_20": "Min-K% (k=20)", "minkpp_20": "Min-K%++ (k=20)",
    "blind_bow_nb": "Blind: BoW + NB", "blind_tfidf_lr": "Blind: TF-IDF + LR",
    "blind_latest_year": "Blind: latest year",
}


def pivot(df: pd.DataFrame, metric: str, methods: list[str]) -> pd.DataFrame:
    df = df[df["method"].isin(methods)]
    t = df.pivot_table(index="method", columns=["benchmark", "run"], values=metric)
    return t.reindex([m for m in methods if m in t.index])


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--results", default="results")
    p.add_argument("--metric", default="auc")
    p.add_argument("--out", default="results/summary")
    args = p.parse_args(argv)

    df = load_all(Path(args.results))
    if df.empty:
        raise SystemExit("no results found")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / "all_metrics.csv", index=False)

    for name, methods in [("headline", HEADLINE),
                          ("mink_sweep", sorted({m for m in df.method if m.startswith("mink")},
                                                key=lambda m: (m.startswith("minkpp"), int(m.split("_")[1]))))]:
        t = pivot(df, args.metric, methods).rename(index=PRETTY)
        md = t.to_markdown(floatfmt=".3f")
        (out / f"{name}_{args.metric}.md").write_text(md + "\n")
        t.to_latex(out / f"{name}_{args.metric}.tex", float_format="%.3f", na_rep="--")
        print(f"\n## {name} ({args.metric})\n{md}")


if __name__ == "__main__":
    main()

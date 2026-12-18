"""Report figures, sized for a single-column 4-page paper. Reads only saved results.

  .venv/bin/python report/1120_draft/make_figures.py
  -> report/1120_draft/fig_h1.pdf, report/1120_draft/fig_exposure.pdf
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
plt.rcParams.update({"font.size": 8, "axes.titlesize": 8.5, "legend.fontsize": 7.5, "pdf.fonttype": 42})
RED, BLUE, GREY = "#c0392b", "#2c6fbb", "#7f7f7f"
PARAMS = {"pythia-160m": 0.16, "pythia-410m": 0.41, "pythia-1.4b": 1.4, "pythia-2.8b": 2.8}


def fig_h1():
    df = pd.read_csv(ROOT / "results/summary/h1_temporal_vs_iid.csv")
    fig, axes = plt.subplots(1, 4, figsize=(7.0, 2.05), sharey=True)
    for ax, L in zip(axes, [32, 64, 128, 256]):
        d = df[(df.length == L) & (df.method == "mink_20") & (df.run != "blind")].copy()
        d["x"] = d.run.map(PARAMS)
        d = d.sort_values("x")
        blind = df[(df.length == L) & (df.method == "blind_tfidf_lr") & (df.run == "blind")].iloc[0]
        for b, c, lab in [("wikimia", RED, "WikiMIA (date split)"), ("pileiid", BLUE, "Pile IID (no date gap)")]:
            ax.errorbar(d.x, d[f"{b}_sub_mean"], yerr=d[f"{b}_sub_std"], color=c, marker="o", ms=3.5,
                        capsize=2, lw=1.4, label=f"Min-K%, {lab}")
            ax.axhline(blind[f"{b}_auc"], color=c, ls=":", lw=1.1, label=f"Text-only classifier, {lab}")
        ax.axhline(0.5, color=GREY, lw=0.7)
        ax.set_xscale("log")
        ax.minorticks_off()
        ax.set_xticks(list(PARAMS.values()), ["160M", "410M", "1.4B", "2.8B"])
        ax.set_xlim(0.12, 3.6)
        ax.set_title(f"{L} words")
        ax.set_xlabel("Pythia size")
    axes[0].set_ylabel("AUC")
    axes[0].set_ylim(0.45, 1.0)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=2, frameon=False, bbox_to_anchor=(0.5, -0.02))
    fig.tight_layout(rect=(0, 0.17, 1, 1), w_pad=0.6)
    fig.savefig(OUT / "fig_h1.pdf")
    fig.savefig(OUT / "fig_h1.png", dpi=220)


def fig_exposure():
    rows = []
    for f in sorted((ROOT / "results/exposure/pythia-160m").glob("seed*/metrics.json")):
        m = pd.read_json(f, typ="series")
        for k, v in m.items():
            name, L, x = k.rsplit("_", 2)
            rows.append({"method": name, "length": int(L[1:]), "exposures": int(x[:-1]), "auc": v})
    df = pd.DataFrame(rows)
    df = df[df.method == "mink_20"]
    wm = pd.read_csv(ROOT / "results/summary/h1_temporal_vs_iid.csv")
    fig, axes = plt.subplots(1, 2, figsize=(5.4, 2.0), sharey=True)
    for ax, L in zip(axes, [64, 256]):
        g = df[df.length == L].groupby("exposures")["auc"].agg(["mean", "std"])
        ax.errorbar([0] + list(g.index), [0.5] + list(g["mean"]), yerr=[0] + list(g["std"]), color="#2a7f62",
                    marker="o", ms=3.5, capsize=2, lw=1.4, label="Min-K%, injected docs")
        ref = wm[(wm.length == L) & (wm.method == "mink_20") & (wm.run == "pythia-160m")].iloc[0]
        ax.axhline(ref["wikimia_auc"], color=RED, ls="--", lw=1.0, label="WikiMIA (same model)")
        ax.axhline(ref["pileiid_auc"], color=BLUE, ls="--", lw=1.0, label="Pile IID (same model)")
        ax.set_xscale("symlog", linthresh=1)
        ax.minorticks_off()
        ax.set_xticks([0, 1, 4, 16], ["0", "1", "4", "16"])
        ax.set_title(f"{L}-word excerpts")
        ax.set_xlabel("exposures during fine-tuning")
    axes[0].set_ylabel("AUC vs. 0x group")
    axes[0].set_ylim(0.45, 1.02)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, -0.03))
    fig.tight_layout(rect=(0, 0.14, 1, 1), w_pad=0.6)
    fig.savefig(OUT / "fig_exposure.pdf")
    fig.savefig(OUT / "fig_exposure.png", dpi=220)


if __name__ == "__main__":
    fig_h1()
    if (ROOT / "results/exposure/pythia-160m").exists():
        fig_exposure()


def tables():
    """LaTeX tables for the appendix (written next to main.tex)."""
    import json

    df = pd.read_csv(ROOT / "results/summary/h1_temporal_vs_iid.csv")
    name = {"mink_20": "Min-K\\%", "minkpp_20": "Min-K\\%++", "loss": "Loss", "zlib": "Zlib"}
    ci = lambda r, b: f"{r[b + '_auc']:.3f} [{r[b + '_lo']:.2f}, {r[b + '_hi']:.2f}]"
    lines = ["{\\scriptsize\\centering", "\\begin{tabular}{@{}rllccc@{}}\\toprule",
             "Words & Model & Attack & WikiMIA AUC [95\\% CI] & Pile IID AUC [95\\% CI] & Gap [95\\% CI]\\\\\\midrule"]
    for L in [32, 64, 128, 256]:
        for run in ["pythia-160m", "pythia-410m", "pythia-1.4b", "pythia-2.8b"]:
            for m in ["mink_20", "minkpp_20", "loss"]:
                r = df[(df.length == L) & (df.run == run) & (df.method == m)]
                if len(r):
                    r = r.iloc[0]
                    lines.append(f"{L} & {run[7:]} & {name[m]} & {ci(r, 'wikimia')} & {ci(r, 'pileiid')} & "
                                 f"{r.gap:+.3f} [{r.gap_lo:+.2f}, {r.gap_hi:+.2f}]\\\\")
        r = df[(df.length == L) & (df.run == "blind")].iloc[0]
        lines.append(f"{L} & -- & TF-IDF (no LM) & {ci(r, 'wikimia')} & {ci(r, 'pileiid')} & "
                     f"{r.gap:+.3f} [{r.gap_lo:+.2f}, {r.gap_hi:+.2f}]\\\\\\midrule" if L < 256 else
                     f"{L} & -- & TF-IDF (no LM) & {ci(r, 'wikimia')} & {ci(r, 'pileiid')} & "
                     f"{r.gap:+.3f} [{r.gap_lo:+.2f}, {r.gap_hi:+.2f}]\\\\")
    lines += ["\\bottomrule\\end{tabular}\\par}"]
    (OUT / "tab_h1_full.tex").write_text("\n".join(lines) + "\n")

    h2 = ROOT / "results/summary/h2_rarity.json"
    if h2.exists():
        d = json.loads(h2.read_text())
        lines = ["{\\small\\centering", "\\begin{tabular}{@{}lcccccc@{}}\\toprule",
                 "Pythia-2.8B & n & best rarity-feature AUC$^\dagger$ & \\mink{} AUC & rarity $R^2$ & residual AUC & matched AUC\\\\\\midrule"]
        for k, v in d.items():
            s = v["scores"]["mink_20"]
            bench = k.split("/")[0].replace("wikimia", "WikiMIA-").replace("pileiid", "Pile IID-")
            lines.append(f"{bench} & {v['n']} & {max(max(a, 1 - a) for a in v['feature_auc'].values()):.3f} & {s['auc']:.3f} & "
                         f"{s['rarity_r2']:.2f} & {s['residual_auc']:.3f} & "
                         f"{s['matched_auc_mean']:.3f} $\\pm$ {s['matched_auc_std']:.3f}\\\\")
        lines += ["\\bottomrule\\end{tabular}\\par}"]
        (OUT / "tab_rarity.tex").write_text("\n".join(lines) + "\n")

    exp = sorted((ROOT / "results/exposure/pythia-160m").glob("seed*/metrics.json"))
    if exp:
        rows = []
        for f in exp:
            for k, v in json.loads(f.read_text()).items():
                n, L, x = k.rsplit("_", 2)
                rows.append({"method": n, "length": int(L[1:]), "x": int(x[:-1]), "auc": v})
        e = pd.DataFrame(rows).groupby(["method", "length", "x"])["auc"].agg(["mean", "std", "count"])
        lines = ["{\\small\\centering", "\\begin{tabular}{@{}llccc@{}}\\toprule",
                 "Attack & Words & 1$\\times$ & 4$\\times$ & 16$\\times$\\\\\\midrule"]
        for (m, L), g in e.groupby(level=[0, 1]):
            cells = [f"{g.loc[(m, L, x), 'mean']:.3f} $\\pm$ {g.loc[(m, L, x), 'std']:.3f}" for x in (1, 4, 16)]
            lines.append(f"{name[m]} & {L} & " + " & ".join(cells) + "\\\\")
        lines += ["\\bottomrule\\end{tabular}\\par}",
                  f"\\smallskip\\noindent{{\\footnotesize AUC vs.\\ the 0$\\times$ group, mean $\\pm$ s.d.\\ over "
                  f"{int(e['count'].min())} seeds; 150 documents per group.}}"]
        (OUT / "tab_exposure.tex").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    tables()

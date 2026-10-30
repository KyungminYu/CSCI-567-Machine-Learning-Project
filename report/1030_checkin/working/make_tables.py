"""Build the LaTeX tables used by checkin_{en,ko}.tex from results/.

  python report/1030_checkin/working/make_tables.py  -> report/1030_checkin/working/tab_repro.tex, tab_blind.tex
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "results"
OUT = Path(__file__).resolve().parent
LENGTHS = (32, 64, 128, 256)
SIZES = ("pythia-160m", "pythia-410m", "pythia-1.4b", "pythia-2.8b")

# (our method key, official auc.txt key, paper Table 1 AUC for Pythia-2.8B original)
ROWS = [
    ("PPL (loss)", "loss", "ppl", 0.61),
    ("Zlib", "zlib", "ppl/zlib", 0.65),
    ("Lowercase", "lowercase", "ppl/lowercase_ppl", 0.59),
    ("Smaller Ref (70M)", "ref", "ppl/Ref_ppl (calibrate PPL to the reference model)", 0.60),
    ("Min-K\\% ($k$=20)", "mink_20", "Min_20.0% Prob", 0.67),
    ("Min-K\\%++ ($k$=20)$^\\dagger$", "minkpp_20", None, None),
]


def metrics(bench: str, run: str) -> dict | None:
    p = RES / bench / run / "metrics.json"
    return json.loads(p.read_text()) if p.exists() else None


def official_auc(length: int) -> dict[str, float]:
    hits = list((RES / "official" / f"wikimia{length}").rglob("auc.txt"))
    if not hits:
        return {}
    out = {}
    for line in hits[0].read_text().splitlines():
        m = re.match(r"(.*?)\s+AUC ([0-9.]+)", line)
        if m:
            out[m.group(1).strip()] = float(m.group(2))
    return out


def fmt(x, bold=False):
    if x is None:
        return "--"
    s = f"{x:.2f}"
    return f"\\best{{{s}}}" if bold else s


def repro_table() -> str:
    ours = {L: metrics(f"wikimia{L}", "pythia-2.8b") for L in LENGTHS}
    off = {L: official_auc(L) for L in LENGTHS}
    off_lengths = [L for L in LENGTHS if off[L]]
    cols = "l c " + "c" * len(off_lengths) + " cccc"
    lines = [
        "{\\centering\\footnotesize\\setlength{\\tabcolsep}{4pt}",
        f"\\begin{{tabular}}{{{cols}}}\\toprule",
        "& Paper & " + (f"\\multicolumn{{{len(off_lengths)}}}{{c}}{{Official code}} & " if off_lengths else "")
        + "\\multicolumn{4}{c}{Ours} \\\\",
        "AUC, Pythia-2.8B & Table 1 & " + "".join(f"WM-{L} & " for L in off_lengths)
        + " & ".join(f"WM-{L}" for L in LENGTHS) + " \\\\\\midrule",
    ]
    best = {L: max((ours[L][k]["auc"] for _, k, _, _ in ROWS if ours[L] and k in ours[L]), default=None) for L in LENGTHS}
    for name, key, okey, paper in ROWS:
        cells = [name, fmt(paper, paper == 0.67)]
        cells += [fmt(off[L].get(okey)) if okey else "--" for L in off_lengths]
        for L in LENGTHS:
            v = ours[L][key]["auc"] if ours[L] and key in ours[L] else None
            cells.append(fmt(v, v is not None and v == best[L]))
        lines.append(" & ".join(cells) + " \\\\")
    lines.append("\\bottomrule\\end{tabular}\\\\[2pt]")
    sizes = []
    for s in SIZES:
        m = metrics("wikimia32", s)
        if m:
            sizes.append(f"{s.split('-')[1].upper()} {m['mink_20']['auc']:.2f}")
    lines.append(
        "\\scriptsize WM-$L$ = WikiMIA length $L$ (n=776/542/250/82). $^\\dagger$Min-K\\%++ (Zhang et al., 2024) is our addition. "
        + (f"Model size, Min-K\\% AUC on WM-32: {', '.join(sizes)}." if sizes else "")
    )
    lines.append("\\par}")
    return "\n".join(lines) + "\n"


def blind_table() -> str:
    rows = [
        ("Min-K\\% (Pythia-2.8B)", "pythia-2.8b", "mink_20"),
        ("PPL (Pythia-2.8B)", "pythia-2.8b", "loss"),
        ("Blind: latest year in text", "blind", "blind_latest_year"),
        ("Blind: bag-of-words + NB", "blind", "blind_bow_nb"),
        ("Blind: TF-IDF + LogReg", "blind", "blind_tfidf_lr"),
    ]
    lines = [
        "{\\centering\\footnotesize\\setlength{\\tabcolsep}{4pt}",
        "\\begin{tabular}{l cccc cccc}\\toprule",
        "& \\multicolumn{4}{c}{WikiMIA (original)} & \\multicolumn{4}{c}{WikiMIA, years masked} \\\\",
        "\\cmidrule(lr){2-5}\\cmidrule(lr){6-9}",
        "AUC (no LLM used for blind rows) & " + " & ".join(f"{L}" for L in LENGTHS * 2) + " \\\\\\midrule",
    ]
    for name, run, key in rows:
        cells = [name]
        for suffix in ("", "_yearmask"):
            for L in LENGTHS:
                m = metrics(f"wikimia{L}{suffix}", run)
                cells.append(fmt(m[key]["auc"]) if m and key in m else "--")
        lines.append(" & ".join(cells) + " \\\\")
        if run == "pythia-2.8b" and key == "loss":
            lines.append("\\midrule")
    lines += ["\\bottomrule\\end{tabular}\\par}"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    (OUT / "tab_repro.tex").write_text(repro_table())
    (OUT / "tab_blind.tex").write_text(blind_table())
    print((OUT / "tab_repro.tex").read_text())
    print((OUT / "tab_blind.tex").read_text())

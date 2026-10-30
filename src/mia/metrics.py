"""Evaluation metrics shared by every attack (scores: higher = member, labels: 1 = member)."""
from __future__ import annotations

import numpy as np
from sklearn.metrics import roc_auc_score, roc_curve


def tpr_at_fpr(scores: np.ndarray, labels: np.ndarray, fpr_target: float = 0.05) -> float:
    """Largest TPR with FPR strictly below the target (same rule as the official eval.py)."""
    fpr, tpr, _ = roc_curve(labels, scores)
    ok = np.where(fpr < fpr_target)[0]
    return float(tpr[ok[-1]]) if len(ok) else 0.0


def best_accuracy(scores: np.ndarray, labels: np.ndarray) -> float:
    """Balanced accuracy at the best threshold, as in the official eval.py."""
    fpr, tpr, _ = roc_curve(labels, scores)
    return float(np.max(1 - (fpr + (1 - tpr)) / 2))


def bootstrap_auc_ci(scores: np.ndarray, labels: np.ndarray, n: int = 1000, seed: int = 0, alpha: float = 0.05):
    rng = np.random.default_rng(seed)
    aucs = []
    for _ in range(n):
        idx = rng.integers(0, len(labels), len(labels))
        if labels[idx].min() == labels[idx].max():
            continue
        aucs.append(roc_auc_score(labels[idx], scores[idx]))
    lo, hi = np.quantile(aucs, [alpha / 2, 1 - alpha / 2])
    return float(lo), float(hi)


def paired_bootstrap_auc_diff(a: np.ndarray, b: np.ndarray, labels: np.ndarray, n: int = 2000, seed: int = 0,
                              alpha: float = 0.05) -> dict[str, float]:
    """AUC(a) - AUC(b) on the same examples, with a paired bootstrap CI and the fraction of resamples where b >= a."""
    rng = np.random.default_rng(seed)
    a, b, labels = np.asarray(a, float), np.asarray(b, float), np.asarray(labels, int)
    diffs = []
    for _ in range(n):
        idx = rng.integers(0, len(labels), len(labels))
        if labels[idx].min() == labels[idx].max():
            continue
        diffs.append(roc_auc_score(labels[idx], a[idx]) - roc_auc_score(labels[idx], b[idx]))
    diffs = np.asarray(diffs)
    lo, hi = np.quantile(diffs, [alpha / 2, 1 - alpha / 2])
    return {"diff": float(roc_auc_score(labels, a) - roc_auc_score(labels, b)),
            "lo": float(lo), "hi": float(hi), "p_b_ge_a": float((diffs <= 0).mean())}


def evaluate(scores: np.ndarray, labels: np.ndarray, ci: bool = True) -> dict[str, float]:
    scores, labels = np.asarray(scores, dtype=float), np.asarray(labels, dtype=int)
    out = {
        "auc": float(roc_auc_score(labels, scores)),
        "tpr@5%fpr": tpr_at_fpr(scores, labels, 0.05),
        "tpr@1%fpr": tpr_at_fpr(scores, labels, 0.01),
        "acc": best_accuracy(scores, labels),
        "n": int(len(labels)),
    }
    if ci:
        out["auc_lo"], out["auc_hi"] = bootstrap_auc_ci(scores, labels)
    return out

"""LM-free lexical-rarity features for alternative hypothesis H2.

H2: Min-K% Prob mostly measures how rare / hard-to-tokenize a text's words are (named entities,
dates, fragmented tokens), not whether the text was in the pretraining data.

Features (none queries the target LM; only its tokenizer is used for fragmentation):
  rare_word_rate   fraction of words with Zipf frequency < 3 (wordfreq, English)
  neg_mean_zipf    minus the mean Zipf frequency of the words
  tokens_per_word  tokenizer pieces per whitespace word
  digit_rate       fraction of words containing a digit
  capital_rate     fraction of non-sentence-initial words that are capitalised (named-entity proxy)
Larger value = "rarer" text for every feature.
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

WORD_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9'\-]*")
FEATURES = ["rare_word_rate", "neg_mean_zipf", "tokens_per_word", "digit_rate", "capital_rate"]


def rarity_features(texts: list[str], tokenizer) -> pd.DataFrame:
    from wordfreq import zipf_frequency

    rows = []
    for t in texts:
        ws = t.split()
        words = [m.group(0) for w in ws for m in [WORD_RE.search(w)] if m]
        zipfs = np.array([zipf_frequency(w.lower(), "en") for w in words]) if words else np.zeros(1)
        prev_end = [True] + [w.endswith((".", "!", "?")) for w in ws[:-1]]
        caps = [w[:1].isupper() for w, start in zip(ws, prev_end) if not start]
        rows.append({
            "rare_word_rate": float((zipfs < 3).mean()),
            "neg_mean_zipf": float(-zipfs.mean()),
            "tokens_per_word": len(tokenizer.encode(t)) / max(1, len(ws)),
            "digit_rate": float(np.mean([any(c.isdigit() for c in w) for w in ws])) if ws else 0.0,
            "capital_rate": float(np.mean(caps)) if caps else 0.0,
        })
    return pd.DataFrame(rows)


def crossfit_residual(y: np.ndarray, X: np.ndarray, folds: int = 5, seed: int = 0) -> tuple[np.ndarray, float]:
    """Out-of-fold residual of y after a linear fit on X (label-blind: the fit never sees membership).
    Returns (residual, out-of-fold R^2)."""
    from sklearn.linear_model import LinearRegression
    from sklearn.model_selection import KFold

    pred = np.zeros_like(y, dtype=float)
    for tr, te in KFold(folds, shuffle=True, random_state=seed).split(X):
        pred[te] = LinearRegression().fit(X[tr], y[tr]).predict(X[te])
    r2 = 1 - ((y - pred) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    return y - pred, float(r2)


def matched_indices(X: np.ndarray, labels: np.ndarray, seed: int, caliper_sd: float = 0.1) -> np.ndarray:
    """1:1 nearest-neighbour matching on a logistic propensity score fitted on rarity features,
    without replacement, members visited in random order (the seed). Returns kept row indices.
    After matching, members and non-members have the same rarity distribution, so a score that
    only tracks rarity should fall to AUC ~0.5 on the matched set."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler

    Xs = StandardScaler().fit_transform(X)
    ps = LogisticRegression(max_iter=2000).fit(Xs, labels).predict_proba(Xs)[:, 1]
    logit = np.log(ps / (1 - ps))
    caliper = caliper_sd * logit.std()
    rng = np.random.default_rng(seed)
    mem = rng.permutation(np.where(labels == 1)[0])
    free = set(np.where(labels == 0)[0].tolist())
    non = np.array(sorted(free))
    used = np.zeros(len(labels), dtype=bool)
    keep = []
    for i in mem:
        d = np.abs(logit[non] - logit[i])
        d[used[non]] = np.inf
        j = int(np.argmin(d))
        if d[j] <= caliper:
            used[non[j]] = True
            keep += [i, non[j]]
    return np.array(sorted(keep))

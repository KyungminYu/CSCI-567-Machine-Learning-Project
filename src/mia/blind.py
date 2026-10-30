"""Model-free ("blind") baselines for the temporal-shift alternative hypothesis (H1).

If a classifier that never queries the LLM separates members from non-members as well
as Min-K% does, then WikiMIA's labels are predictable from surface features of the text
(the date split), and Min-K%'s AUC cannot be attributed to membership alone.
Scores are out-of-fold so no text is scored by a classifier trained on it.
"""
from __future__ import annotations

import re

import numpy as np
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline

YEAR_RE = re.compile(r"\b(1[5-9]\d\d|20\d\d)\b")


def _oof_scores(make_clf, texts: list[str], labels: np.ndarray, folds: int, seed: int) -> np.ndarray:
    scores = np.zeros(len(texts))
    skf = StratifiedKFold(n_splits=folds, shuffle=True, random_state=seed)
    arr = np.asarray(texts, dtype=object)
    for train, test in skf.split(arr, labels):
        clf = make_clf()
        clf.fit(arr[train], labels[train])
        scores[test] = clf.predict_proba(arr[test])[:, 1]
    return scores


def bag_of_words(texts, labels, folds: int = 5, seed: int = 0) -> np.ndarray:
    return _oof_scores(
        lambda: make_pipeline(CountVectorizer(ngram_range=(1, 2), min_df=1), MultinomialNB()),
        texts, labels, folds, seed,
    )


def tfidf_logreg(texts, labels, folds: int = 5, seed: int = 0) -> np.ndarray:
    return _oof_scores(
        lambda: make_pipeline(
            TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True), LogisticRegression(C=10, max_iter=2000)
        ),
        texts, labels, folds, seed,
    )


def latest_year(texts: list[str]) -> tuple[np.ndarray, float]:
    """No training at all: score = -(latest 4-digit year mentioned). Texts without a year get
    the median score. Returns (scores, fraction of texts that mention a year)."""
    years = [max((int(y) for y in YEAR_RE.findall(t)), default=None) for t in texts]
    has = np.array([y is not None for y in years])
    vals = np.array([-(y if y is not None else 0) for y in years], dtype=float)
    if has.any():
        vals[~has] = np.median(vals[has])
    return vals, float(has.mean())


BLIND_METHODS = {"blind_bow_nb": bag_of_words, "blind_tfidf_lr": tfidf_logreg}

"""Membership scores. Higher = more likely a member. Definitions follow the official repo
(third_party/detect-pretrain-code/src/run.py) up to the sign flip noted in each function."""
from __future__ import annotations

import zlib

import numpy as np

from .scoring import TokenStats

MINK_RATIOS = (0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6)


def _lowest_k_mean(values: np.ndarray, ratio: float) -> float:
    # Official: int(len * ratio) tokens; we keep at least one so very short texts don't give NaN.
    k = max(1, int(len(values) * ratio))
    return float(np.sort(values)[:k].mean())


def loss(s: TokenStats) -> float:
    """PPL baseline (Yeom et al. 2018): average log-likelihood (= -loss)."""
    return s.mean_logprob


def zlib_ratio(s: TokenStats, text: str) -> float:
    """Carlini et al. 2021: loss normalised by zlib entropy. Official stores loss/zlib; we negate."""
    return s.mean_logprob / len(zlib.compress(text.encode("utf-8")))


def lowercase_ratio(s: TokenStats, s_lower: TokenStats) -> float:
    """Carlini et al. 2021: loss(lowercased) / loss(original). Official stores the negation."""
    return (-s_lower.mean_logprob) / (-s.mean_logprob)


def ref_calibrated(s: TokenStats, s_ref: TokenStats) -> float:
    """Carlini et al. 2021 'Smaller Ref': loss_ref - loss_target."""
    return s.mean_logprob - s_ref.mean_logprob


def min_k(s: TokenStats, ratio: float) -> float:
    """Min-K% Prob (Shi et al. 2024): mean of the k% lowest token log-probs."""
    return _lowest_k_mean(s.logprobs, ratio)


def min_k_plus_plus(s: TokenStats, ratio: float) -> float:
    """Min-K%++ (Zhang et al. 2024): token log-prob standardised by the model's own
    next-token distribution, then the same lowest-k% mean. Extension, not in the original paper."""
    z = (s.logprobs - s.mu) / np.maximum(s.sigma, 1e-6)
    return _lowest_k_mean(z, ratio)


def compute_all(
    texts: list[str],
    target: list[TokenStats],
    target_lower: list[TokenStats] | None = None,
    ref: list[TokenStats] | None = None,
) -> dict[str, np.ndarray]:
    scores: dict[str, list[float]] = {"loss": [], "zlib": []}
    if target_lower is not None:
        scores["lowercase"] = []
    if ref is not None:
        scores["ref"] = []
    for r in MINK_RATIOS:
        scores[f"mink_{int(r * 100)}"] = []
    for r in MINK_RATIOS:
        scores[f"minkpp_{int(r * 100)}"] = []

    for i, (text, s) in enumerate(zip(texts, target)):
        scores["loss"].append(loss(s))
        scores["zlib"].append(zlib_ratio(s, text))
        if target_lower is not None:
            scores["lowercase"].append(lowercase_ratio(s, target_lower[i]))
        if ref is not None:
            scores["ref"].append(ref_calibrated(s, ref[i]))
        for r in MINK_RATIOS:
            scores[f"mink_{int(r * 100)}"].append(min_k(s, r))
            scores[f"minkpp_{int(r * 100)}"].append(min_k_plus_plus(s, r))
    return {k: np.asarray(v) for k, v in scores.items()}

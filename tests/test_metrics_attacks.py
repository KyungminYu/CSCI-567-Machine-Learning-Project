import numpy as np
import pytest

from mia import attacks
from mia.metrics import evaluate, tpr_at_fpr
from mia.scoring import TokenStats


def stats(lp):
    lp = np.asarray(lp, dtype=float)
    return TokenStats(lp, np.zeros_like(lp), np.ones_like(lp))


def test_auc_perfect_and_inverted():
    labels = np.array([0, 0, 1, 1])
    assert evaluate(np.array([0.1, 0.2, 0.8, 0.9]), labels, ci=False)["auc"] == 1.0
    assert evaluate(np.array([0.9, 0.8, 0.2, 0.1]), labels, ci=False)["auc"] == 0.0


def test_tpr_at_fpr_matches_official_rule():
    rng = np.random.default_rng(0)
    labels = rng.integers(0, 2, 500)
    scores = labels + rng.normal(0, 1, 500)
    from sklearn.metrics import roc_curve
    fpr, tpr, _ = roc_curve(labels, scores)
    assert tpr_at_fpr(scores, labels, 0.05) == tpr[np.where(fpr < 0.05)[0][-1]]


def test_min_k_takes_lowest_tokens():
    s = stats([-0.1, -5.0, -0.2, -3.0, -0.3, -0.4, -0.5, -0.6, -0.7, -0.8])
    assert attacks.min_k(s, 0.2) == pytest.approx(-4.0)  # mean of two lowest
    assert attacks.min_k(s, 0.01) == pytest.approx(-5.0)  # never empty


def test_sign_convention_member_scores_higher():
    member, non = stats([-1.0] * 10), stats([-1.0] * 8 + [-9.0, -9.0])
    for fn in (attacks.loss, lambda s: attacks.min_k(s, 0.2)):
        assert fn(member) > fn(non)
    assert attacks.ref_calibrated(member, non) > attacks.ref_calibrated(non, member)


def test_paired_bootstrap_identical_scores_is_zero():
    from mia.metrics import paired_bootstrap_auc_diff
    rng = np.random.default_rng(1)
    labels = rng.integers(0, 2, 200)
    s = labels + rng.normal(0, 1, 200)
    r = paired_bootstrap_auc_diff(s, s, labels, n=200)
    assert r["diff"] == 0 and r["lo"] == 0 and r["hi"] == 0

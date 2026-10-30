"""Our batched scorer must reproduce the official per-text computation (run.py:calculatePerplexity)."""
import numpy as np
import pytest
import torch

from mia.models import load_lm
from mia.scoring import token_stats

MODEL = "EleutherAI/pythia-70m"
TEXTS = [
    "The 2010 FIFA World Cup was held in South Africa.",
    "Short text.",
    "Membership inference asks whether a given example was part of the training set of a model.",
]


def official_logprobs(text, model, tok):
    ids = torch.tensor(tok.encode(text)).unsqueeze(0)
    with torch.no_grad():
        logits = model(ids, labels=ids).logits
    lp = torch.log_softmax(logits, dim=-1)
    return np.array([lp[0, i, t].item() for i, t in enumerate(ids[0][1:])])


@pytest.fixture(scope="module")
def lm():
    try:
        return load_lm(MODEL, device="cpu", dtype="float32")
    except OSError as e:  # offline and not cached
        pytest.skip(f"cannot load {MODEL}: {e}")


def test_unbatched_equals_official(lm):
    model, tok = lm
    for text, s in zip(TEXTS, token_stats(model, tok, TEXTS, batch_size=1)):
        np.testing.assert_allclose(s.logprobs, official_logprobs(text, model, tok), atol=1e-5)
        assert np.all(s.sigma >= 0) and np.all(s.mu <= 0)


def test_batched_close_to_official(lm):
    # Padded batches take different matmul kernels; differences are float noise (~1e-3), not logic.
    model, tok = lm
    for text, s in zip(TEXTS, token_stats(model, tok, TEXTS, batch_size=3)):
        np.testing.assert_allclose(s.logprobs, official_logprobs(text, model, tok), atol=5e-3)

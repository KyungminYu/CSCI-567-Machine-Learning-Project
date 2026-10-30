"""One forward pass per text -> per-token statistics that every attack is computed from.

Matches the official implementation: the text is tokenized without special tokens
(`tokenizer.encode`, no BOS for Pythia/NeoX), and token t is scored by
log p(x_t | x_<t) for t = 1..T-1 (the first token has no prediction).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import torch
from tqdm import tqdm


@dataclass
class TokenStats:
    logprobs: np.ndarray  # log p(x_t | x_<t)
    mu: np.ndarray  # E_{z ~ p(.|x_<t)}[log p(z)]          (for Min-K%++)
    sigma: np.ndarray  # Std_{z ~ p(.|x_<t)}[log p(z)]     (for Min-K%++)

    @property
    def mean_logprob(self) -> float:
        """Average log-likelihood = -loss; exp(-mean_logprob) is perplexity."""
        return float(self.logprobs.mean())


@torch.no_grad()
def token_stats(model, tokenizer, texts: list[str], batch_size: int = 8, desc: str = "") -> list[TokenStats]:
    device = next(model.parameters()).device
    encoded = [tokenizer.encode(t) for t in texts]
    # Sort by length so padded batches waste little compute; restore order at the end.
    order = sorted(range(len(texts)), key=lambda i: len(encoded[i]))
    out: list[TokenStats | None] = [None] * len(texts)

    for start in tqdm(range(0, len(order), batch_size), desc=desc or "scoring", leave=False):
        idx = order[start : start + batch_size]
        seqs = [encoded[i] for i in idx]
        max_len = max(len(s) for s in seqs)
        input_ids = torch.full((len(seqs), max_len), tokenizer.pad_token_id, dtype=torch.long)
        attn = torch.zeros_like(input_ids)
        for row, s in enumerate(seqs):
            input_ids[row, : len(s)] = torch.tensor(s)
            attn[row, : len(s)] = 1
        input_ids, attn = input_ids.to(device), attn.to(device)

        logits = model(input_ids=input_ids, attention_mask=attn).logits[:, :-1].float()
        logp = torch.log_softmax(logits, dim=-1)
        target = input_ids[:, 1:]
        tok_lp = logp.gather(-1, target.unsqueeze(-1)).squeeze(-1)
        p = logp.exp()
        mu = (p * logp).sum(-1)
        sigma = ((p * logp.square()).sum(-1) - mu.square()).clamp_min(0).sqrt()

        tok_lp, mu, sigma = tok_lp.cpu().numpy(), mu.cpu().numpy(), sigma.cpu().numpy()
        for row, i in enumerate(idx):
            n = len(seqs[row]) - 1
            out[i] = TokenStats(tok_lp[row, :n], mu[row, :n], sigma[row, :n])
    return out  # type: ignore[return-value]

"""Positive control for the H1 experiment: can Min-K% detect membership on the Pile IID split
when we *know* the documents were trained on, and how many exposures does it take?

The Pile IID null result (Min-K% AUC ~0.5) has two readings: (a) WikiMIA's AUC came from the
date gap, or (b) the pipeline / benchmark simply cannot surface membership. This control rules
out (b) and calibrates the effect size: we continue training Pythia on Pile-test Wikipedia docs
(non-members of the original model), each group seen a known number of times, then score them.

  groups (disjoint, random, same size):  0x (held out) | 1x | 4x | 16x
  one fine-tuning run per seed; all exposures are interleaved in one shuffled stream together
  with `--filler` Pile-*train* Wikipedia docs (already members, seen once more), so target docs are
  diluted and repeated docs are spread over the run rather than seen back-to-back.
  Fine-tuning still over-states pretraining memorisation (recency, small run); treat the AUCs as
  "detectable once trained on", not as a calibration of single exposure in pretraining.

  mia-exposure --model EleutherAI/pythia-160m --seeds 0 1 2
  -> results/exposure/<model>/seed<k>/{scores.csv, metrics.json, config.json}
     results/summary/exposure_<model>.md
"""
from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import roc_auc_score

from .. import attacks
from ..data import load_jsonl
from ..models import load_lm, pick_device
from ..scoring import token_stats

EXPOSURES = (0, 1, 4, 16)


def finetune(model, tok, texts: list[str], counts: list[int], lr: float, batch_size: int, max_tokens: int,
             seed: int, device: str, filler: list[str] = ()) -> list[float]:
    stream = [t for t, c in zip(texts, counts) for _ in range(c)] + list(filler)
    random.Random(seed).shuffle(stream)
    torch.manual_seed(seed)
    model.train()
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.0)
    steps = (len(stream) + batch_size - 1) // batch_size
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: 1 - s / steps)
    losses = []
    for i in range(0, len(stream), batch_size):
        enc = tok(stream[i: i + batch_size], return_tensors="pt", padding=True, truncation=True,
                  max_length=max_tokens)
        ids, attn = enc["input_ids"].to(device), enc["attention_mask"].to(device)
        labels = ids.masked_fill(attn == 0, -100)
        loss = model(input_ids=ids, attention_mask=attn, labels=labels).loss
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step(), sched.step(), opt.zero_grad(set_to_none=True)
        losses.append(float(loss.detach()))
        if len(losses) % 50 == 0 or len(losses) == steps:
            print(f"  step {len(losses)}/{steps} loss={np.mean(losses[-50:]):.3f}", flush=True)
    model.eval()
    return losses


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--model", default="EleutherAI/pythia-160m")
    p.add_argument("--docs", default="data/pileiid256.jsonl", help="non-members (label 0) are the candidate pool")
    p.add_argument("--eval-lengths", type=int, nargs="+", default=[64, 256])
    p.add_argument("--per-group", type=int, default=150)
    p.add_argument("--filler", type=int, default=1000, help="Pile-train members mixed into the stream")
    p.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    p.add_argument("--lr", type=float, default=5e-6)
    p.add_argument("--batch-size", type=int, default=4)
    p.add_argument("--max-tokens", type=int, default=512)
    p.add_argument("--device", default="auto")
    p.add_argument("--out", default="results")
    args = p.parse_args(argv)
    device = pick_device(args.device)

    rows_all = load_jsonl(args.docs)
    pool = [e.text for e in rows_all if e.label == 0]
    filler = [e.text for e in rows_all if e.label == 1][: args.filler]
    slug = args.model.split("/")[-1]
    rows = []
    for seed in args.seeds:
        t0 = time.time()
        docs = random.Random(seed).sample(pool, args.per_group * len(EXPOSURES))
        group = np.repeat(EXPOSURES, args.per_group)
        model, tok = load_lm(args.model, device, "float32")  # fp32 for stable fine-tuning
        tok.padding_side = "right"
        train_idx = [i for i, g in enumerate(group) if g > 0]
        losses = finetune(model, tok, [docs[i] for i in train_idx], [int(group[i]) for i in train_idx],
                          args.lr, args.batch_size, args.max_tokens, seed, device, filler)

        out_dir = Path(args.out) / "exposure" / slug / f"seed{seed}"
        out_dir.mkdir(parents=True, exist_ok=True)
        frame = {"exposures": group}
        metrics = {}
        for L in args.eval_lengths:
            texts = [" ".join(d.split()[:L]) for d in docs]
            stats = token_stats(model, tok, texts, args.batch_size, desc=f"seed{seed} L{L}")
            for name, fn in [("mink_20", lambda s: attacks.min_k(s, 0.2)), ("loss", attacks.loss)]:
                v = np.array([fn(s) for s in stats])
                frame[f"{name}_L{L}"] = v
                for k in EXPOSURES[1:]:
                    m = (group == 0) | (group == k)
                    auc = roc_auc_score((group[m] == k).astype(int), v[m])
                    metrics[f"{name}_L{L}_{k}x"] = auc
                    rows.append({"seed": seed, "length": L, "method": name, "exposures": k, "auc": auc})
        pd.DataFrame(frame).to_csv(out_dir / "scores.csv", index=False)
        (out_dir / "metrics.json").write_text(json.dumps(metrics, indent=2))
        (out_dir / "config.json").write_text(json.dumps(
            {**vars(args), "seed": seed, "device": device, "train_steps": len(losses),
             "first_loss": losses[0], "last_loss": losses[-1], "seconds": round(time.time() - t0, 1)}, indent=2))
        print(f"[seed {seed}] " + "  ".join(f"{k}={v:.3f}" for k, v in metrics.items() if k.startswith("mink")),
              flush=True)
        del model
        if device == "mps":
            torch.mps.empty_cache()

    df = pd.DataFrame(rows)
    agg = df.groupby(["method", "length", "exposures"])["auc"].agg(["mean", "std", "count"]).reset_index()
    summary = Path(args.out) / "summary" / f"exposure_{slug}.md"
    summary.parent.mkdir(parents=True, exist_ok=True)
    summary.write_text(agg.to_markdown(index=False, floatfmt=".3f") + "\n")
    print(agg.to_markdown(index=False, floatfmt=".3f"))


if __name__ == "__main__":
    main()

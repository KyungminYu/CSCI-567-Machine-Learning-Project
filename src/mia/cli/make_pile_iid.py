"""Build a temporally *matched* membership benchmark for H1 (no date shift between classes).

Members     = Wikipedia (en) documents from the Pile *train* split (Pythia was trained on these).
Non-members = Wikipedia (en) documents from the Pile *test* split (never trained on).
Both come from the same 2020 Wikipedia dump and were split at random by the Pile authors,
so the only systematic difference between the classes is membership. This mirrors MIMIR's
Wikipedia setting (Duan et al. 2024), which is gated on the Hub; we rebuild it from the
public `monology/pile-uncopyrighted` mirror instead.

Every document is required to have >= max(lengths) words, and the same documents are
truncated to each length, so text length cannot differ between classes or between lengths.

  mia-pile-iid --n 1000 --lengths 32 64 128 256
  -> data/pileiid{L}.jsonl  (input, label)  usable via `mia-run --benchmark data/pileiid64.jsonl`
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

REPO = "hf://datasets/monology/pile-uncopyrighted"
SPLITS = {1: f"{REPO}/train/00.jsonl.zst", 0: f"{REPO}/test.jsonl.zst"}
SUBSET = "Wikipedia (en)"


def _body_words(text: str) -> list[str]:
    # Pile Wikipedia docs start with the article title on its own line; drop it so the
    # excerpt starts at the lead sentence, like WikiMIA.
    parts = text.strip().split("\n", 1)
    body = parts[1] if len(parts) == 2 else parts[0]
    return body.split()


def collect(path: str, n: int, min_words: int, pool_factor: int, seed: int) -> list[list[str]]:
    """Stream `path`, keep Wikipedia docs with >= min_words words, then sample n of them at random
    from the first n*pool_factor matches (so we do not just take the head of the shard)."""
    from datasets import load_dataset

    ds = load_dataset("json", data_files=path, split="train", streaming=True)
    pool: list[list[str]] = []
    for row in ds:
        if row["meta"]["pile_set_name"] != SUBSET:
            continue
        words = _body_words(row["text"])
        if len(words) >= min_words:
            pool.append(words)
            if len(pool) >= n * pool_factor:
                break
    if len(pool) < n:
        raise SystemExit(f"only {len(pool)} usable docs in {path}")
    return random.Random(seed).sample(pool, n)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--n", type=int, default=1000, help="documents per class")
    p.add_argument("--lengths", type=int, nargs="+", default=[32, 64, 128, 256])
    p.add_argument("--pool-factor", type=int, default=2)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--out", default="data")
    args = p.parse_args(argv)

    min_words = max(args.lengths)
    docs = {label: collect(path, args.n, min_words, args.pool_factor, args.seed) for label, path in SPLITS.items()}
    Path(args.out).mkdir(parents=True, exist_ok=True)
    for length in args.lengths:
        path = Path(args.out) / f"pileiid{length}.jsonl"
        rows = [(" ".join(w[:length]), label) for label, ds in docs.items() for w in ds]
        random.Random(args.seed).shuffle(rows)
        with open(path, "w") as f:
            for text, label in rows:
                f.write(json.dumps({"input": text, "label": label}) + "\n")
        print(f"wrote {path} ({len(rows)} rows)")


if __name__ == "__main__":
    main()

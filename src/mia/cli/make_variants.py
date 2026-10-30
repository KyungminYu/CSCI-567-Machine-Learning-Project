"""Write controlled variants of WikiMIA as .jsonl benchmarks (input/label), for H1 experiments.

  mia-variants --variant yearmask
  -> data/wikimia{L}_yearmask.jsonl, usable via `mia-run --benchmark data/wikimia32_yearmask.jsonl`

yearmask: every 4-digit year is replaced by the same placeholder in members and non-members,
removing the most explicit date cue while leaving the rest of the text unchanged.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from ..blind import YEAR_RE
from ..data import load_wikimia

VARIANTS = {"yearmask": lambda t: YEAR_RE.sub("that year", t)}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--variant", choices=sorted(VARIANTS), default="yearmask")
    p.add_argument("--lengths", type=int, nargs="+", default=[32, 64, 128, 256])
    p.add_argument("--out", default="data")
    args = p.parse_args(argv)

    fn = VARIANTS[args.variant]
    Path(args.out).mkdir(parents=True, exist_ok=True)
    for length in args.lengths:
        path = Path(args.out) / f"wikimia{length}_{args.variant}.jsonl"
        with open(path, "w") as f:
            for ex in load_wikimia(length):
                f.write(json.dumps({"input": fn(ex.text), "label": ex.label}) + "\n")
        print(f"wrote {path}")


if __name__ == "__main__":
    main()

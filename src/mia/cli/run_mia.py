"""Score a benchmark with every model-based attack.

  mia-run --model EleutherAI/pythia-2.8b --ref-model EleutherAI/pythia-70m --lengths 32 64 128 256
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

from .. import attacks
from ..data import benchmark_tag, load_benchmark
from ..models import load_lm, pick_device
from ..results import model_slug, save_run
from ..scoring import token_stats


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--model", required=True, help="target LM (HF id)")
    p.add_argument("--ref-model", default=None, help="smaller reference LM for the 'ref' baseline")
    p.add_argument("--benchmark", default="wikimia", help="'wikimia' or a .jsonl with input/label")
    p.add_argument("--lengths", type=int, nargs="+", default=[32, 64, 128, 256])
    p.add_argument("--device", default="auto")
    p.add_argument("--dtype", default="auto", choices=["auto", "float32", "float16", "bfloat16"])
    p.add_argument("--batch-size", type=int, default=8)
    p.add_argument("--limit", type=int, default=None, help="score only the first N examples (smoke test)")
    p.add_argument("--no-lowercase", action="store_true", help="skip the lowercase baseline (saves a pass)")
    p.add_argument("--run-name", default=None, help="results subdir name (default: model slug)")
    p.add_argument("--out", default="results")
    args = p.parse_args(argv)

    device = pick_device(args.device)
    print(f"[run] device={device} model={args.model} ref={args.ref_model}")
    model, tok = load_lm(args.model, device, args.dtype)
    ref = load_lm(args.ref_model, device, args.dtype) if args.ref_model else None

    lengths = args.lengths if args.benchmark == "wikimia" else [None]
    for length in lengths:
        data = load_benchmark(args.benchmark, length)[: args.limit]
        texts, labels = [e.text for e in data], [e.label for e in data]
        tag = benchmark_tag(args.benchmark, length)
        t0 = time.time()

        target = token_stats(model, tok, texts, args.batch_size, desc=f"{tag} target")
        lower = None if args.no_lowercase else token_stats(
            model, tok, [t.lower() for t in texts], args.batch_size, desc=f"{tag} lower"
        )
        ref_stats = token_stats(*ref, texts, args.batch_size, desc=f"{tag} ref") if ref else None
        scores = attacks.compute_all(texts, target, lower, ref_stats)

        run = args.run_name or model_slug(args.model)
        config = {**vars(args), "length": length, "device": device, "seconds": round(time.time() - t0, 1)}
        metrics = save_run(Path(args.out) / tag / run, texts, labels, scores, config)
        best = max(metrics.items(), key=lambda kv: kv[1]["auc"])
        print(
            f"[{tag}] n={len(texts)}  loss AUC={metrics['loss']['auc']:.3f}  "
            f"mink_20 AUC={metrics['mink_20']['auc']:.3f}  best={best[0]} {best[1]['auc']:.3f}  "
            f"({config['seconds']}s)"
        )


if __name__ == "__main__":
    main()

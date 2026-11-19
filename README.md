# Detecting Pretraining Data from LLMs — reproduction & stress test

CSCI 567 project (Yelyn Yoo, Seunghyoun Byoun, Kyungmin Yu, Hyewoen Kim).
Paper: Shi et al., *Detecting Pretraining Data from Large Language Models*, ICLR 2024
([arXiv](https://arxiv.org/abs/2310.16789), [official code](https://github.com/swj0419/detect-pretrain-code)).

## Quick start

```bash
git clone --recursive <this repo> && cd <repo>
bash scripts/setup_env.sh        # .venv with Python 3.11 (uv > conda > python3.11), deps, submodule
source .venv/bin/activate
make test                        # unit tests; checks our scorer == official scorer on pythia-70m
make smoke                       # ~1 min end-to-end run
```

Works on Apple Silicon (MPS), CUDA and CPU; device and dtype are picked automatically
(`--device`, `--dtype` to override). On a CUDA cluster (e.g. USC CARC) install the matching
`torch` wheel first, then run the setup script.

## Experiments

| Make target | What it runs | Output |
|---|---|---|
| `make official` | Authors' code, unchanged: Pythia-2.8B target, Pythia-70M ref, WikiMIA 32/64/128/256 | `results/official/` |
| `make wikimia` | Our implementation, Pythia 160M → 2.8B, all lengths, all attacks | `results/wikimia{L}/<model>/` |
| `make blind` | **H1**: model-free classifiers (BoW, TF-IDF, latest-year rule) | `results/wikimia{L}/blind/` |
| `make h1-yearmask` | **H1 control**: mask every year, rerun blind + Pythia-2.8B | `results/wikimia{L}_yearmask/` |
| `make h1-iid` | **H1 discriminating test**: Pile-train vs Pile-test Wikipedia (random split, no date gap), Pythia 160M → 2.8B, + WikiMIA comparison table/figure | `results/pileiid{L}/`, `results/summary/h1_*` |
| `make h1-exposure` | **Positive control**: continue training Pythia-160M on Pile-test docs seen 0/1/4/16x, 3 seeds | `results/exposure/`, `results/summary/exposure_*` |
| `make h2` | Lexical-rarity check (second alternative) on saved scores | `results/summary/h2_rarity.json` |
| `make report` | Report figures and appendix tables | `report/1120_draft/` |
| `make summary` | Tables (Markdown + LaTeX) from every `metrics.json` | `results/summary/` |

Single runs: `mia-run --model EleutherAI/pythia-1.4b --ref-model EleutherAI/pythia-70m --lengths 64`,
or any `.jsonl` with `input`/`label` fields via `--benchmark path.jsonl`.

## Code layout

```
src/mia/
  data.py        WikiMIA / jsonl loaders -> Example(text, label)   (label 1 = member)
  models.py      HF model loading, device (cuda/mps/cpu) + dtype selection
  scoring.py     one forward pass -> per-token log p, plus mean/std of log p under the model (Min-K%++)
  attacks.py     PPL, Zlib, Lowercase, Smaller-Ref, Min-K% (k sweep), Min-K%++ ; higher score = member
  metrics.py     AUC (+ bootstrap CI), TPR@5%/1%FPR, best balanced accuracy
  blind.py       model-free baselines for H1
  cli/make_pile_iid.py  builds the temporally matched Pile IID benchmark (H1)
  cli/compare_h1.py     WikiMIA vs Pile IID: AUC, subsample sd, bootstrap CIs, figure
  cli/exposure_control.py  positive control (known-exposure injection)
  rarity.py, cli/run_h2.py lexical-rarity features, residual and matched AUC (H2)
  results.py     results/<benchmark>/<run>/{scores.csv, metrics.json, config.json}
  cli/           run_mia, run_blind, make_variants, summarize
third_party/detect-pretrain-code   official repo (git submodule, untouched)
report/        milestone deliverables: 1009_proposal/, 1030_checkin/ (see report/README.md)
```

All attacks share one convention (higher = more likely member), so every metric and plot is
attack-agnostic; per-example scores are saved so new analyses never need a model re-run.
`tests/test_scoring_matches_official.py` checks our batched scorer against the authors' per-text code.

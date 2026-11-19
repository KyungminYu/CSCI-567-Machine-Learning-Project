PY := .venv/bin/python
REF := EleutherAI/pythia-70m
# Pythia family = the paper's open, pre-2023 models that fit on a 24GB laptop.
PYTHIA := EleutherAI/pythia-160m EleutherAI/pythia-410m EleutherAI/pythia-1.4b EleutherAI/pythia-2.8b

.PHONY: setup test smoke official wikimia blind h1-yearmask h1-iid h1-exposure h2 report summary all

setup:            ## create .venv, install deps, pull the official repo submodule
	bash scripts/setup_env.sh

test:             ## unit tests (incl. our scorer == official scorer on pythia-70m)
	$(PY) -m pytest -q

smoke:            ## 1-minute end-to-end check
	$(PY) -m mia.cli.run_mia --model EleutherAI/pythia-70m --ref-model $(REF) --lengths 32 --limit 64 --out results/_smoke

official:         ## authors' code, Pythia-2.8B target / Pythia-70M ref
	bash scripts/run_official.sh EleutherAI/pythia-2.8b $(REF) 32 64 128 256

wikimia:          ## our implementation across Pythia sizes and all WikiMIA lengths
	for m in $(PYTHIA); do $(PY) -m mia.cli.run_mia --model $$m --ref-model $(REF); done

blind:            ## H1: model-free baselines
	$(PY) -m mia.cli.run_blind

H1_MODEL := EleutherAI/pythia-2.8b
h1-yearmask:      ## H1 control: same attacks + blind baselines with every year masked
	$(PY) -m mia.cli.make_variants --variant yearmask
	for L in 32 64 128 256; do \
	  $(PY) -m mia.cli.run_blind --benchmark data/wikimia$${L}_yearmask.jsonl; \
	  $(PY) -m mia.cli.run_mia --model $(H1_MODEL) --ref-model $(REF) --benchmark data/wikimia$${L}_yearmask.jsonl; \
	done

h1-iid:           ## H1 discriminating exp: Pile train/test Wikipedia (no temporal shift), all Pythia sizes
	$(PY) -m mia.cli.make_pile_iid --n 1000
	for L in 32 64 128 256; do $(PY) -m mia.cli.run_blind --benchmark data/pileiid$${L}.jsonl; done
	for m in $(PYTHIA); do for L in 32 64 128 256; do \
	  $(PY) -m mia.cli.run_mia --model $$m --ref-model $(REF) --benchmark data/pileiid$${L}.jsonl; \
	done; done
	$(PY) -m mia.cli.compare_h1

h1-exposure:      ## positive control: inject Pile-test docs 0/1/4/16x into Pythia-160M, 3 seeds
	$(PY) -m mia.cli.exposure_control --model EleutherAI/pythia-160m --seeds 0 1 2

h2:               ## lexical-rarity check on saved scores (no model re-run)
	$(PY) -m mia.cli.run_h2 --runs $(foreach L,32 64 128 256,results/wikimia$(L)/pythia-2.8b results/pileiid$(L)/pythia-2.8b)

report:           ## report figures and appendix tables -> report/1120_draft/
	$(PY) report/1120_draft/make_figures.py

summary:          ## tables -> results/summary/
	$(PY) -m mia.cli.summarize

all: test official wikimia blind h1-yearmask h1-iid h1-exposure h2 summary report

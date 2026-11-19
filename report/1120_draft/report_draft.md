# Report review draft — due November 20, 2026

> Status: structure only. Complete this document after receiving TA feedback at the October 30 check-in. Bracketed items are not completed work or established conclusions.

## 1. Introduction

- Paper and problem: detecting whether text appeared in an LLM's pretraining data.
- Why the problem matters: [add after TA feedback].
- Central claim of Shi et al.: [summarize in one or two sentences].
- Our report question/contribution: [finalize after TA feedback].

## 2. Background and method

### 2.1 Min-K% Prob

- Define the score and membership decision rule.
- Explain the low-probability outlier-token intuition.
- State evaluation metrics.

### 2.2 Original paper experiments

- WikiMIA setup.
- Compared models and baselines.
- Copyrighted-book, contamination, and unlearning case studies.
- [Decide which original-paper results belong in the main text.]

## 3. Reproduction

### 3.1 Setup

- Official repository and version.
- Target/reference models.
- Dataset lengths and evaluation metrics.
- Hardware and software environment.

### 3.2 Results

- [Insert one compact main reproduction table.]
- [Summarize agreement or disagreement with the paper.]
- [Move full model/length sweeps to the appendix.]

## 4. Alternative hypothesis

### 4.1 H1: temporal distribution shift

- Hypothesis: [refine after TA feedback].
- Prediction: [state a measurable prediction].
- Potential controls: [select after TA feedback].

### 4.2 H2: familiarity rather than verbatim exposure

- Hypothesis: [refine after TA feedback].
- Prediction: [state a measurable prediction].
- Potential controls: [select after TA feedback].

## 5. Experimental design

> Choose the final scope only after the October 30 discussion.

### 5.1 Primary experiment

- Research question: [TBD].
- Dataset/control construction: [TBD].
- Models and baselines: [TBD].
- Metrics and statistical test: [TBD].
- Expected failure modes: [TBD].

### 5.2 Optional secondary experiment

- [Include only if approved and feasible.]

## 6. Preliminary results

- [Insert results obtained after the experimental design is approved.]
- [Separate observations from causal conclusions.]
- [Add uncertainty estimates and limitations.]

## 7. Discussion

- What was reproduced?
- What alternative explanation remains plausible?
- What evidence would distinguish membership from confounds?
- Limitations and threats to validity.

## 8. Conclusion

- [Write after results and discussion are complete.]

## Appendix

- Full length and model-size sweeps.
- Additional baselines.
- Implementation and reproducibility details.
- Additional figures and tables.

## Questions to resolve at the October 30 check-in

- Is a benchmark-confound analysis suitable as the report's main contribution?
- Which single controlled experiment should be prioritized?
- Which reproduction results belong in the four-page report versus the appendix?

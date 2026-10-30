<!-- 10/9 Gradescope 1차 제출본 (팀 + 논문 + 2~3문장 설명). 제출한 원문 그대로 보관. -->

Team Member: Yelyn Yoo(yelynyoo@usc.edu), Seunghyoun Byoun(sbyoun@usc.edu), Kyungmin Yu(yukyungm@usc.edu), Hyewoen Kim(hyewoenk@usc.edu)

Detecting Pretraining Data from Large Language Models — Weijia Shi et al., ICLR 2024.

https://arxiv.org/abs/2310.16789

https://github.com/swj0419/detect-pretrain-code

This paper relates to generalization and evaluation, particularly LLM benchmark contamination. Its central claim is that membership in an LLM’s pretraining data can be detected without access to the training corpus, a reference model, or any additional training by averaging the log probabilities of the K% lowest-probability tokens in a text. Because unseen texts are more likely to contain low-probability outlier tokens, the proposed Min-K% Prob method can distinguish seen from unseen examples and outperform prior detection baselines.

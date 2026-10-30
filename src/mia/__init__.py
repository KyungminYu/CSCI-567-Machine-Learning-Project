"""Pretraining-data detection (membership inference) for LLMs.

Convention used everywhere in this package: every attack returns a *membership
score* where HIGHER means "more likely seen in pretraining" (label 1).
The official repo stores the opposite sign and negates inside its ROC code;
we flip once at score time so metrics never need to know which attack ran.
"""

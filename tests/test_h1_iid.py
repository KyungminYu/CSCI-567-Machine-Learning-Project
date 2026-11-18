import numpy as np

from mia.cli.compare_h1 import subsample_aucs
from mia.cli.make_pile_iid import _body_words


def test_body_words_drops_title_line():
    assert _body_words("Ox beetle\n\nStrategus aloeus is a beetle.") == ["Strategus", "aloeus", "is", "a", "beetle."]
    assert _body_words("single line only") == ["single", "line", "only"]


def test_subsample_aucs_perfect_and_stratified():
    labels = np.array([0] * 50 + [1] * 50)
    aucs = subsample_aucs(labels.astype(float), labels, seeds=5)
    assert aucs.shape == (5,) and np.allclose(aucs, 1.0)

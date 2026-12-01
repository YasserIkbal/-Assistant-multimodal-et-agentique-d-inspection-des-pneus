from pneudoc.retrieval.retriever import allowed, detect_family
from tests.conftest import user


def test_family_detection():
    assert detect_family("pneu poids lourd") == "B"
    assert detect_family("pneu tourisme") == "A"


def test_access_filter_before_retrieval(rt):
    r = rt.retriever
    hits = r.search("procédure responsable flotte", user(rt, "guest").groups, k=10)
    for h in hits:
        assert allowed(h.element, ["public"])

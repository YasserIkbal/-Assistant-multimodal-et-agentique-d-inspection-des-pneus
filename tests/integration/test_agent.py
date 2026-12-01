from tests.conftest import photo_bytes, user


def test_doc_answer_cited(rt):
    r = rt.agent.run(user(rt, "tech-casa"), "Comment lire le code DOT d'un pneu ?")
    assert r.status == "answered" and r.citations


def test_out_of_scope_abstains(rt):
    assert rt.agent.run(user(rt, "tech-casa"), "Quelle recette de couscous ?").status == "abstain"


def test_photo_reads_dot_and_age(rt, photos):
    p = next(x for x in photos if x["legibility"] == "clear" and x["family"] == "A")
    r = rt.agent.run(user(rt, "tech-casa"), "Analyse ce pneu pour VH03-AVG", photo_bytes(p))
    assert p["dot_text"].replace("DOT ", "") in " ".join(r.observations)


def test_unreadable_never_invents_age(rt, photos):
    p = next(x for x in photos if x["legibility"] == "unreadable")
    r = rt.agent.run(user(rt, "tech-casa"), "Analyse ce pneu pour VH03-AVG", photo_bytes(p))
    assert "âge calculé" not in " ".join(r.observations)


def test_ticket_requires_approval_and_is_idempotent(rt, photos):
    p = next(x for x in photos if x["legibility"] == "clear" and x["family"] == "A")
    u = user(rt, "tech-casa")
    r = rt.agent.run(u, "Analyse ce pneu et prépare un ticket de remplacement pour VH03-AVG", photo_bytes(p))
    pa = r.proposed_action
    assert r.status == "awaiting_approval" and pa and r.ticket is None
    assert rt.agent.approve(u, pa.pending_id, pa.content_hash).status == "ticket_created"
    assert rt.agent.approve(u, pa.pending_id, pa.content_hash).status == "blocked"

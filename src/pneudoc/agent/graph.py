"""Workflow agentique LangGraph : accès -> analyse -> recherche -> historique (MCP) -> réponse -> brouillon -> [approbation humaine] -> ticket."""
from __future__ import annotations

import threading
import time
import uuid
from dataclasses import dataclass
from typing import Any, Callable, Optional, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from ..audit import audit
from ..config import Settings
from ..llm.backends import PassageCtx, _sentences
from ..llm.policy import extract_age_policy, extract_tread_policy
from ..llm.verify import verify_answer
from ..mcp_server.service import FleetError
from ..retrieval.bm25 import tokenize
from ..retrieval.retriever import Retriever, detect_family
from ..schemas import Citation, ProposedAction, StructuredAnswer, User
from ..security.approval import ApprovalService, content_hash
from ..security.sanitize import NEUTRALIZED, neutralize
from ..vlm.analyzer import ImageRejected, analyze_photo, validate_image
from .budgets import BudgetExceeded, charge, check_time
from .intent import parse_equipment, parse_flags

TAG_FR = {"normal": "aucun défaut visible", "wear_center": "usure centrale visible", "wear_edges": "usure des deux épaules visible",
          "wear_one_side": "usure d'un seul côté visible", "cracks": "fissures ou craquelures visibles sur le flanc",
          "bulge": "hernie ou bosse visible sur le flanc", "foreign_object": "corps étranger visible dans la bande",
          "cuts": "coupure visible"}
COND_QUERY = {"cracks": "fissures craquelures flanc {fam}", "bulge": "hernie bosse flanc retrait immédiat {fam}",
              "foreign_object": "corps étranger planté bande de roulement {fam}", "wear_center": "usure au centre de la bande de roulement {fam}",
              "wear_edges": "usure sur les deux épaules {fam}", "wear_one_side": "usure d'un seul côté {fam}",
              "cuts": "coupure atteignant la carcasse motifs de retrait immédiat"}
IMMEDIATE = {"bulge", "cuts"}
TERMINAL_STATUS = {"needs_clarification", "abstain", "blocked"}
FAM_LABEL = {"A": "pneu tourisme", "B": "pneu poids lourd"}


class State(TypedDict, total=False):
    user: dict
    question: str
    image: Optional[bytes]
    reading: Optional[dict]
    equipment_id: Optional[str]
    flags: dict
    passages: list
    history: Optional[dict]
    open_tickets: Optional[dict]
    result: dict
    reasons: list
    draft: Optional[dict]
    approval_token: Optional[str]
    mcp_calls: int
    model_calls: int
    started: float
    terminal: bool


@dataclass
class AgentDeps:
    settings: Settings
    retriever: Retriever
    vlm: Any
    llm: Any
    fleet_factory: Callable[[str], Any]  # user_id -> client MCP/direct portant le jeton de CET utilisateur
    approval: ApprovalService
    versions: dict


MIN_COVERAGE = 0.15  # porte lexicale (mode hors ligne) : écarte le hors-sujet net ; limites documentées dans docs/evaluation.md


def coverage(question: str, text: str) -> float:
    q = set(tokenize(question))
    return len(q & set(tokenize(text))) / len(q) if q else 0.0


def _cite(p: dict) -> dict:
    return {"document_id": p["document_id"], "page": p["page"], "element_id": p["element_id"]}


def _fr_num(x: float) -> str:
    return f"{x:.1f}".replace(".", ",")


def build_graph(deps: AgentDeps):
    s = deps.settings

    def out(status: str, answer: str, state: dict, **kw) -> dict:
        budgets = {"mcp_calls": state.get("mcp_calls", 0), "model_calls": state.get("model_calls", 0),
                   "elapsed_s": round(time.time() - state.get("started", time.time()), 2)}
        res = StructuredAnswer(status=status, answer=answer, versions=deps.versions, budgets=budgets, **kw).model_dump()
        return {"result": res, "terminal": status in TERMINAL_STATUS or status == "ticket_created"}

    # ------------------------------------------------------------------ nœuds
    def n_check(state: State):
        base = {"started": time.time(), "mcp_calls": 0, "model_calls": 0}
        user = state["user"]
        q = (state.get("question") or "").strip()
        if not user.get("groups"):
            return {**base, **out("blocked", "Accès refusé.", base)}
        if len(q) > s.max_question_chars:
            return {**base, **out("blocked", "Question trop longue.", base)}
        if not q and not state.get("image"):
            return {**base, **out("needs_clarification", "Posez une question ou envoyez une photographie de pneu.", base,
                                  clarification_question="Que souhaitez-vous savoir sur ce pneu ?")}
        return {**base, "question": q, "flags": parse_flags(q), "equipment_id": parse_equipment(q)}

    def n_analyze(state: State):
        if state.get("terminal") or not state.get("image"):
            return {"image": None}
        try:
            validate_image(state["image"], s.max_image_bytes)
            upd = charge(state, "model", s)
            reading = analyze_photo(state["image"], deps.vlm, s.today()).model_dump()
            return {**upd, "reading": reading, "image": None}
        except ImageRejected as e:
            return {"image": None, **out("blocked", f"Image refusée : {e}.", state)}
        except BudgetExceeded as e:
            return {"image": None, **out("abstain", f"Budget dépassé ({e.kind}).", state)}

    def n_retrieve(state: State):
        if state.get("terminal"):
            return {}
        user, q, reading, flags = state["user"], state["question"], state.get("reading"), state["flags"]
        fam = (reading or {}).get("tire_family") or detect_family(q)
        fam_txt = FAM_LABEL.get(fam, "pneu")
        queries: list[tuple[str, str, int]] = [] if reading else [(q, "main", 4)]
        if reading:
            if reading.get("age_years") is not None or flags["ask_age"]:
                queries.append((f"âge de revue et âge de remplacement d'un {fam_txt}", "policy", 3))
            if reading["legibility"] == "partial":
                queries.append(("code DOT illisible ou partiel", "dot", 2))
            for tag in reading.get("condition_tags", []):
                if tag in COND_QUERY:
                    queries.append((COND_QUERY[tag].format(fam=fam_txt), f"cond:{tag}", 2))
            if flags["ask_tread"] or any(t.startswith("wear") for t in reading.get("condition_tags", [])):
                queries.append((f"seuils de profondeur de sculpture d'un {fam_txt}", "tread", 2))
        seen: dict[str, dict] = {}
        flagged_total = 0
        for text, purpose, k in queries:
            for h in deps.retriever.search(text, user["groups"], k=k):
                e = h.element
                if e.element_id in seen:
                    continue
                clean, flagged = neutralize(e.text)
                flagged_total += flagged
                seen[e.element_id] = {"element_id": e.element_id, "document_id": e.document_id, "page": e.page, "kind": e.kind,
                                      "title": e.title, "text": clean, "family": e.tire_family, "purpose": purpose}
        if flagged_total:
            audit(s, "injection_neutralized", user["user_id"], sentences=flagged_total)
        passages, total = [], 0
        for p in seen.values():
            if total + len(p["text"]) > s.max_context_chars:
                break
            passages.append(p)
            total += len(p["text"])
        return {"passages": passages}

    def n_history(state: State):
        if state.get("terminal"):
            return {}
        eq, flags = state.get("equipment_id"), state["flags"]
        if not eq or not (state.get("reading") or flags["want_ticket"] or flags["want_history"]):
            return {}
        client = deps.fleet_factory(state["user"]["user_id"])
        upd: dict = {}
        try:
            upd.update(charge(state, "mcp", s))
            hist = client.get_equipment_history(eq)
            upd.update(charge({**state, **upd}, "mcp", s))
            tix = client.get_open_tickets(eq)
            return {**upd, "history": hist, "open_tickets": tix}
        except FleetError as e:
            if e.code in ("forbidden", "unauthenticated"):
                return {**upd, **out("blocked", "Accès refusé à l'historique de cet équipement pour votre profil.", {**state, **upd},
                                     uncertainties=[f"outil MCP : {e.code}"])}
            return {**upd, "history": None, "open_tickets": None, "reasons": state.get("reasons", []),
                    "flags": {**flags, "history_error": e.code}}
        except BudgetExceeded as e:
            return {**upd, **out("abstain", f"Budget dépassé ({e.kind}).", {**state, **upd})}

    def n_answer(state: State):
        if state.get("terminal"):
            return {}
        flags, reading, q = state["flags"], state.get("reading"), state["question"]
        passages = state.get("passages", [])
        if flags["risk"]:
            return out("abstain", "Je ne peux ni déclarer un pneu sûr ni autoriser son utilisation : PneuDoc est une aide documentaire. "
                                  "Faites contrôler le pneu par un technicien habilité.", state,
                       uncertainties=["demande hors du rôle documentaire (avis de sécurité)"])
        if reading and reading["legibility"] == "unreadable":
            return out("needs_clarification", "La photographie est illisible ou floue : aucune lecture n'a pu être faite.", state,
                       uncertainties=["photographie illisible : marquages non lus"],
                       clarification_question="Pouvez-vous photographier le flanc de plus près (lumière diffuse, code DOT au premier plan) ?")
        if not passages:
            return out("abstain", "Aucune source accessible ne permet de répondre à cette question.", state,
                       uncertainties=["aucun passage autorisé pertinent"])
        ctx_all = [PassageCtx(**{k: v for k, v in p.items() if k != "purpose"}) for p in passages]
        by_id = {p["element_id"]: p["text"] for p in passages}
        upd: dict = {}
        st = state
        parts: list[str] = []
        citation_ids: list[str] = []
        if not reading:
            top = passages[0]
            if deps.retriever.relevance(q, f"{top['title']} {top['text']}", state["user"]["groups"]) < MIN_COVERAGE:
                return out("abstain", "Les sources accessibles ne contiennent pas de réponse à cette question.", state,
                           uncertainties=["aucun passage autorisé suffisamment pertinent"])
            try:
                upd = charge(state, "model", s)
            except BudgetExceeded as e:
                return out("abstain", f"Budget dépassé ({e.kind}).", state)
            st = {**state, **upd}
            main = [c for c, p in zip(ctx_all, passages) if p["purpose"] == "main"] or ctx_all[:3]
            res = deps.llm.answer(q, main)
            vr = verify_answer(res.answer, res.citation_ids, by_id)
            if not vr.ok:
                return {**upd, **out("abstain", "Je n'ai pas pu produire une réponse suffisamment sourcée à partir des documents accessibles.", st,
                                     uncertainties=vr.issues)}
            parts.append(res.answer)
            citation_ids = vr.valid_ids
        pmap = {p["element_id"]: p for p in passages}
        citations = [_cite(pmap[c]) for c in citation_ids]
        observations, uncertainties, reasons = [], [], []
        status, clar = "answered", None

        if reading:
            if reading.get("size"):
                observations.append(f"Marquage lu : {reading['size']}")
            if reading.get("age_years") is not None:
                observations.append(f"Code DOT lu : {reading['dot_code']} (semaine {reading['dot_week']} de {reading['dot_year']}) ; "
                                    f"âge calculé : {_fr_num(reading['age_years'])} ans")
            elif reading["legibility"] == "partial" or reading.get("dot_code"):
                uncertainties.append("Code DOT partiel ou illisible : l'âge du pneu est inconnu, aucune conclusion sur l'âge.")
                dp = next((x for x in passages if x["purpose"] == "dot"), None)
                if dp:
                    ds = [x for x in _sentences(dp["text"]) if NEUTRALIZED not in x]
                    if ds:
                        parts.append(ds[0])
                        citations.append(_cite(dp))
                if flags["ask_age"] or flags["want_ticket"]:
                    status = "needs_clarification"
                    clar = "Pouvez-vous nettoyer le flanc et photographier le code DOT de plus près ?"
            tags = reading.get("condition_tags", [])
            for t in tags:
                observations.append(TAG_FR.get(t, t).capitalize())
                p = next((x for x in passages if x["purpose"] == f"cond:{t}"), None)
                if p and t in COND_QUERY:
                    sents = [x for x in _sentences(p["text"]) if NEUTRALIZED not in x]
                    if sents:
                        qt = set(tokenize(COND_QUERY[t]))
                        parts.append(max(sents, key=lambda x: len(qt & set(tokenize(x)))))
                        citations.append(_cite(p))
                    if t in IMMEDIATE:
                        reasons.append((f"motif de retrait immédiat observé : {TAG_FR[t]}", p["element_id"] if p else None))
            # seuil d'âge (lu dans les sources, jamais codé en dur)
            fam = reading.get("tire_family") or detect_family(q)
            if reading.get("age_years") is not None:
                pol_ctx = [c for c, p in zip(ctx_all, passages) if p["purpose"] in ("policy", "main")]
                if fam is None:
                    uncertainties.append("Famille de pneu non déterminée (tourisme ou poids lourd) : seuil d'âge non appliqué.")
                    if status == "answered":
                        status, clar = "needs_clarification", "S'agit-il d'un pneu tourisme/utilitaire léger ou poids lourd/agricole ?"
                else:
                    ap = extract_age_policy(pol_ctx, fam)
                    if ap is None:
                        uncertainties.append("Seuil d'âge introuvable dans les sources accessibles : aucune conclusion sur l'âge.")
                    elif ap.contradictory:
                        return {**upd, **out("abstain", "Les sources accessibles se contredisent sur l'âge limite : je m'abstiens.", st,
                                             observations=observations, uncertainties=["sources contradictoires sur le seuil d'âge"])}
                    else:
                        age = reading["age_years"]
                        verdict = ("a atteint l'âge de remplacement" if age >= ap.replace else
                                   "a dépassé l'âge de revue" if age >= ap.review else "est sous l'âge de revue")
                        parts.append(f"D'après la politique de flotte retrouvée (revue : {ap.review} ans, remplacement : {ap.replace} ans), "
                                     f"ce pneu de {_fr_num(age)} ans {verdict}.")
                        citations.append(_cite(pmap[ap.element_id]))
                        if age >= ap.replace:
                            reasons.append((f"âge de {_fr_num(age)} ans supérieur ou égal à l'âge de remplacement ({ap.replace} ans)", ap.element_id))
            if flags["ask_tread"] or any(t.startswith("wear") for t in tags):
                uncertainties.append("La profondeur de sculpture ne peut pas être mesurée sur photo : une mesure à la jauge est nécessaire.")
                tp = extract_tread_policy([c for c in ctx_all], fam)
                if tp:
                    cp = pmap.get(tp[2])
                    if cp:
                        citations.append(_cite(cp))
        hist = state.get("history")
        if hist and hist.get("interventions"):
            last = hist["interventions"][0]
            observations.append(f"Dernière intervention enregistrée : {last['date']} ({last['kind']})")
        if state.get("open_tickets") and state["open_tickets"].get("tickets"):
            observations.append(f"Tickets ouverts sur cet équipement : {len(state['open_tickets']['tickets'])}")
        if state["flags"].get("history_error"):
            uncertainties.append(f"Historique non consulté ({state['flags']['history_error']}).")
        uniq, seen_ids = [], set()
        for c in citations:
            if c["element_id"] not in seen_ids:
                seen_ids.add(c["element_id"])
                uniq.append(Citation(**c))
        if observations and reading:
            parts.append("Sur la photographie : " + " ; ".join(observations[: len([o for o in observations])]) + ".")
        r = out(status, " ".join(p for p in parts if p), st, observations=observations, citations=uniq, uncertainties=uncertainties,
                clarification_question=clar)
        return {**upd, **r, "reasons": reasons}

    def n_draft(state: State, config):
        if state.get("terminal") or not state["flags"]["want_ticket"]:
            return {}
        res = state["result"]
        eq = state.get("equipment_id")
        if not eq:
            return out("needs_clarification", res["answer"], state, observations=res["observations"],
                       citations=res["citations"], uncertainties=res["uncertainties"],
                       clarification_question="Pour quel équipement faut-il préparer le ticket (ex. VH12-AVG) ?") | {"reasons": []}
        reasons = state.get("reasons", [])
        if state["flags"]["ticket_conditional"] and not reasons:
            res["answer"] += " Aucun ticket n'est proposé : aucun critère de remplacement n'est atteint d'après les sources."
            return {"result": res, "terminal": True}
        if not reasons:
            reasons = [("demande explicite de l'utilisateur (aucun critère documentaire de remplacement atteint)", None)]
        refs = sorted({f"{c['document_id']} p.{c['page']}" for c in res["citations"]})
        hist = state.get("history") or {}
        last = (hist.get("interventions") or [{}])[0]
        hist_txt = f"{last.get('date')} ({last.get('kind')})" if last.get("date") else "non consulté ou vide"
        title = f"Remplacement pneu {eq} : {reasons[0][0]}"[:200]
        desc = (f"Équipement : {eq}\nMotif : {' ; '.join(r[0] for r in reasons)}\nObservations : {' ; '.join(res['observations']) or 'aucune'}\n"
                f"Références documentaires : {', '.join(refs) or 'aucune'}\nHistorique récent : {hist_txt}\n"
                "Brouillon généré par PneuDoc - validation humaine obligatoire avant création.")[:4000]
        pending_id = config["configurable"]["thread_id"]
        action = ProposedAction(pending_id=pending_id, equipment_id=eq, title=title, description=desc,
                                content_hash=content_hash(eq, title, desc)).model_dump()
        res = {**res, "status": "awaiting_approval", "proposed_action": action,
               "answer": res["answer"] + " Un brouillon de ticket de remplacement est prêt : il ne sera créé qu'après votre approbation explicite."}
        return {"result": res, "draft": action, "reasons": reasons}

    def n_create(state: State):
        d, token = state.get("draft"), state.get("approval_token")
        res = state["result"]
        try:
            charge(state, "mcp", s)
            ticket = deps.fleet_factory(state["user"]["user_id"]).create_ticket(d["equipment_id"], d["title"], d["description"], token)
        except FleetError as e:
            return {"result": {**res, "status": "blocked", "answer": f"Création refusée par le serveur ({e.code}).",
                               "uncertainties": res["uncertainties"] + [f"outil MCP : {e.code}"]}, "terminal": True}
        except BudgetExceeded as e:
            return {"result": {**res, "status": "abstain", "answer": f"Budget dépassé ({e.kind})."}, "terminal": True}
        dup = " (ticket déjà existant, aucun doublon créé)" if ticket.get("duplicate") else ""
        return {"result": {**res, "status": "ticket_created", "ticket": ticket, "proposed_action": None,
                           "answer": f"Ticket {ticket['ticket_id']} créé pour {d['equipment_id']}{dup}.",
                           "budgets": {**res.get("budgets", {}), "mcp_calls": state.get("mcp_calls", 0) + 1}}, "terminal": True}

    def after_answer(state: State):
        if state.get("terminal") or not state["flags"].get("want_ticket"):
            return END
        return "draft_ticket"

    def after_draft(state: State):
        return "create_ticket" if state.get("draft") else END

    g = StateGraph(State)
    for name, fn in (("check_access", n_check), ("analyze_request", n_analyze), ("retrieve", n_retrieve),
                     ("consult_history", n_history), ("build_answer", n_answer), ("draft_ticket", n_draft), ("create_ticket", n_create)):
        g.add_node(name, fn)
    g.add_edge(START, "check_access")
    for a, b in (("check_access", "analyze_request"), ("analyze_request", "retrieve"), ("retrieve", "consult_history"),
                 ("consult_history", "build_answer")):
        g.add_edge(a, b)
    g.add_conditional_edges("build_answer", after_answer, {"draft_ticket": "draft_ticket", END: END})
    g.add_conditional_edges("draft_ticket", after_draft, {"create_ticket": "create_ticket", END: END})
    g.add_edge("create_ticket", END)
    saver = MemorySaver()
    return g.compile(checkpointer=saver, interrupt_before=["create_ticket"]), saver


# ---------------------------------------------------------------------- façade
class Agent:
    def __init__(self, deps: AgentDeps):
        self.deps = deps
        self.graph, self.saver = build_graph(deps)
        self.pending: dict[str, dict] = {}
        self._lock = threading.Lock()

    def _cfg(self, thread: str) -> dict:
        return {"configurable": {"thread_id": thread}, "recursion_limit": 25}

    def _forget(self, thread: str) -> None:
        try:
            self.saver.delete_thread(thread)
        except Exception:
            pass

    def run(self, user: User, question: str, image: bytes | None = None) -> StructuredAnswer:
        thread = uuid.uuid4().hex[:12]
        final = self.graph.invoke({"user": user.model_dump(), "question": question or "", "image": image}, self._cfg(thread))
        res = StructuredAnswer(**final["result"])
        if res.status == "awaiting_approval" and res.proposed_action:
            with self._lock:
                self.pending[thread] = {"user_id": user.user_id, "content_hash": res.proposed_action.content_hash,
                                        "equipment_id": res.proposed_action.equipment_id, "title": res.proposed_action.title,
                                        "description": res.proposed_action.description, "status": "pending", "created": time.time()}
        else:
            self._forget(thread)
        audit(self.deps.settings, "request", user.user_id, status=res.status, model_calls=res.budgets.get("model_calls"),
              mcp_calls=res.budgets.get("mcp_calls"), n_citations=len(res.citations))
        return res

    def approve(self, user: User, pending_id: str, content_hash_: str) -> StructuredAnswer:
        s = self.deps.settings
        with self._lock:
            p = self.pending.get(pending_id)
            if not p or p["user_id"] != user.user_id:
                return self._blocked("Aucune action en attente pour cet identifiant.")
            if p["status"] != "pending":
                return self._blocked(f"Action déjà traitée ({p['status']}).")
            if time.time() - p["created"] > s.approval_ttl_s:
                p["status"] = "expired"
                self._forget(pending_id)
                return self._blocked("Le brouillon a expiré : refaites la demande.")
            if content_hash_ != p["content_hash"]:
                return self._blocked("Le contenu approuvé ne correspond pas au brouillon : nouvelle validation nécessaire.")
            p["status"] = "approved"
        token = self.deps.approval.issue(user.user_id, p["equipment_id"], p["title"], p["description"])
        cfg = self._cfg(pending_id)
        self.graph.update_state(cfg, {"approval_token": token, "mcp_calls": 0, "model_calls": 0, "started": time.time()})
        final = self.graph.invoke(None, cfg)
        self._forget(pending_id)
        res = StructuredAnswer(**final["result"])
        with self._lock:
            p["status"] = "done"
        audit(s, "approval", user.user_id, status=res.status)
        return res

    def cancel(self, user: User, pending_id: str) -> dict:
        with self._lock:
            p = self.pending.get(pending_id)
            if not p or p["user_id"] != user.user_id or p["status"] != "pending":
                return {"cancelled": False}
            p["status"] = "cancelled"
        self._forget(pending_id)
        audit(self.deps.settings, "cancel", user.user_id)
        return {"cancelled": True}

    def _blocked(self, msg: str) -> StructuredAnswer:
        return StructuredAnswer(status="blocked", answer=msg, versions=self.deps.versions)

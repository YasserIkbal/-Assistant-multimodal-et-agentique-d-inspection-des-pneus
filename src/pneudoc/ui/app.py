"""Interface Streamlit de démonstration. Lancement : streamlit run src/pneudoc/ui/app.py"""
from __future__ import annotations

import os

import httpx
import streamlit as st

API = os.getenv("PNEUDOC_API_URL", "http://localhost:8080")
DEMO_TOKENS = {"Technicien Casablanca": "demo-token-tech-casa", "Responsable flotte": "demo-token-resp-casa",
               "Technicien Rabat": "demo-token-tech-rabat", "Invité": "demo-token-guest"}

st.set_page_config(page_title="PneuDoc", page_icon="🛞", layout="wide")
st.title("PneuDoc - inspection documentaire des pneus")
st.caption("Aide documentaire : aucun avis de sécurité, aucune décision automatique. Données et utilisateurs fictifs.")

who = st.sidebar.selectbox("Utilisateur (démo)", list(DEMO_TOKENS))
headers = {"Authorization": f"Bearer {DEMO_TOKENS[who]}"}
if st.sidebar.button("Vérifier l'API"):
    try:
        st.sidebar.json(httpx.get(f"{API}/health", timeout=10).json())
    except Exception as exc:
        st.sidebar.error(f"API injoignable : {exc}")

question = st.text_area("Votre question", "Comment lire le code DOT d'un pneu ?", height=90)
photo = st.file_uploader("Photographie du pneu (optionnel)", type=["png", "jpg", "jpeg", "webp"])

if st.button("Envoyer", type="primary"):
    try:
        if photo is not None:
            r = httpx.post(f"{API}/analyze", headers=headers, data={"question": question},
                           files={"file": (photo.name, photo.getvalue(), photo.type)}, timeout=120)
        else:
            r = httpx.post(f"{API}/ask", headers=headers, json={"question": question}, timeout=120)
        r.raise_for_status()
        st.session_state["last"] = r.json()
    except httpx.HTTPStatusError as exc:
        st.error(f"Erreur {exc.response.status_code} : {exc.response.text}")
    except Exception as exc:
        st.error(f"Erreur : {exc}")

res = st.session_state.get("last")
if res:
    colors = {"answered": "green", "awaiting_approval": "orange", "ticket_created": "green", "needs_clarification": "orange",
              "abstain": "red", "blocked": "red"}
    st.markdown(f"**Statut :** :{colors.get(res['status'], 'gray')}[{res['status']}]")
    st.write(res["answer"])
    if res.get("clarification_question"):
        st.info(res["clarification_question"])
    if res.get("observations"):
        st.subheader("Observations")
        st.write("\n".join(f"- {o}" for o in res["observations"]))
    if res.get("uncertainties"):
        st.subheader("Incertitudes")
        st.write("\n".join(f"- {u}" for u in res["uncertainties"]))
    if res.get("citations"):
        st.subheader("Sources")
        for c in res["citations"]:
            st.write(f"- `{c['document_id']}` p. {c['page']} (`{c['element_id']}`)")
    pa = res.get("proposed_action")
    if pa:
        st.subheader("Brouillon de ticket (validation humaine requise)")
        st.code(f"{pa['title']}\n\n{pa['description']}")
        c1, c2 = st.columns(2)
        if c1.button("Approuver ce contenu exact"):
            r = httpx.post(f"{API}/tickets/approve", headers=headers,
                           json={"pending_id": pa["pending_id"], "content_hash": pa["content_hash"]}, timeout=60)
            st.session_state["last"] = r.json()
            st.rerun()
        if c2.button("Annuler"):
            httpx.post(f"{API}/tickets/cancel", headers=headers, json={"pending_id": pa["pending_id"]}, timeout=30)
            st.session_state.pop("last", None)
            st.rerun()
    with st.expander("Versions et budgets"):
        st.json({"versions": res.get("versions"), "budgets": res.get("budgets")})

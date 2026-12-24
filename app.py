"""Interface Streamlit pour le tableau de bord réglementaire."""
from __future__ import annotations

import csv
import html
import io
import os
from collections import Counter

import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000")
SUGGESTED_QUESTIONS = [
    "Quel est le délai de réponse à une demande d'accès à l'information ?",
    "Quelles règles protègent les données personnelles ?",
    "Quels textes concernent la cybersécurité ?",
]
DISPLAY_LABELS = {
    "acces_information": "Accès à l’information",
    "cybersecurite": "Cybersécurité",
    "confiance_numerique": "Confiance numérique",
    "decret": "Décret",
    "donnees_personnelles": "Données personnelles",
    "en vigueur": "En vigueur",
    "loi": "Loi",
    "marches_publics": "Marchés publics",
    "simplification_administrative": "Simplification administrative",
    "abrogé": "Abrogé",
}

st.set_page_config(
    page_title="NIZAM | Assistant réglementaire",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :root {
        --ink: #142a38;
        --muted: #647887;
        --teal: #087f75;
        --teal-dark: #075d57;
        --canvas: #f3f7f8;
        --line: #e2eaed;
    }
    [data-testid="stAppViewContainer"] { background: var(--canvas); }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stMainBlockContainer"] { max-width: 1440px; padding-top: 2rem; }
    [data-testid="stSidebar"] {
        background: linear-gradient(175deg, #102735 0%, #173c48 100%);
    }
    [data-testid="stSidebar"] * { color: #eef7f7; }
    [data-testid="stSidebar"] [data-testid="stRadio"] label {
        border-radius: 10px;
        padding: .35rem .5rem;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
        background: rgba(255,255,255,.09);
    }
    .brand-mark {
        display: flex; align-items: center; gap: .75rem; margin: .25rem 0 2rem;
    }
    .brand-icon {
        display: grid; place-items: center; width: 42px; height: 42px;
        border-radius: 13px; background: #d7f2eb; color: #075d57; font-size: 1.35rem;
    }
    .brand-title { color: #fff; font-size: 1.15rem; font-weight: 750; line-height: 1.1; }
    .brand-subtitle { color: #b7cbd0; font-size: .73rem; margin-top: .2rem; }
    .side-note {
        color: #c3d4d7; border-top: 1px solid rgba(255,255,255,.18);
        margin-top: 2rem; padding-top: 1rem; font-size: .78rem;
    }
    .page-kicker {
        color: var(--teal); font-size: .75rem; font-weight: 750;
        letter-spacing: .12em; text-transform: uppercase; margin-bottom: .35rem;
    }
    .page-title {
        color: var(--ink); font-size: clamp(1.8rem, 3vw, 2.45rem);
        font-weight: 760; letter-spacing: -.035em; margin: 0;
    }
    .page-subtitle { color: var(--muted); font-size: 1rem; margin: .45rem 0 1.5rem; }
    .hero-card {
        background: linear-gradient(115deg, #0d665e 0%, #11877b 54%, #39a899 100%);
        border-radius: 22px; color: white; padding: 1.8rem 2rem;
        box-shadow: 0 16px 38px rgba(18,103,95,.16); margin: .5rem 0 1.25rem;
    }
    .hero-card h2 { color: white; margin: .1rem 0 .45rem; font-size: 1.7rem; }
    .hero-card p { color: #e2f5f2; margin: 0; max-width: 720px; }
    .hero-eyebrow { color: #c2f0e8; font-size: .75rem; font-weight: 750; letter-spacing: .13em; }
    .metric-card {
        height: 100%; background: white; border: 1px solid var(--line); border-radius: 16px;
        padding: 1.05rem 1.15rem; box-shadow: 0 4px 16px rgba(24,49,60,.035);
    }
    .metric-top { display: flex; justify-content: space-between; align-items: center; }
    .metric-icon {
        display: grid; place-items: center; width: 38px; height: 38px;
        border-radius: 12px; background: #e7f5f2; font-size: 1.15rem;
    }
    .metric-label { color: var(--muted); font-size: .82rem; font-weight: 600; }
    .metric-value { color: var(--ink); font-size: 1.85rem; font-weight: 780; margin-top: .55rem; }
    .metric-caption { color: #84939c; font-size: .76rem; margin-top: .12rem; }
    .panel {
        background: white; border: 1px solid var(--line); border-radius: 16px;
        padding: 1.2rem 1.3rem; height: 100%; box-shadow: 0 4px 16px rgba(24,49,60,.035);
    }
    .panel-title { color: var(--ink); font-size: 1rem; font-weight: 740; margin: 0 0 .25rem; }
    .panel-help { color: var(--muted); font-size: .8rem; margin-bottom: 1rem; }
    .bar-row { display: grid; grid-template-columns: minmax(100px, 1fr) 2fr 32px; gap: .7rem; align-items: center; margin: .78rem 0; }
    .bar-name { color: #344b58; font-size: .79rem; overflow-wrap: anywhere; }
    .bar-track { height: 9px; border-radius: 20px; background: #edf2f3; overflow: hidden; }
    .bar-fill { height: 100%; background: linear-gradient(90deg, #0c8176, #54b9a5); border-radius: 20px; }
    .bar-count { color: var(--ink); font-size: .8rem; font-weight: 700; text-align: right; }
    .doc-card {
        background: white; border: 1px solid var(--line); border-radius: 15px;
        padding: 1rem; margin: .25rem 0 .65rem; min-height: 145px;
    }
    .doc-title { color: var(--ink); font-size: .94rem; font-weight: 720; line-height: 1.35; }
    .doc-id { color: #84939c; font-size: .73rem; margin-top: .3rem; }
    .doc-tags { display: flex; flex-wrap: wrap; gap: .35rem; margin-top: .8rem; }
    .doc-tag {
        display: inline-block; background: #edf6f5; color: #196b63;
        border-radius: 20px; padding: .24rem .55rem; font-size: .69rem; font-weight: 650;
    }
    .section-heading { color: var(--ink); font-size: 1.2rem; font-weight: 740; margin: 1.25rem 0 .75rem; }
    .soft-note {
        background: #edf6f5; border-left: 4px solid #148c7f; border-radius: 8px;
        padding: .85rem 1rem; color: #35545b; font-size: .85rem; margin: .8rem 0;
    }
    div[data-testid="stPopover"] {
        position: fixed !important; right: 1.5rem !important; bottom: 1.4rem !important;
        z-index: 9999 !important;
    }
    div[data-testid="stPopover"] button[data-testid="stPopoverButton"] {
        background: #087f75 !important; color: white !important; border: 0 !important;
        border-radius: 50% !important; width: 62px !important; height: 62px !important;
        min-width: 62px !important; min-height: 62px !important; padding: 0 !important;
        display: grid !important; place-items: center !important;
        box-shadow: 0 9px 24px rgba(8,78,73,.3) !important;
        font-size: 1.65rem !important; animation: robot-float 2.8s ease-in-out infinite;
        transition: transform .18s ease, box-shadow .18s ease;
    }
    div[data-testid="stPopover"] button[data-testid="stPopoverButton"] > div:last-child {
        display: none !important;
    }
    div[data-testid="stPopover"] button[data-testid="stPopoverButton"] [data-testid="stMarkdownContainer"] p {
        margin: 0; font-size: 1.65rem;
    }
    div[data-testid="stPopover"] button[data-testid="stPopoverButton"]:hover {
        transform: translateY(-3px) scale(1.04); box-shadow: 0 13px 28px rgba(8,78,73,.38) !important;
    }
    div[data-testid="stPopover"] [data-testid="stPopoverBody"] {
        width: min(390px, 92vw); max-height: 76vh; overflow-y: auto;
        border: 1px solid var(--line); border-radius: 18px; box-shadow: 0 16px 45px rgba(20,42,56,.2);
    }
    @keyframes robot-float { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-4px); } }
    @media (prefers-reduced-motion: reduce) {
        div[data-testid="stPopover"] button[data-testid="stPopoverButton"] { animation: none; }
    }
    @media (max-width: 700px) {
        [data-testid="stMainBlockContainer"] { padding: 1rem .8rem 5rem; }
        .hero-card { padding: 1.35rem; }
        .bar-row { grid-template-columns: minmax(78px, 1fr) 1.5fr 24px; gap: .45rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(ttl=45)
def get_documents() -> list[dict]:
    response = requests.get(f"{API_URL}/documents", timeout=10)
    response.raise_for_status()
    return response.json()


@st.cache_data(ttl=30)
def get_survey_summary() -> dict:
    response = requests.get(f"{API_URL}/survey/summary", timeout=10)
    response.raise_for_status()
    return response.json()


def labelize(value: str) -> str:
    if not value:
        return "Non renseigné"
    return DISPLAY_LABELS.get(value.casefold(), value.replace("_", " ").strip().title())


def render_page_header(kicker: str, title: str, subtitle: str) -> None:
    st.markdown(
        f'<div class="page-kicker">{html.escape(kicker)}</div>'
        f'<h1 class="page-title">{html.escape(title)}</h1>'
        f'<p class="page-subtitle">{html.escape(subtitle)}</p>',
        unsafe_allow_html=True,
    )


def render_metric(label: str, value: str | int, caption: str, icon: str) -> None:
    st.markdown(
        f'<div class="metric-card"><div class="metric-top">'
        f'<span class="metric-label">{html.escape(label)}</span>'
        f'<span class="metric-icon">{html.escape(icon)}</span></div>'
        f'<div class="metric-value">{html.escape(str(value))}</div>'
        f'<div class="metric-caption">{html.escape(caption)}</div></div>',
        unsafe_allow_html=True,
    )


def render_bars(title: str, items: dict[str, int], description: str) -> None:
    if not items:
        rows = '<div class="panel-help">Aucune donnée à afficher.</div>'
    else:
        maximum = max(items.values()) or 1
        rows = []
        for label, count in sorted(items.items(), key=lambda item: (-item[1], item[0])):
            width = max(4, round(count / maximum * 100))
            rows.append(
                f'<div class="bar-row"><span class="bar-name">{html.escape(labelize(label))}</span>'
                f'<div class="bar-track"><div class="bar-fill" style="width:{width}%"></div></div>'
                f'<span class="bar-count">{count}</span></div>'
            )
        rows = "".join(rows)
    st.markdown(
        f'<div class="panel"><div class="panel-title">{html.escape(title)}</div>'
        f'<div class="panel-help">{html.escape(description)}</div>{rows}</div>',
        unsafe_allow_html=True,
    )


def render_document_card(document: dict) -> None:
    tags = [
        labelize(document.get("type", "")),
        labelize(document.get("domaine", "")),
        labelize(document.get("statut", "")),
        f"{document.get('passages', 0)} passages",
    ]
    tags_markup = "".join(
        f'<span class="doc-tag">{html.escape(tag)}</span>' for tag in tags
    )
    st.markdown(
        f'<div class="doc-card"><div class="doc-title">{html.escape(document.get("titre") or document["doc_id"])}</div>'
        f'<div class="doc-id">{html.escape(document["doc_id"])}</div>'
        f'<div class="doc-tags">{tags_markup}</div></div>',
        unsafe_allow_html=True,
    )


def display_api_error(response: requests.Response) -> None:
    try:
        detail = response.json().get("detail", response.text)
    except ValueError:
        detail = response.text
    st.error(f"Erreur API {response.status_code} : {detail}")


try:
    documents = get_documents()
    api_error = ""
except requests.exceptions.RequestException as error:
    documents = []
    api_error = f"API indisponible : {error}"
try:
    survey_summary = get_survey_summary()
    survey_error = ""
except requests.exceptions.RequestException as error:
    survey_summary = {"responses": 0, "average_rating": None, "helpful_responses": 0, "topics": []}
    survey_error = f"Statistiques du sondage indisponibles : {error}"

with st.sidebar:
    st.markdown(
        '<div class="brand-mark"><div class="brand-icon">⚖</div><div>'
        '<div class="brand-title">NIZAM</div>'
        '<div class="brand-subtitle">Assistant réglementaire</div></div></div>',
        unsafe_allow_html=True,
    )
    page = st.radio(
        "ESPACE DE TRAVAIL",
        ["Vue d’ensemble", "Corpus & classification", "Analyse", "Sondage", "Conformité"],
        label_visibility="visible",
    )
    st.markdown(
        '<div class="side-note">Corpus réglementaire marocain<br>'
        'Réponses fondées sur les textes indexés<br><br>'
        'Aide à la décision · pas un avis juridique</div>',
        unsafe_allow_html=True,
    )

if api_error:
    st.warning(api_error)
if survey_error:
    st.info(survey_error)

domains = Counter(d.get("domaine", "") for d in documents if d.get("domaine"))
types = Counter(d.get("type", "") for d in documents if d.get("type"))
statuses = Counter(d.get("statut", "") for d in documents if d.get("statut"))
passage_count = sum(d.get("passages", 0) for d in documents)

if page == "Vue d’ensemble":
    st.markdown(
        '<div class="hero-card"><div class="hero-eyebrow">CENTRE DE PILOTAGE</div>'
        '<h2>La réglementation, plus lisible.</h2>'
        '<p>Explorez votre corpus, suivez sa couverture et interrogez les textes avec des réponses '
        'extraites et citées à la source.</p></div>',
        unsafe_allow_html=True,
    )
    metric_columns = st.columns(4)
    with metric_columns[0]:
        render_metric("Textes indexés", len(documents), "Lois et décrets disponibles", "📚")
    with metric_columns[1]:
        render_metric("Passages", passage_count, "Unités consultables dans le RAG", "🔎")
    with metric_columns[2]:
        render_metric("Domaines", len(domains), "Thématiques couvertes", "🗂️")
    with metric_columns[3]:
        average = survey_summary["average_rating"]
        render_metric(
            "Satisfaction",
            f"{average}/5" if average is not None else "—",
            f"{survey_summary['responses']} réponses au sondage",
            "✦",
        )

    st.markdown('<div class="section-heading">Vue du corpus</div>', unsafe_allow_html=True)
    chart_columns = st.columns([1.25, 1])
    with chart_columns[0]:
        render_bars("Répartition par domaine", dict(domains), "Nombre de textes par thème")
    with chart_columns[1]:
        render_bars("Nature des textes", dict(types), "Lois, décrets et autres catégories")

    st.markdown('<div class="section-heading">Textes disponibles</div>', unsafe_allow_html=True)
    if documents:
        columns = st.columns(3)
        for index, document in enumerate(documents[:6]):
            with columns[index % 3]:
                render_document_card(document)
        if len(documents) > 6:
            st.caption(f"+ {len(documents) - 6} autres textes dans la bibliothèque.")
    else:
        st.info("Le corpus n’est pas encore chargé. Vérifiez l’API et l’indexation.")

elif page == "Corpus & classification":
    render_page_header(
        "BIBLIOTHÈQUE",
        "Corpus & classification",
        "Filtrez les textes indexés par domaine, type juridique et statut.",
    )
    if not documents:
        st.info("Aucun document indexé n’est disponible.")
    else:
        filter_columns = st.columns([2, 1, 1, 1])
        search = filter_columns[0].text_input("Rechercher un texte", placeholder="Titre ou identifiant")
        selected_type = filter_columns[1].selectbox("Type", ["Tous"] + sorted(types))
        selected_domain = filter_columns[2].selectbox("Domaine", ["Tous"] + sorted(domains))
        selected_status = filter_columns[3].selectbox("Statut", ["Tous"] + sorted(statuses))
        filtered = [
            document
            for document in documents
            if search.casefold() in f"{document.get('titre', '')} {document['doc_id']}".casefold()
            and (selected_type == "Tous" or document.get("type") == selected_type)
            and (selected_domain == "Tous" or document.get("domaine") == selected_domain)
            and (selected_status == "Tous" or document.get("statut") == selected_status)
        ]
        st.caption(f"{len(filtered)} texte(s) correspondent aux filtres.")
        if filtered:
            rows = st.columns(2)
            for index, document in enumerate(filtered):
                with rows[index % 2]:
                    render_document_card(document)
            output = io.StringIO()
            writer = csv.DictWriter(
                output,
                fieldnames=["doc_id", "titre", "type", "domaine", "statut", "langue", "passages"],
            )
            writer.writeheader()
            writer.writerows(filtered)
            st.download_button(
                "Exporter cette classification (.csv)",
                output.getvalue(),
                file_name="classification_corpus.csv",
                mime="text/csv",
            )
        else:
            st.info("Aucun texte ne correspond à ces filtres.")

elif page == "Analyse":
    render_page_header(
        "ANALYSE",
        "Couverture réglementaire",
        "Indicateurs calculés à partir des métadonnées et passages effectivement indexés.",
    )
    active_count = statuses.get("en vigueur", 0)
    missing_metadata = sum(
        not document.get("domaine") or not document.get("type") or not document.get("statut")
        for document in documents
    )
    columns = st.columns(4)
    with columns[0]:
        render_metric("En vigueur", active_count, "Textes marqués actifs", "✅")
    with columns[1]:
        render_metric("Abrogés", statuses.get("abrogé", 0), "Exclus de la recherche par défaut", "📜")
    with columns[2]:
        average_passages = round(passage_count / len(documents), 1) if documents else 0
        render_metric("Passages / texte", average_passages, "Moyenne sur le corpus indexé", "🧩")
    with columns[3]:
        render_metric("Métadonnées à compléter", missing_metadata, "Type, domaine ou statut manquant", "⚠️")

    st.markdown('<div class="section-heading">Répartition détaillée</div>', unsafe_allow_html=True)
    columns = st.columns(3)
    with columns[0]:
        render_bars("Domaines", dict(domains), "Textes par thématique")
    with columns[1]:
        render_bars("Types juridiques", dict(types), "Classification par nature")
    with columns[2]:
        render_bars("Statuts", dict(statuses), "État déclaré dans l’inventaire")

    if survey_summary["topics"]:
        st.markdown('<div class="section-heading">Priorités exprimées dans le sondage</div>', unsafe_allow_html=True)
        render_bars(
            "Thèmes demandés",
            {item["topic"]: item["votes"] for item in survey_summary["topics"]},
            "Votes enregistrés localement, sans données personnelles",
        )
    st.markdown(
        '<div class="soft-note">Les indicateurs décrivent le corpus et ses métadonnées ; '
        'ils ne mesurent pas la validité juridique ni l’exhaustivité des textes.</div>',
        unsafe_allow_html=True,
    )

elif page == "Sondage":
    render_page_header(
        "VOTRE AVIS",
        "Aidez-nous à améliorer l’assistant",
        "Un mini-sondage anonyme pour prioriser les thèmes utiles et mesurer la qualité perçue.",
    )
    survey_confirmation = st.session_state.pop("survey_confirmation", None)
    if survey_confirmation:
        st.success(survey_confirmation)
    columns = st.columns(3)
    with columns[0]:
        render_metric("Participations", survey_summary["responses"], "Réponses enregistrées", "🗳️")
    with columns[1]:
        rating = survey_summary["average_rating"]
        render_metric("Note moyenne", f"{rating}/5" if rating is not None else "—", "Satisfaction déclarée", "⭐")
    with columns[2]:
        helpful = survey_summary["helpful_responses"]
        helpful_rate = round(helpful / survey_summary["responses"] * 100) if survey_summary["responses"] else 0
        render_metric("Réponses utiles (oui)", f"{helpful_rate}%", f"{helpful} avis positifs", "💡")

    st.markdown('<div class="section-heading">Votre participation</div>', unsafe_allow_html=True)
    topic_options = sorted(domains) or ["Autre"]
    with st.form("survey_form"):
        topic = st.selectbox(
            "Quel thème réglementaire souhaitez-vous voir mieux couvert ?",
            topic_options,
            format_func=labelize,
        )
        helpful_choice = st.radio(
            "Les réponses sourcées vous semblent-elles utiles ?",
            ["Oui", "Partiellement", "Pas encore"],
            horizontal=True,
        )
        rating_value = st.slider("Note globale", min_value=1, max_value=5, value=4)
        submitted = st.form_submit_button("Envoyer mon avis", type="primary")
    if submitted:
        try:
            response = requests.post(
                f"{API_URL}/survey",
                json={
                    "topic": topic,
                    "helpful": helpful_choice == "Oui",
                    "rating": rating_value,
                },
                timeout=15,
            )
            response.raise_for_status()
        except requests.exceptions.RequestException as error:
            st.error(f"Impossible d’enregistrer le sondage : {error}")
        else:
            get_survey_summary.clear()
            st.session_state["survey_confirmation"] = "Merci ! Votre réponse anonyme a été enregistrée."
            st.rerun()
    st.caption("Aucun nom, courriel ou commentaire libre n’est collecté. Les réponses sont stockées localement.")

elif page == "Conformité":
    render_page_header(
        "ANALYSE DOCUMENTAIRE",
        "Vérifier un document",
        "Comparez un PDF ou un fichier texte aux exigences explicites d’un texte de référence.",
    )
    if not documents:
        st.info("Ajoutez d’abord des textes au corpus et lancez l’indexation.")
    else:
        with st.form("compliance_form"):
            reference = st.selectbox(
                "Texte réglementaire de référence",
                [document["doc_id"] for document in documents],
                format_func=lambda doc_id: next(
                    document["titre"] or doc_id for document in documents if document["doc_id"] == doc_id
                ),
            )
            requirement_limit = st.slider("Nombre maximal d’exigences", 5, 30, 15)
            uploaded_file = st.file_uploader("Document à vérifier (PDF ou TXT)", type=["pdf", "txt"])
            submitted = st.form_submit_button("Lancer l’analyse", type="primary")
        if submitted:
            if uploaded_file is None:
                st.warning("Sélectionnez un document avant de lancer l’analyse.")
            else:
                try:
                    with st.spinner("Analyse déterministe en cours…"):
                        response = requests.post(
                            f"{API_URL}/compliance",
                            files={"file": (uploaded_file.name, uploaded_file.getvalue())},
                            data={"ref": reference, "max_requirements": requirement_limit},
                            timeout=600,
                        )
                        response.raise_for_status()
                except requests.exceptions.Timeout:
                    st.error("L’analyse dépasse le délai autorisé. Réessayez avec un document plus court.")
                except requests.exceptions.ConnectionError:
                    st.error("API inaccessible. Vérifiez que le serveur FastAPI est démarré.")
                except requests.exceptions.HTTPError:
                    display_api_error(response)
                except requests.exceptions.RequestException as error:
                    st.error(f"Erreur de communication avec l’API : {error}")
                else:
                    report = response.json()
                    st.markdown(report["markdown"])
                    st.download_button(
                        "Télécharger le rapport (.md)",
                        report["markdown"],
                        file_name="rapport_conformite.md",
                        mime="text/markdown",
                    )


def send_chat_message(question: str) -> None:
    history = st.session_state["chat_history"]
    history.append({"role": "user", "content": question})
    try:
        with st.spinner("Recherche dans le corpus…"):
            response = requests.post(
                f"{API_URL}/ask",
                json={"question": question, "top_k": 3},
                timeout=300,
            )
            response.raise_for_status()
    except requests.exceptions.Timeout:
        history.append({"role": "assistant", "content": "La recherche a dépassé le délai autorisé. Réessayez."})
    except requests.exceptions.ConnectionError:
        history.append({"role": "assistant", "content": "L’API est inaccessible pour le moment."})
    except requests.exceptions.HTTPError:
        history.append({"role": "assistant", "content": f"Erreur API : {response.text}"})
    except requests.exceptions.RequestException as error:
        history.append({"role": "assistant", "content": f"Erreur de communication : {error}"})
    else:
        answer = response.json()
        history.append(
            {
                "role": "assistant",
                "content": answer["answer"],
                "sources": answer["sources"],
                "refused": answer["refused"],
            }
        )


@st.fragment
def render_chatbot() -> None:
    st.session_state.setdefault("chat_history", [])
    with st.popover("🤖", help="Ouvrir l’assistant réglementaire"):
        st.markdown("### Assistant réglementaire")
        st.caption("Posez une question au corpus. Les réponses sont extraites et citées.")
        if not st.session_state["chat_history"]:
            st.markdown("**Pour commencer :**")
            for index, suggestion in enumerate(SUGGESTED_QUESTIONS):
                if st.button(suggestion, key=f"suggested_question_{index}", use_container_width=True):
                    send_chat_message(suggestion)
                    st.rerun(scope="fragment")
        for message in st.session_state["chat_history"]:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
                for source in message.get("sources", []):
                    with st.expander(f"[{source['ref']}] {source['label']}"):
                        st.write(source["text"])
        with st.form("chat_form", clear_on_submit=True):
            chat_question = st.text_input("Votre question", placeholder="Écrivez votre question…")
            chat_submitted = st.form_submit_button("Envoyer", type="primary", use_container_width=True)
        if chat_submitted:
            if chat_question.strip():
                send_chat_message(chat_question.strip())
                st.rerun(scope="fragment")
            else:
                st.warning("Saisissez une question avant d’envoyer.")
        if st.session_state["chat_history"] and st.button("Effacer la conversation", key="clear_chat"):
            st.session_state["chat_history"] = []
            st.rerun(scope="fragment")


render_chatbot()

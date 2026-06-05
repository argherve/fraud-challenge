"""
app.py — Interface Streamlit pour la Détection de Fraude Financière
LBS Hackathon IT 2026 — INTELO2026
"""

import io
import json
import os
import sys

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fraud_detection import detect_fraud, load_transactions

# ---------------------------------------------------------------------------
# Configuration de la page
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="FraudShield AI — Détection de Fraude",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# CSS personnalisé — design premium dark
# ---------------------------------------------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

/* Reset & base */
html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* Fond principal */
.stApp {
    background: linear-gradient(135deg, #0a0e1a 0%, #0f172a 40%, #0a0e1a 100%);
    color: #e2e8f0;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%);
    border-right: 1px solid rgba(99,102,241,0.2);
}

/* Header héro */
.hero-header {
    background: linear-gradient(135deg, #1e1b4b 0%, #312e81 50%, #1e1b4b 100%);
    border: 1px solid rgba(99,102,241,0.3);
    border-radius: 16px;
    padding: 2rem 2.5rem;
    margin-bottom: 2rem;
    box-shadow: 0 0 40px rgba(99,102,241,0.15), inset 0 1px 0 rgba(255,255,255,0.05);
    position: relative;
    overflow: hidden;
}
.hero-header::before {
    content: '';
    position: absolute;
    top: -50%;
    right: -10%;
    width: 300px;
    height: 300px;
    background: radial-gradient(circle, rgba(99,102,241,0.15) 0%, transparent 70%);
    pointer-events: none;
}
.hero-title {
    font-size: 2.4rem;
    font-weight: 800;
    background: linear-gradient(135deg, #a5b4fc, #818cf8, #6366f1);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin: 0 0 0.3rem 0;
    letter-spacing: -0.5px;
}
.hero-subtitle {
    font-size: 1rem;
    color: #94a3b8;
    margin: 0;
    font-weight: 400;
}

/* Cartes métriques */
.metric-card {
    background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
    border: 1px solid rgba(99,102,241,0.2);
    border-radius: 12px;
    padding: 1.2rem 1.5rem;
    text-align: center;
    box-shadow: 0 4px 20px rgba(0,0,0,0.3);
    transition: transform 0.2s, box-shadow 0.2s;
}
.metric-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 30px rgba(0,0,0,0.4);
}
.metric-value {
    font-size: 2.2rem;
    font-weight: 700;
    margin: 0.2rem 0;
    line-height: 1;
}
.metric-label {
    font-size: 0.8rem;
    color: #64748b;
    font-weight: 500;
    text-transform: uppercase;
    letter-spacing: 0.8px;
}
.metric-safe   { color: #10b981; }
.metric-warn   { color: #f59e0b; }
.metric-danger { color: #ef4444; }
.metric-info   { color: #6366f1; }

/* Badge de score */
.score-badge {
    display: inline-block;
    padding: 0.2rem 0.7rem;
    border-radius: 999px;
    font-size: 0.8rem;
    font-weight: 600;
    letter-spacing: 0.3px;
}
.score-safe   { background: rgba(16,185,129,0.15); color: #10b981; border: 1px solid rgba(16,185,129,0.3); }
.score-medium { background: rgba(245,158,11,0.15);  color: #f59e0b; border: 1px solid rgba(245,158,11,0.3); }
.score-high   { background: rgba(239,68,68,0.15);   color: #ef4444; border: 1px solid rgba(239,68,68,0.3); }

/* Section titre */
.section-title {
    font-size: 1.1rem;
    font-weight: 700;
    color: #a5b4fc;
    border-left: 3px solid #6366f1;
    padding-left: 0.8rem;
    margin: 1.5rem 0 1rem 0;
    letter-spacing: 0.2px;
}

/* Alerte fraude */
.fraud-alert {
    background: linear-gradient(135deg, rgba(239,68,68,0.1), rgba(239,68,68,0.05));
    border: 1px solid rgba(239,68,68,0.3);
    border-left: 4px solid #ef4444;
    border-radius: 8px;
    padding: 1rem 1.2rem;
    margin: 0.5rem 0;
}
.fraud-alert-title {
    color: #ef4444;
    font-weight: 700;
    font-size: 0.9rem;
}
.fraud-alert-reason {
    color: #cbd5e1;
    font-size: 0.85rem;
    margin-top: 0.3rem;
}

/* Transaction normale */
.normal-tx {
    background: rgba(16,185,129,0.05);
    border: 1px solid rgba(16,185,129,0.2);
    border-left: 4px solid #10b981;
    border-radius: 8px;
    padding: 0.8rem 1.2rem;
    margin: 0.3rem 0;
}

/* Bouton upload */
[data-testid="stFileUploader"] {
    background: rgba(99,102,241,0.05);
    border: 2px dashed rgba(99,102,241,0.3);
    border-radius: 12px;
    padding: 1rem;
}

/* Divider stylé */
.styled-hr {
    border: none;
    height: 1px;
    background: linear-gradient(90deg, transparent, rgba(99,102,241,0.3), transparent);
    margin: 1.5rem 0;
}

/* Pill raison */
.reason-pill {
    display: inline-block;
    background: rgba(99,102,241,0.12);
    border: 1px solid rgba(99,102,241,0.25);
    border-radius: 6px;
    padding: 0.15rem 0.5rem;
    font-size: 0.75rem;
    color: #a5b4fc;
    margin: 0.1rem 0.15rem;
}
.reason-pill-red {
    background: rgba(239,68,68,0.12);
    border-color: rgba(239,68,68,0.25);
    color: #fca5a5;
}
.reason-pill-orange {
    background: rgba(245,158,11,0.12);
    border-color: rgba(245,158,11,0.25);
    color: #fcd34d;
}

/* Scrollbar */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: #0f172a; }
::-webkit-scrollbar-thumb { background: #334155; border-radius: 3px; }

/* Tabs */
[data-baseweb="tab"] {
    color: #64748b !important;
    font-weight: 500;
}
[aria-selected="true"] {
    color: #818cf8 !important;
    border-bottom-color: #818cf8 !important;
}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Utilitaires de rendu
# ---------------------------------------------------------------------------

def score_color(score: float) -> str:
    if score < 0.35:
        return "#10b981"
    elif score < 0.65:
        return "#f59e0b"
    else:
        return "#ef4444"


def score_class(score: float) -> str:
    if score < 0.35:
        return "score-safe"
    elif score < 0.65:
        return "score-medium"
    else:
        return "score-high"


def score_label(score: float) -> str:
    if score < 0.35:
        return "✅ Sûre"
    elif score < 0.65:
        return "⚠️ Modérée"
    else:
        return "🚨 Suspecte"


def _result_for(results: list[dict], tid: str) -> dict | None:
    """Retourne le résultat correspondant à un transaction_id donné."""
    for r in results:
        if r.get("transaction_id") == tid:
            return r
    return None


def risk_emoji(score: float) -> str:
    if score < 0.35:
        return "🟢"
    elif score < 0.65:
        return "🟡"
    else:
        return "🔴"


def format_reasons(reason: str) -> str:
    """Formate les raisons comme pills HTML."""
    if reason == "aucune anomalie détectée":
        return '<span class="reason-pill">✅ Aucune anomalie</span>'
    pills = []
    for r in reason.split(";"):
        r = r.strip()
        if not r:
            continue
        # Choisir couleur selon criticité
        if any(w in r.lower() for w in ["impossible", "dupliqué", "négatif", "nul", "manquant"]):
            pills.append(f'<span class="reason-pill reason-pill-red">🔴 {r}</span>')
        elif any(w in r.lower() for w in ["rapide", "risque", "élevé", "fréquence", "fois"]):
            pills.append(f'<span class="reason-pill reason-pill-orange">🟡 {r}</span>')
        else:
            pills.append(f'<span class="reason-pill">🔵 {r}</span>')
    return " ".join(pills)


def build_gauge(score: float) -> go.Figure:
    """Crée une jauge Plotly pour un score de fraude."""
    color = score_color(score)
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score * 100,
        number={"suffix": "%", "font": {"size": 28, "color": color, "family": "Inter"}},
        gauge={
            "axis": {"range": [0, 100], "tickfont": {"color": "#64748b", "size": 11}},
            "bar": {"color": color, "thickness": 0.7},
            "bgcolor": "#1e293b",
            "borderwidth": 0,
            "steps": [
                {"range": [0, 35],  "color": "rgba(16,185,129,0.1)"},
                {"range": [35, 65], "color": "rgba(245,158,11,0.1)"},
                {"range": [65, 100],"color": "rgba(239,68,68,0.1)"},
            ],
            "threshold": {
                "line": {"color": "#6366f1", "width": 2},
                "thickness": 0.8,
                "value": 50,
            },
        },
    ))
    fig.update_layout(
        height=200,
        margin=dict(l=20, r=20, t=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        font={"family": "Inter", "color": "#e2e8f0"},
    )
    return fig


# ---------------------------------------------------------------------------
# Chargement des données
# ---------------------------------------------------------------------------

def load_data_from_upload(uploaded_file) -> list[dict]:
    """Charge et normalise un CSV uploadé."""
    import csv
    content = uploaded_file.read().decode("utf-8")
    reader = csv.DictReader(io.StringIO(content))
    transactions = []
    for row in reader:
        for k, v in row.items():
            if isinstance(v, str):
                row[k] = v.strip()
        cp = row.get("card_present", "").lower()
        if cp in ("true", "1", "yes", "oui"):
            row["card_present"] = True
        elif cp in ("false", "0", "no", "non"):
            row["card_present"] = False
        else:
            row["card_present"] = None
        transactions.append(row)
    return transactions


def get_demo_transactions() -> list[dict]:
    """Retourne les transactions de démonstration."""
    demo_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "data", "sample_transactions.csv")
    txs = load_transactions(demo_path)
    if txs:
        return txs
    # Fallback si le CSV n'existe pas
    return [
        {"transaction_id": "T001", "timestamp": "2026-06-05T10:00:00+00:00",
         "user_id": "U1", "amount": "150.00", "currency": "EUR",
         "merchant": "Carrefour", "country": "FR", "card_present": True},
        {"transaction_id": "T002", "timestamp": "2026-06-05T10:01:00+00:00",
         "user_id": "U1", "amount": "-50.00", "currency": "EUR",
         "merchant": "SomeMerchant", "country": "FR", "card_present": False},
        {"transaction_id": "T003", "timestamp": "2026-06-05T10:30:00+00:00",
         "user_id": "U1", "amount": "15000.00", "currency": "USD",
         "merchant": "LuxuryStore", "country": "US", "card_present": False},
        {"transaction_id": "T004", "timestamp": "", "user_id": "",
         "amount": "", "currency": "XOF", "merchant": "", "country": "TG",
         "card_present": None},
        {"transaction_id": "T005", "timestamp": "2026-06-05T09:00:00+00:00",
         "user_id": "U2", "amount": "200.00", "currency": "EUR",
         "merchant": "Amazon", "country": "DE", "card_present": True},
        {"transaction_id": "T005", "timestamp": "2026-06-05T09:05:00+00:00",
         "user_id": "U2", "amount": "999.00", "currency": "EUR",
         "merchant": "DarkShop", "country": "RU", "card_present": False},
    ]


# ---------------------------------------------------------------------------
# Interface principale
# ---------------------------------------------------------------------------

def render_interface():
    """Point d'entrée principal de l'interface."""

    # ── Header héro ──────────────────────────────────────────────────────────
    st.markdown("""
    <div class="hero-header">
        <div class="hero-title">🛡️ FraudShield AI</div>
        <div class="hero-subtitle">
            Détection de fraude financière par Intelligence Artificielle · LBS Hackathon IT 2026
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Sidebar ───────────────────────────────────────────────────────────────
    with st.sidebar:
        st.markdown("### ⚙️ Source de données")
        data_source = st.radio(
            "Choisir la source :",
            ["📂 Données de démonstration", "📤 Importer un CSV"],
            label_visibility="collapsed",
        )

        transactions = []

        if data_source == "📤 Importer un CSV":
            uploaded = st.file_uploader(
                "Glissez votre fichier CSV ici",
                type=["csv"],
                help="Format attendu : transaction_id, timestamp, user_id, amount, currency, merchant, country, card_present",
            )
            if uploaded:
                try:
                    transactions = load_data_from_upload(uploaded)
                    st.success(f"✅ {len(transactions)} transactions chargées")
                except Exception as e:
                    st.error(f"❌ Erreur de lecture : {e}")
        else:
            transactions = get_demo_transactions()
            st.info(f"📊 {len(transactions)} transactions de démo chargées")

        st.markdown("---")
        st.markdown("### 🎚️ Filtres")

        threshold = st.slider(
            "Seuil de suspicion",
            min_value=0.0, max_value=1.0, value=0.5, step=0.05,
            help="Au-dessus de ce seuil, une transaction est marquée 'suspecte'",
        )

        show_only_suspicious = st.checkbox("Afficher uniquement les suspectes", value=False)

        st.markdown("---")
        st.markdown("""
        <div style="font-size:0.75rem; color:#475569; line-height:1.6;">
            <strong style="color:#6366f1;">🔴 Score ≥ 0.65</strong> — Très suspect<br>
            <strong style="color:#f59e0b;">🟡 0.35 ≤ score < 0.65</strong> — Modéré<br>
            <strong style="color:#10b981;">🟢 Score < 0.35</strong> — Normal<br><br>
            <strong style="color:#94a3b8;">Seuil de décision :</strong> 0.50 (configurable)
        </div>
        """, unsafe_allow_html=True)

    # ── Analyse ───────────────────────────────────────────────────────────────
    if not transactions:
        st.markdown("""
        <div style="text-align:center; padding:4rem; color:#475569;">
            <div style="font-size:4rem;">📂</div>
            <div style="font-size:1.2rem; margin-top:1rem;">Importez un fichier CSV ou utilisez les données de démo</div>
        </div>
        """, unsafe_allow_html=True)
        return

    # Lancer la détection
    with st.spinner("🔍 Analyse des transactions en cours..."):
        try:
            results = detect_fraud(transactions)
        except Exception as e:
            st.error(f"❌ Erreur lors de la détection : {e}")
            return

    # Appliquer le seuil personnalisé
    for r in results:
        r["is_suspicious"] = r["fraud_score"] >= threshold

    # Construire le DataFrame
    df_results = pd.DataFrame(results)
    df_tx = pd.DataFrame(transactions)

    # Fusionner
    if "transaction_id" in df_tx.columns:
        df = pd.merge(df_tx, df_results, on="transaction_id", how="left")
    else:
        df = pd.concat([df_tx, df_results], axis=1)

    # Colonnes numériques
    if "amount" in df.columns:
        df["amount_num"] = pd.to_numeric(df["amount"], errors="coerce")

    # Statistiques
    total = len(results)
    n_suspicious = sum(1 for r in results if r["is_suspicious"])
    n_safe = total - n_suspicious
    avg_score = sum(r["fraud_score"] for r in results) / total if total else 0
    max_score = max((r["fraud_score"] for r in results), default=0)

    # ── KPI Métriques ─────────────────────────────────────────────────────────
    st.markdown('<div class="section-title">📊 Vue d\'ensemble</div>', unsafe_allow_html=True)

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Total transactions</div>
            <div class="metric-value metric-info">{total}</div>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        pct = round(n_suspicious / total * 100, 1) if total else 0
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">🚨 Suspectes</div>
            <div class="metric-value metric-danger">{n_suspicious}</div>
            <div style="color:#64748b;font-size:0.8rem;">{pct}% du total</div>
        </div>
        """, unsafe_allow_html=True)

    with c3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">✅ Normales</div>
            <div class="metric-value metric-safe">{n_safe}</div>
        </div>
        """, unsafe_allow_html=True)

    with c4:
        color = score_color(avg_score)
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Score moyen</div>
            <div class="metric-value" style="color:{color};">{avg_score:.2f}</div>
            <div style="color:#64748b;font-size:0.8rem;">Max : {max_score:.2f}</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown('<div class="styled-hr"></div>', unsafe_allow_html=True)

    # ── Onglets ───────────────────────────────────────────────────────────────
    tab1, tab2, tab3, tab4 = st.tabs([
        "📋 Transactions", "📈 Graphiques", "🗺️ Géographie", "🔍 Détail"
    ])

    # ── TAB 1 : Tableau ───────────────────────────────────────────────────────
    with tab1:
        st.markdown('<div class="section-title">📋 Résultats de l\'analyse</div>',
                    unsafe_allow_html=True)

        # Filtres actifs
        display_df = df_results.copy()
        if show_only_suspicious:
            display_df = display_df[display_df["is_suspicious"]]

        if display_df.empty:
            st.info("Aucune transaction suspecte avec les filtres actuels.")
        else:
            # Enrichir avec le merchant et amount si disponibles
            if "merchant" in df.columns:
                display_df = display_df.merge(
                    df[["transaction_id", "amount", "merchant", "country", "user_id"]].drop_duplicates("transaction_id"),
                    on="transaction_id", how="left"
                )

            # Affichage par lignes HTML
            for _, row in display_df.iterrows():
                score = row.get("fraud_score", 0)
                tid = row.get("transaction_id", "—")
                is_susp = row.get("is_suspicious", False)
                reason = row.get("reason", "")
                merchant = row.get("merchant", "—")
                amount = row.get("amount", "—")
                country = row.get("country", "—")
                uid = row.get("user_id", "—")

                if is_susp:
                    css_class = "fraud-alert"
                    title_style = "fraud-alert-title"
                else:
                    css_class = "normal-tx"
                    title_style = "fraud-alert-title"
                    if not is_susp:
                        title_style = ""

                score_bar = f"""
                <div style="background:#1e293b;border-radius:4px;height:6px;margin:0.4rem 0;overflow:hidden;">
                    <div style="background:{score_color(score)};height:100%;width:{score*100:.0f}%;
                                border-radius:4px;transition:width 0.5s;"></div>
                </div>
                """

                reasons_html = format_reasons(reason)

                st.markdown(f"""
                <div class="{css_class}">
                    <div style="display:flex;justify-content:space-between;align-items:flex-start;">
                        <div>
                            <span style="font-weight:700;font-size:0.95rem;color:{'#ef4444' if is_susp else '#10b981'};">
                                {risk_emoji(score)} {tid}
                            </span>
                            <span style="color:#64748b;font-size:0.8rem;margin-left:0.8rem;">
                                👤 {uid} · 🏪 {merchant} · 🌍 {country} · 💰 {amount}
                            </span>
                        </div>
                        <div>
                            <span class="score-badge {score_class(score)}">{score:.2%} — {score_label(score)}</span>
                        </div>
                    </div>
                    {score_bar}
                    <div style="margin-top:0.3rem;">{reasons_html}</div>
                </div>
                """, unsafe_allow_html=True)

        # Export CSV
        st.markdown('<div class="styled-hr"></div>', unsafe_allow_html=True)
        csv_export = df_results.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="⬇️ Télécharger les résultats (CSV)",
            data=csv_export,
            file_name="fraud_results.csv",
            mime="text/csv",
        )

        # Export JSON
        json_export = json.dumps(results, ensure_ascii=False, indent=2).encode("utf-8")
        st.download_button(
            label="⬇️ Télécharger les résultats (JSON)",
            data=json_export,
            file_name="fraud_results.json",
            mime="application/json",
        )

    # ── TAB 2 : Graphiques ────────────────────────────────────────────────────
    with tab2:
        col_a, col_b = st.columns(2)

        with col_a:
            st.markdown('<div class="section-title">Distribution des scores</div>',
                        unsafe_allow_html=True)
            scores = [r["fraud_score"] for r in results]
            fig_hist = go.Figure()
            fig_hist.add_trace(go.Histogram(
                x=scores,
                nbinsx=20,
                marker=dict(
                    color=[score_color(s) for s in sorted(scores)],
                    line=dict(color="rgba(0,0,0,0.3)", width=0.5),
                ),
                opacity=0.85,
            ))
            fig_hist.add_vline(
                x=threshold, line_dash="dash",
                line_color="#6366f1", line_width=2,
                annotation_text=f"Seuil ({threshold:.0%})",
                annotation_font_color="#818cf8",
            )
            fig_hist.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(15,23,42,0.6)",
                font=dict(family="Inter", color="#94a3b8"),
                xaxis=dict(title="Score de fraude", gridcolor="rgba(255,255,255,0.05)"),
                yaxis=dict(title="Nombre", gridcolor="rgba(255,255,255,0.05)"),
                showlegend=False,
                height=300,
                margin=dict(l=10, r=10, t=10, b=10),
            )
            st.plotly_chart(fig_hist, use_container_width=True)

        with col_b:
            st.markdown('<div class="section-title">Répartition par niveau de risque</div>',
                        unsafe_allow_html=True)
            risk_levels = {
                "🟢 Normal (< 35%)": sum(1 for s in scores if s < 0.35),
                "🟡 Modéré (35–65%)": sum(1 for s in scores if 0.35 <= s < 0.65),
                "🔴 Suspect (≥ 65%)": sum(1 for s in scores if s >= 0.65),
            }
            fig_pie = go.Figure(go.Pie(
                labels=list(risk_levels.keys()),
                values=list(risk_levels.values()),
                hole=0.55,
                marker=dict(colors=["#10b981", "#f59e0b", "#ef4444"],
                            line=dict(color="#0f172a", width=2)),
                textfont=dict(family="Inter", size=12),
            ))
            fig_pie.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Inter", color="#94a3b8"),
                showlegend=True,
                legend=dict(font=dict(color="#94a3b8")),
                height=300,
                margin=dict(l=10, r=10, t=10, b=10),
                annotations=[dict(
                    text=f"<b>{total}</b><br>total",
                    x=0.5, y=0.5, font_size=14,
                    font_color="#a5b4fc", showarrow=False
                )],
            )
            st.plotly_chart(fig_pie, use_container_width=True)

        # Scatter montant vs score
        if "amount_num" in df.columns:
            st.markdown('<div class="section-title">Montant vs Score de fraude</div>',
                        unsafe_allow_html=True)
            scatter_df = df.dropna(subset=["amount_num", "fraud_score"])
            if not scatter_df.empty:
                scatter_df["Risque"] = scatter_df["fraud_score"].apply(score_label)
                scatter_df["color"] = scatter_df["fraud_score"].apply(score_color)
                merchant_col = "merchant" if "merchant" in scatter_df.columns else None
                hover_data = ["transaction_id", "user_id"]
                if merchant_col:
                    hover_data.append(merchant_col)

                fig_scatter = px.scatter(
                    scatter_df,
                    x="amount_num",
                    y="fraud_score",
                    color="Risque",
                    color_discrete_map={
                        "✅ Sûre": "#10b981",
                        "⚠️ Modérée": "#f59e0b",
                        "🚨 Suspecte": "#ef4444",
                    },
                    hover_data=hover_data,
                    labels={"amount_num": "Montant", "fraud_score": "Score de fraude"},
                    size_max=12,
                )
                fig_scatter.add_hline(
                    y=threshold, line_dash="dash",
                    line_color="#6366f1", line_width=1.5,
                )
                fig_scatter.update_traces(marker=dict(size=9, opacity=0.8))
                fig_scatter.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(15,23,42,0.6)",
                    font=dict(family="Inter", color="#94a3b8"),
                    xaxis=dict(gridcolor="rgba(255,255,255,0.05)"),
                    yaxis=dict(gridcolor="rgba(255,255,255,0.05)", range=[0, 1]),
                    height=320,
                    margin=dict(l=10, r=10, t=10, b=10),
                    legend=dict(font=dict(color="#94a3b8")),
                )
                st.plotly_chart(fig_scatter, use_container_width=True)

        # Top raisons
        st.markdown('<div class="section-title">Top raisons de suspicion</div>',
                    unsafe_allow_html=True)
        from collections import Counter
        reason_counter: Counter = Counter()
        for r in results:
            if r.get("reason") and r["reason"] != "aucune anomalie détectée":
                for part in r["reason"].split(";"):
                    part = part.strip()
                    # Généraliser les raisons
                    if "montant" in part.lower() and ("×" in part or "supérieur" in part):
                        reason_counter["Montant anormal vs historique"] += 1
                    elif "impossible" in part.lower():
                        reason_counter["Déplacement géographique impossible"] += 1
                    elif "rapide" in part.lower():
                        reason_counter["Déplacement géographique rapide"] += 1
                    elif "dupliqué" in part.lower():
                        reason_counter["Transaction dupliquée"] += 1
                    elif "négatif" in part.lower() or "nul" in part.lower():
                        reason_counter["Montant invalide (négatif/nul)"] += 1
                    elif "manquant" in part.lower() and "montant" in part.lower():
                        reason_counter["Montant manquant"] += 1
                    elif "fréquence" in part.lower() or "transactions en" in part.lower():
                        reason_counter["Fréquence suspecte"] += 1
                    elif "risque élevé" in part.lower():
                        reason_counter["Pays à risque élevé"] += 1
                    elif "sans carte" in part.lower():
                        reason_counter["Carte absente + montant élevé"] += 1
                    elif "utilisateur manquant" in part.lower():
                        reason_counter["Utilisateur manquant"] += 1
                    elif "horodatage" in part.lower():
                        reason_counter["Horodatage manquant"] += 1
                    else:
                        short = part[:50] + ("…" if len(part) > 50 else "")
                        reason_counter[short] += 1

        if reason_counter:
            top_reasons = reason_counter.most_common(10)
            r_labels = [x[0] for x in top_reasons][::-1]
            r_values = [x[1] for x in top_reasons][::-1]

            fig_bar = go.Figure(go.Bar(
                x=r_values,
                y=r_labels,
                orientation="h",
                marker=dict(
                    color=r_values,
                    colorscale=[[0, "#6366f1"], [0.5, "#f59e0b"], [1, "#ef4444"]],
                    line=dict(color="rgba(0,0,0,0.2)", width=0.5),
                ),
                text=r_values,
                textposition="outside",
                textfont=dict(color="#94a3b8"),
            ))
            fig_bar.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(15,23,42,0.6)",
                font=dict(family="Inter", color="#94a3b8"),
                xaxis=dict(title="Occurrences", gridcolor="rgba(255,255,255,0.05)"),
                yaxis=dict(gridcolor="rgba(255,255,255,0.05)"),
                height=max(250, len(r_labels) * 36),
                margin=dict(l=10, r=40, t=10, b=10),
            )
            st.plotly_chart(fig_bar, use_container_width=True)

    # ── TAB 3 : Géographie ────────────────────────────────────────────────────
    with tab3:
        st.markdown('<div class="section-title">🗺️ Répartition géographique des transactions</div>',
                    unsafe_allow_html=True)

        if "country" in df.columns:
            geo_df = df.copy()
            geo_df["fraud_score"] = pd.to_numeric(geo_df["fraud_score"], errors="coerce")
            geo_df["country"] = geo_df["country"].astype(str).str.upper()

            # Agrégat par pays
            geo_agg = geo_df.groupby("country").agg(
                n_transactions=("transaction_id", "count"),
                avg_score=("fraud_score", "mean"),
                n_suspicious=("is_suspicious", "sum"),
            ).reset_index()
            geo_agg["avg_score"] = geo_agg["avg_score"].fillna(0)

            col_map1, col_map2 = st.columns(2)

            with col_map1:
                st.markdown("**Volume de transactions par pays**")
                fig_map1 = px.choropleth(
                    geo_agg,
                    locations="country",
                    locationmode="ISO-3166-1-alpha-2" if False else "ISO-3166-1-alpha-2",
                    color="n_transactions",
                    color_continuous_scale=["#1e293b", "#6366f1", "#a5b4fc"],
                    hover_data={"n_transactions": True, "avg_score": ":.2f"},
                    labels={"n_transactions": "Transactions", "avg_score": "Score moyen"},
                )
                fig_map1.update_geos(
                    showcoastlines=True, coastlinecolor="rgba(255,255,255,0.1)",
                    showland=True, landcolor="#1e293b",
                    showocean=True, oceancolor="#0a0e1a",
                    showframe=False,
                    bgcolor="rgba(0,0,0,0)",
                )
                fig_map1.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    geo_bgcolor="rgba(0,0,0,0)",
                    font=dict(family="Inter", color="#94a3b8"),
                    coloraxis_colorbar=dict(
                        tickfont=dict(color="#94a3b8"),
                        title=dict(font=dict(color="#94a3b8")),
                    ),
                    height=320,
                    margin=dict(l=0, r=0, t=0, b=0),
                )
                st.plotly_chart(fig_map1, use_container_width=True)

            with col_map2:
                st.markdown("**Score de fraude moyen par pays**")
                fig_map2 = px.choropleth(
                    geo_agg,
                    locations="country",
                    color="avg_score",
                    color_continuous_scale=["#10b981", "#f59e0b", "#ef4444"],
                    range_color=[0, 1],
                    hover_data={"avg_score": ":.2f", "n_suspicious": True},
                    labels={"avg_score": "Score moyen", "n_suspicious": "Suspectes"},
                )
                fig_map2.update_geos(
                    showcoastlines=True, coastlinecolor="rgba(255,255,255,0.1)",
                    showland=True, landcolor="#1e293b",
                    showocean=True, oceancolor="#0a0e1a",
                    showframe=False,
                    bgcolor="rgba(0,0,0,0)",
                )
                fig_map2.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    geo_bgcolor="rgba(0,0,0,0)",
                    font=dict(family="Inter", color="#94a3b8"),
                    coloraxis_colorbar=dict(
                        tickfont=dict(color="#94a3b8"),
                        title=dict(font=dict(color="#94a3b8")),
                    ),
                    height=320,
                    margin=dict(l=0, r=0, t=0, b=0),
                )
                st.plotly_chart(fig_map2, use_container_width=True)

            # Tableau par pays
            st.markdown('<div class="section-title">Détail par pays</div>',
                        unsafe_allow_html=True)
            geo_agg_display = geo_agg.sort_values("avg_score", ascending=False).copy()
            geo_agg_display["Risque"] = geo_agg_display["avg_score"].apply(score_label)
            geo_agg_display.columns = ["Pays", "Transactions", "Score moyen", "Suspectes", "Risque"]
            geo_agg_display["Score moyen"] = geo_agg_display["Score moyen"].round(3)
            st.dataframe(
                geo_agg_display,
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("Pas de colonne 'country' dans les données.")

    # ── TAB 4 : Détail ────────────────────────────────────────────────────────
    with tab4:
        st.markdown('<div class="section-title">🔍 Analyser une transaction spécifique</div>',
                    unsafe_allow_html=True)

        # Sélecteur de transaction
        tx_ids = [r["transaction_id"] for r in results if r["transaction_id"]]
        if not tx_ids:
            st.info("Aucune transaction avec identifiant.")
        else:
            selected_id = st.selectbox(
                "Choisir une transaction :",
                options=tx_ids,
                format_func=lambda x: f"{risk_emoji(_result_for(results, x)['fraud_score'] if _result_for(results, x) else 0)}  {x}",
            )

            # Trouver le résultat et les données sources
            sel_result = _result_for(results, selected_id)
            sel_tx_rows = df[df["transaction_id"] == selected_id]
            sel_tx = sel_tx_rows.iloc[0].to_dict() if not sel_tx_rows.empty else {}

            if sel_result:
                score = sel_result["fraud_score"]
                is_susp = sel_result["is_suspicious"]
                reason = sel_result["reason"]

                col_gauge, col_info = st.columns([1, 2])

                with col_gauge:
                    st.plotly_chart(build_gauge(score), use_container_width=True)
                    color = score_color(score)
                    st.markdown(f"""
                    <div style="text-align:center;">
                        <div style="font-size:1.4rem;font-weight:700;color:{color};">
                            {score_label(score)}
                        </div>
                        <div style="color:#64748b;font-size:0.85rem;margin-top:0.3rem;">
                            Score de fraude : <strong style="color:{color};">{score:.2%}</strong>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                with col_info:
                    st.markdown("**📋 Données de la transaction**")
                    fields = [
                        ("🆔 Transaction ID", sel_tx.get("transaction_id", "—")),
                        ("👤 Utilisateur", sel_tx.get("user_id", "—")),
                        ("💰 Montant", f"{sel_tx.get('amount', '—')} {sel_tx.get('currency', '')}"),
                        ("🏪 Commerçant", sel_tx.get("merchant", "—")),
                        ("🌍 Pays", sel_tx.get("country", "—")),
                        ("🕐 Horodatage", sel_tx.get("timestamp", "—")),
                        ("💳 Carte présente", str(sel_tx.get("card_present", "—"))),
                    ]
                    for label, value in fields:
                        st.markdown(f"""
                        <div style="display:flex;justify-content:space-between;
                                    padding:0.4rem 0;border-bottom:1px solid rgba(255,255,255,0.05);">
                            <span style="color:#64748b;font-size:0.85rem;">{label}</span>
                            <span style="color:#e2e8f0;font-size:0.85rem;font-weight:500;">{value}</span>
                        </div>
                        """, unsafe_allow_html=True)

                # Explication des raisons
                st.markdown('<div class="styled-hr"></div>', unsafe_allow_html=True)
                st.markdown("**🧠 Analyse détaillée**")

                if reason == "aucune anomalie détectée":
                    st.markdown("""
                    <div class="normal-tx">
                        ✅ <strong>Aucune anomalie détectée.</strong>
                        Cette transaction présente toutes les caractéristiques d'une transaction légitime.
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.markdown(f"""
                    <div class="fraud-alert">
                        <div class="fraud-alert-title">🚨 Signaux de fraude détectés</div>
                        <div class="fraud-alert-reason" style="margin-top:0.5rem;">
                    """, unsafe_allow_html=True)

                    for i, part in enumerate(reason.split(";")):
                        part = part.strip()
                        if not part:
                            continue
                        # Explication humaine
                        human_explanation = {
                            "montant négatif": "Un montant négatif est physiquement impossible pour un paiement. Il indique probablement une fraude ou une erreur de saisie.",
                            "montant nul": "Un montant de zéro ne correspond à aucune transaction réelle.",
                            "montant manquant": "Le montant est absent, ce qui rend la transaction irrecevable.",
                            "dupliqué": "Cet identifiant de transaction a déjà été vu. Les doublons indiquent souvent une tentative de rejeu de transaction.",
                            "impossible": "La distance entre les deux pays et le temps écoulé rendent ce déplacement physiquement impossible (vitesse supérieure à un avion).",
                            "très rapide": "Le déplacement entre ces deux pays en si peu de temps est très suspect.",
                            "risque élevé": "Ce pays est classé à risque élevé selon les réglementations anti-blanchiment et les sanctions internationales.",
                            "sans carte": "Une transaction à distance sans carte physique est plus vulnérable à la fraude.",
                            "fréquence": "Un grand nombre de transactions sur une courte période peut indiquer une utilisation frauduleuse d'une carte volée.",
                            "supérieur à la moyenne": "Ce montant est bien au-dessus des habitudes de ce client, ce qui est anormal.",
                        }.get(next((k for k in ["montant négatif", "montant nul", "montant manquant",
                                                 "dupliqué", "impossible", "très rapide", "risque élevé",
                                                 "sans carte", "fréquence", "supérieur à la moyenne"]
                                    if k in part.lower()), ""), "")

                        st.markdown(f"""
                        <div style="margin:0.4rem 0; padding:0.5rem 0.8rem;
                                    background:rgba(239,68,68,0.08);border-radius:6px;
                                    border-left:3px solid #ef4444;">
                            <div style="font-weight:600;color:#fca5a5;font-size:0.9rem;">
                                {i+1}. {part}
                            </div>
                            {f'<div style="color:#94a3b8;font-size:0.8rem;margin-top:0.2rem;">💡 {human_explanation}</div>' if human_explanation else ''}
                        </div>
                        """, unsafe_allow_html=True)

                    st.markdown("</div></div>", unsafe_allow_html=True)

                # Historique utilisateur
                uid = sel_tx.get("user_id", "")
                if uid:
                    st.markdown('<div class="styled-hr"></div>', unsafe_allow_html=True)
                    st.markdown(f"**📊 Historique de l'utilisateur `{uid}`**")
                    user_df = df[df["user_id"] == uid].copy()
                    if "amount_num" in user_df.columns and len(user_df) > 1:
                        user_df_sorted = user_df.sort_values("timestamp") if "timestamp" in user_df else user_df
                        fig_hist_user = go.Figure()
                        colors_u = [score_color(s) for s in user_df_sorted["fraud_score"]]
                        fig_hist_user.add_trace(go.Bar(
                            x=user_df_sorted["transaction_id"].astype(str),
                            y=user_df_sorted["amount_num"],
                            marker=dict(color=colors_u, opacity=0.8),
                            text=[f"{s:.0%}" for s in user_df_sorted["fraud_score"]],
                            textposition="outside",
                        ))
                        fig_hist_user.update_layout(
                            paper_bgcolor="rgba(0,0,0,0)",
                            plot_bgcolor="rgba(15,23,42,0.6)",
                            font=dict(family="Inter", color="#94a3b8"),
                            xaxis=dict(title="Transaction", gridcolor="rgba(255,255,255,0.05)"),
                            yaxis=dict(title="Montant", gridcolor="rgba(255,255,255,0.05)"),
                            height=220,
                            margin=dict(l=10, r=10, t=10, b=10),
                            showlegend=False,
                        )
                        st.plotly_chart(fig_hist_user, use_container_width=True)
                    elif len(user_df) == 1:
                        st.info("Aucun historique précédent pour cet utilisateur.")


# ---------------------------------------------------------------------------
# Point d'entrée
# ---------------------------------------------------------------------------

render_interface()

"""
app.py — GLOBAL FRAUD TRACK SYS · Dashboard 3D
LBS Hackathon IT 2026 — INTELO2026
"""

import io
import json
import math
import os
import sys
import time
from datetime import datetime, timezone

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fraud_detection import COUNTRY_COORDS, detect_fraud, load_transactions

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="GLOBAL FRAUD TRACK SYS",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded",
)

CYAN = "#00e5ff"
CYAN_DIM = "#4dd0e1"
BLUE = "#1a8cff"
AMBER = "#ffb020"
RED = "#ff3355"
BG = "#060d18"
GLOBE_R = 1.0

# ---------------------------------------------------------------------------
# CSS — Global Command Center (référence HUD cyan)
# ---------------------------------------------------------------------------
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@400;600;700;900&family=Share+Tech+Mono&display=swap');

html, body, [class*="css"] {{ font-family: 'Share Tech Mono', monospace; }}

.stApp {{
    background:
        radial-gradient(ellipse at 50% 20%, rgba(0,229,255,0.07) 0%, transparent 50%),
        radial-gradient(ellipse at 10% 80%, rgba(26,140,255,0.05) 0%, transparent 40%),
        linear-gradient(180deg, #030810 0%, {BG} 50%, #040c16 100%);
    color: #a8d8ea;
}}

[data-testid="stSidebar"] {{
    background: linear-gradient(180deg, #040c18 0%, #071525 100%);
    border-right: 1px solid rgba(0,229,255,0.2);
}}

/* Top command bar */
.cmd-bar {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: linear-gradient(90deg, rgba(0,229,255,0.06), rgba(26,140,255,0.04), rgba(0,229,255,0.06));
    border: 1px solid rgba(0,229,255,0.25);
    border-radius: 2px;
    padding: 0.7rem 1.2rem;
    margin-bottom: 0.8rem;
    box-shadow: 0 0 30px rgba(0,229,255,0.06), inset 0 0 40px rgba(0,229,255,0.02);
}}
.cmd-title {{
    font-family: 'Orbitron', sans-serif;
    font-size: 1.35rem;
    font-weight: 900;
    letter-spacing: 4px;
    color: {CYAN};
    text-shadow: 0 0 15px rgba(0,229,255,0.5);
}}
.cmd-status {{
    font-size: 0.65rem;
    letter-spacing: 2px;
    color: rgba(0,229,255,0.5);
    display: flex;
    gap: 1.2rem;
    align-items: center;
}}
.status-pill {{
    padding: 0.2rem 0.6rem;
    border: 1px solid rgba(0,229,255,0.3);
    border-radius: 2px;
    color: {CYAN};
    background: rgba(0,229,255,0.05);
}}
.status-pill.active {{
    border-color: {CYAN};
    box-shadow: 0 0 10px rgba(0,229,255,0.3);
    animation: pulse 2s infinite;
}}
@keyframes pulse {{
    0%, 100% {{ opacity: 1; }}
    50% {{ opacity: 0.6; }}
}}
.clock-row {{
    font-size: 0.62rem;
    color: rgba(77,208,225,0.6);
    letter-spacing: 1px;
}}

/* HUD panels */
.hud {{
    background: rgba(4,14,28,0.9);
    border: 1px solid rgba(0,229,255,0.18);
    border-radius: 2px;
    padding: 0.8rem 1rem;
    margin-bottom: 0.6rem;
    position: relative;
}}
.hud::after {{
    content: '';
    position: absolute;
    top: 0; right: 0;
    width: 20px; height: 20px;
    border-top: 1px solid rgba(0,229,255,0.4);
    border-right: 1px solid rgba(0,229,255,0.4);
}}
.hud-lbl {{
    font-family: 'Orbitron', sans-serif;
    font-size: 0.58rem;
    letter-spacing: 2px;
    color: rgba(0,229,255,0.55);
    text-transform: uppercase;
    margin-bottom: 0.25rem;
}}
.hud-val {{
    font-family: 'Orbitron', sans-serif;
    font-size: 1.6rem;
    font-weight: 700;
}}
.v-safe {{ color: {CYAN_DIM}; text-shadow: 0 0 10px rgba(77,208,225,0.4); }}
.v-warn {{ color: {AMBER}; text-shadow: 0 0 10px rgba(255,176,32,0.4); }}
.v-danger {{ color: {RED}; text-shadow: 0 0 10px rgba(255,51,85,0.4); }}
.v-info {{ color: {CYAN}; text-shadow: 0 0 10px rgba(0,229,255,0.4); }}

.sec-title {{
    font-family: 'Orbitron', sans-serif;
    font-size: 0.62rem;
    letter-spacing: 3px;
    color: {CYAN};
    border-bottom: 1px solid rgba(0,229,255,0.2);
    padding-bottom: 0.35rem;
    margin: 0.8rem 0 0.6rem;
    text-transform: uppercase;
}}

/* Console */
.console {{
    background: #030a12;
    border: 1px solid rgba(0,229,255,0.12);
    padding: 0.8rem;
    font-size: 0.72rem;
    line-height: 1.65;
    max-height: 260px;
    overflow-y: auto;
}}
.c-ok {{ color: {CYAN_DIM}; }}
.c-warn {{ color: {AMBER}; }}
.c-alert {{ color: {RED}; }}
.c-dim {{ color: rgba(0,229,255,0.3); }}

/* Transaction row */
.tx-row {{
    background: rgba(4,20,40,0.6);
    border: 1px solid rgba(0,229,255,0.1);
    border-left: 2px solid var(--c);
    padding: 0.55rem 0.75rem;
    margin: 0.3rem 0;
    font-size: 0.7rem;
}}
.tx-row.live {{
    border-color: rgba(0,229,255,0.5);
    box-shadow: 0 0 20px rgba(0,229,255,0.12);
    background: rgba(0,40,60,0.4);
}}

/* Mini radar */
.mini-radar {{
    width: 70px; height: 70px;
    border-radius: 50%;
    border: 1px solid rgba(0,229,255,0.35);
    background:
        radial-gradient(circle, transparent 35%, rgba(0,229,255,0.04) 36%, transparent 37%),
        radial-gradient(circle, transparent 65%, rgba(0,229,255,0.06) 66%, transparent 67%),
        #030a12;
    position: relative;
    margin: auto;
}}
.mini-sweep {{
    position: absolute;
    top: 50%; left: 50%;
    width: 50%; height: 1px;
    background: linear-gradient(90deg, {CYAN}, transparent);
    transform-origin: left center;
    animation: spin 2.5s linear infinite;
}}
@keyframes spin {{ to {{ transform: rotate(360deg); }} }}

.stButton > button {{
    font-family: 'Orbitron', sans-serif !important;
    letter-spacing: 2px;
    background: rgba(0,229,255,0.08) !important;
    border: 1px solid rgba(0,229,255,0.4) !important;
    color: {CYAN} !important;
    border-radius: 2px !important;
}}
.stButton > button:hover {{
    box-shadow: 0 0 15px rgba(0,229,255,0.25) !important;
}}

.globe-hint {{
    text-align: center;
    font-size: 0.62rem;
    color: rgba(0,229,255,0.4);
    letter-spacing: 2px;
    margin-top: -0.5rem;
    margin-bottom: 0.5rem;
}}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Utilitaires couleur / score
# ---------------------------------------------------------------------------

def score_color(score: float) -> str:
    if score < 0.35:
        return CYAN_DIM
    if score < 0.65:
        return AMBER
    return RED


def score_label(score: float) -> str:
    if score < 0.35:
        return "CLEAR"
    if score < 0.65:
        return "CAUTION"
    return "THREAT"


def hud_class(score: float) -> str:
    if score < 0.35:
        return "v-safe"
    if score < 0.65:
        return "v-warn"
    return "v-danger"


def hex_to_rgba(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"


def country_xyz(country: str | None, lift: float = 0.0) -> tuple[float, float, float]:
    """Convertit un code pays en coordonnées 3D sur la sphère."""
    code = (country or "FR").upper().strip()
    lat, lon = COUNTRY_COORDS.get(code, (46.0, 2.0))
    return lat_lon_to_xyz(lat, lon, GLOBE_R + lift)


def lat_lon_to_xyz(lat: float, lon: float, radius: float = GLOBE_R) -> tuple[float, float, float]:
    lat_r, lon_r = math.radians(lat), math.radians(lon)
    x = radius * math.cos(lat_r) * math.cos(lon_r)
    y = radius * math.cos(lat_r) * math.sin(lon_r)
    z = radius * math.sin(lat_r)
    return x, y, z


def _parse_amount(raw) -> float:
    try:
        return max(float(raw), 0.0)
    except (TypeError, ValueError):
        return 0.0


# ---------------------------------------------------------------------------
# Globe 3D
# ---------------------------------------------------------------------------

def _globe_surface() -> go.Surface:
    """Sphère terrestre semi-transparente."""
    n_lat, n_lon = 36, 72
    lats = [-90 + (180 * i / (n_lat - 1)) for i in range(n_lat)]
    lons = [-180 + (360 * j / (n_lon - 1)) for j in range(n_lon)]
    x, y, z = [], [], []
    for lat in lats:
        row_x, row_y, row_z = [], [], []
        for lon in lons:
            px, py, pz = lat_lon_to_xyz(lat, lon, GLOBE_R * 0.998)
            row_x.append(px)
            row_y.append(py)
            row_z.append(pz)
        x.append(row_x)
        y.append(row_y)
        z.append(row_z)
    return go.Surface(
        x=x, y=y, z=z,
        colorscale=[[0, "rgba(4,20,45,0.85)"], [1, "rgba(8,40,80,0.75)"]],
        showscale=False,
        opacity=0.82,
        hoverinfo="skip",
        lighting=dict(ambient=0.6, diffuse=0.5, specular=0.3, roughness=0.8),
    )


def _globe_grid_lines() -> list[go.Scatter3d]:
    traces = []
    grid_color = "rgba(0,229,255,0.12)"
    for lat in range(-60, 61, 30):
        lons = [i * 360 / 72 - 180 for i in range(73)]
        pts = [lat_lon_to_xyz(lat, lon, GLOBE_R * 1.002) for lon in lons]
        traces.append(go.Scatter3d(
            x=[p[0] for p in pts], y=[p[1] for p in pts], z=[p[2] for p in pts],
            mode="lines", line=dict(color=grid_color, width=1),
            hoverinfo="skip", showlegend=False,
        ))
    for lon in range(-180, 181, 30):
        lats = [i * 180 / 36 - 90 for i in range(37)]
        pts = [lat_lon_to_xyz(lat, lon, GLOBE_R * 1.002) for lat in lats]
        traces.append(go.Scatter3d(
            x=[p[0] for p in pts], y=[p[1] for p in pts], z=[p[2] for p in pts],
            mode="lines", line=dict(color=grid_color, width=1),
            hoverinfo="skip", showlegend=False,
        ))
    return traces


def _globe_atmosphere() -> go.Surface:
    n = 24
    lats = [-90 + (180 * i / (n - 1)) for i in range(n)]
    lons = [-180 + (360 * j / (n - 1)) for j in range(n)]
    x, y, z = [], [], []
    for lat in lats:
        row_x, row_y, row_z = [], [], []
        for lon in lons:
            px, py, pz = lat_lon_to_xyz(lat, lon, GLOBE_R * 1.06)
            row_x.append(px)
            row_y.append(py)
            row_z.append(pz)
        x.append(row_x)
        y.append(row_y)
        z.append(row_z)
    return go.Surface(
        x=x, y=y, z=z,
        colorscale=[[0, "rgba(0,229,255,0)"], [1, "rgba(0,229,255,0.06)"]],
        showscale=False,
        opacity=0.25,
        hoverinfo="skip",
    )


def _arc_on_sphere(
    lat1: float, lon1: float,
    lat2: float, lon2: float,
    n_pts: int = 24,
    lift: float = 0.04,
) -> tuple[list, list, list]:
    """Arc géodésique entre deux points (style connexions HUD)."""
    xs, ys, zs = [], [], []
    for t in range(n_pts + 1):
        frac = t / n_pts
        lat = lat1 + (lat2 - lat1) * frac
        lon = lon1 + (lon2 - lon1) * frac
        arc_lift = lift * math.sin(math.pi * frac)
        px, py, pz = lat_lon_to_xyz(lat, lon, GLOBE_R + arc_lift)
        xs.append(px)
        ys.append(py)
        zs.append(pz)
    return xs, ys, zs


def _add_marker_trace(
    fig: go.Figure,
    xs: list, ys: list, zs: list,
    colors: list, sizes: list,
    texts: list,
    symbol: str = "circle",
):
    """Ajoute un trace Scatter3d (opacity via rgba, pas de liste opacity)."""
    if not xs:
        return
    fig.add_trace(go.Scatter3d(
        x=xs, y=ys, z=zs,
        mode="markers",
        marker=dict(
            size=sizes,
            color=colors,
            symbol=symbol,
            line=dict(width=1, color="rgba(255,255,255,0.4)"),
        ),
        text=texts,
        hovertemplate="%{text}<extra></extra>",
        showlegend=False,
    ))


def build_globe_3d(
    transactions: list[dict],
    results: list[dict],
    *,
    highlight_idx: int | None = None,
    scanned_upto: int | None = None,
) -> go.Figure:
    """Globe 3D rotatable avec transactions positionnées par pays."""
    fig = go.Figure()
    fig.add_trace(_globe_surface())
    for grid in _globe_grid_lines():
        fig.add_trace(grid)
    fig.add_trace(_globe_atmosphere())

    # Arcs entre transactions du même utilisateur
    user_indices: dict[str, list[int]] = {}
    for i, tx in enumerate(transactions):
        uid = tx.get("user_id") or ""
        if uid:
            user_indices.setdefault(uid, []).append(i)

    for uid, indices in user_indices.items():
        if len(indices) < 2:
            continue
        for j in range(len(indices) - 1):
            i1, i2 = indices[j], indices[j + 1]
            c1 = (transactions[i1].get("country") or "FR").upper()
            c2 = (transactions[i2].get("country") or "FR").upper()
            lat1, lon1 = COUNTRY_COORDS.get(c1, (46.0, 2.0))
            lat2, lon2 = COUNTRY_COORDS.get(c2, (46.0, 2.0))
            ax, ay, az = _arc_on_sphere(lat1, lon1, lat2, lon2)
            score_max = max(results[i1]["fraud_score"], results[i2]["fraud_score"])
            arc_color = hex_to_rgba(score_color(score_max), 0.45)
            fig.add_trace(go.Scatter3d(
                x=ax, y=ay, z=az,
                mode="lines",
                line=dict(color=arc_color, width=2),
                hoverinfo="skip",
                showlegend=False,
            ))

    # Markers groupés par état (fix opacity Plotly)
    groups: dict[str, dict] = {
        "dim": {"xs": [], "ys": [], "zs": [], "colors": [], "sizes": [], "texts": []},
        "normal": {"xs": [], "ys": [], "zs": [], "colors": [], "sizes": [], "texts": []},
        "scanned": {"xs": [], "ys": [], "zs": [], "colors": [], "sizes": [], "texts": []},
        "highlight": {"xs": [], "ys": [], "zs": [], "colors": [], "sizes": [], "texts": []},
    }

    for i, (tx, res) in enumerate(zip(transactions, results)):
        score = res.get("fraud_score", 0)
        lift = 0.03 + score * 0.12 + min(_parse_amount(tx.get("amount")) / 50000, 0.08)
        x, y, z = country_xyz(tx.get("country"), lift)
        color = score_color(score)
        text = (
            f"<b>{tx.get('transaction_id', '?')}</b><br>"
            f"Score: {score:.0%} · {score_label(score)}<br>"
            f"🌍 {tx.get('country', '—')} · 💰 {tx.get('amount', '—')} {tx.get('currency', '')}<br>"
            f"👤 {tx.get('user_id', '—')} · 🏪 {tx.get('merchant', '—')}<br>"
            f"{res.get('reason', '')[:90]}"
        )

        if highlight_idx is not None and i == highlight_idx:
            key = "highlight"
            size, alpha = 14, 1.0
        elif scanned_upto is not None and i > scanned_upto:
            key = "dim"
            size, alpha = 3, 0.15
        elif scanned_upto is not None:
            key = "scanned"
            size = 9 if res.get("is_suspicious") else 6
            alpha = 0.95
        else:
            key = "normal"
            size = 10 if res.get("is_suspicious") else 6
            alpha = 0.9

        g = groups[key]
        g["xs"].append(x)
        g["ys"].append(y)
        g["zs"].append(z)
        g["colors"].append(hex_to_rgba(color, alpha))
        g["sizes"].append(size)
        g["texts"].append(text)

    for key, g in groups.items():
        sym = "diamond" if key == "highlight" else "circle"
        _add_marker_trace(fig, g["xs"], g["ys"], g["zs"], g["colors"], g["sizes"], g["texts"], sym)

    if highlight_idx is not None:
        tx = transactions[highlight_idx]
        res = results[highlight_idx]
        score = res.get("fraud_score", 0)
        lift = 0.03 + score * 0.12
        hx, hy, hz = country_xyz(tx.get("country"), lift)
        fig.add_trace(go.Scatter3d(
            x=[0, hx], y=[0, hy], z=[0, hz],
            mode="lines",
            line=dict(color="rgba(0,229,255,0.5)", width=2, dash="dot"),
            hoverinfo="skip",
            showlegend=False,
        ))

    fig.update_layout(
        scene=dict(
            xaxis=dict(visible=False, range=[-1.5, 1.5]),
            yaxis=dict(visible=False, range=[-1.5, 1.5]),
            zaxis=dict(visible=False, range=[-1.5, 1.5]),
            bgcolor="rgba(3,10,18,0)",
            aspectmode="data",
            camera=dict(eye=dict(x=1.8, y=1.8, z=0.9)),
            dragmode="orbit",
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=0, r=0, t=0, b=0),
        height=580,
        font=dict(family="Share Tech Mono", color=CYAN),
        uirevision="globe",
    )
    return fig


# ---------------------------------------------------------------------------
# Rendu HTML
# ---------------------------------------------------------------------------

def format_scan_line(tx: dict, res: dict, idx: int, total: int) -> str:
    score = res.get("fraud_score", 0)
    tid = tx.get("transaction_id", "???")
    if score >= 0.65:
        cls, tag = "c-alert", "▲ THREAT"
    elif score >= 0.35:
        cls, tag = "c-warn", "◆ CAUTION"
    else:
        cls, tag = "c-ok", "● CLEAR"
    reason = res.get("reason", "")[:55]
    extra = f" · {reason}" if reason and reason != "aucune anomalie détectée" else ""
    return (
        f'<div class="{cls}">[{idx+1:03d}/{total:03d}] {tag} · {tid} · '
        f'{score:.0%} · {tx.get("country","—")} · '
        f'{tx.get("amount","—")} {tx.get("currency","")}{extra}</div>'
    )


def render_tx_row(tx: dict, res: dict, live: bool = False) -> str:
    score = res.get("fraud_score", 0)
    color = score_color(score)
    live_cls = " live" if live else ""
    icon = "▲" if res.get("is_suspicious") else "●"
    return f"""
    <div class="tx-row{live_cls}" style="--c:{color}">
        <div style="color:{color};font-family:Orbitron,sans-serif;font-size:0.72rem;">
            {icon} {tx.get('transaction_id','—')} — {score_label(score)} ({score:.0%})
        </div>
        <div style="color:rgba(168,216,234,0.5);margin-top:0.15rem;">
            {tx.get('user_id','—')} · {tx.get('merchant','—')} ·
            {tx.get('country','—')} · {tx.get('amount','—')} {tx.get('currency','')}
        </div>
        <div style="color:rgba(168,216,234,0.35);font-size:0.65rem;margin-top:0.1rem;">
            {res.get('reason','')}
        </div>
    </div>
    """


# ---------------------------------------------------------------------------
# Données
# ---------------------------------------------------------------------------

def load_data_from_upload(uploaded_file) -> list[dict]:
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
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "sample_transactions.csv")
    return load_transactions(path) or []


def world_clocks_html() -> str:
    cities = [
        ("LOCAL", datetime.now()),
        ("PARIS", datetime.now(timezone.utc)),
        ("NEW YORK", datetime.now(timezone.utc)),
        ("TOKYO", datetime.now(timezone.utc)),
        ("LAGOS", datetime.now(timezone.utc)),
    ]
    parts = []
    for name, dt in cities:
        parts.append(f"{name} {dt.strftime('%H:%M:%S')}")
    return " · ".join(parts)


# ---------------------------------------------------------------------------
# Simulation
# ---------------------------------------------------------------------------

def run_globe_simulation(
    transactions: list[dict],
    results: list[dict],
    globe_slot,
    console_slot,
    target_slot,
    progress_slot,
    speed: float,
):
    total = len(transactions)
    lines = [
        '<div class="c-dim">// GLOBAL FRAUD TRACK SYS — SCAN INITIATED</div>',
        f'<div class="c-dim">// TARGETS: {total} TRANSACTION SIGNATURES</div>',
        '<div class="c-dim">// ROTATE GLOBE TO INSPECT · ORBIT MODE ACTIVE</div><br>',
    ]

    for i, (tx, res) in enumerate(zip(transactions, results)):
        fig = build_globe_3d(transactions, results, highlight_idx=i, scanned_upto=i)
        globe_slot.plotly_chart(fig, use_container_width=True, key=f"globe_sim_{i}")

        lines.append(format_scan_line(tx, res, i, total))
        console_slot.markdown(f'<div class="console">{"".join(lines)}</div>', unsafe_allow_html=True)
        target_slot.markdown(render_tx_row(tx, res, live=True), unsafe_allow_html=True)
        progress_slot.progress((i + 1) / total, text=f"SCANNING {i+1}/{total} — {tx.get('transaction_id', '')}")
        time.sleep(speed)

    lines.append('<br><div class="c-ok">// SCAN COMPLETE — ALL SIGNATURES ANALYZED</div>')
    console_slot.markdown(f'<div class="console">{"".join(lines)}</div>', unsafe_allow_html=True)
    progress_slot.progress(1.0, text="SCAN COMPLETE")


# ---------------------------------------------------------------------------
# Interface
# ---------------------------------------------------------------------------

def render_interface():
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    st.markdown(f"""
    <div class="cmd-bar">
        <div>
            <div class="cmd-title">◈ GLOBAL FRAUD TRACK SYS</div>
            <div class="clock-row">{world_clocks_html()}</div>
        </div>
        <div class="cmd-status">
            <span class="status-pill active">SCANNING</span>
            <span class="status-pill active">TELEMETRY</span>
            <span class="status-pill">DATA</span>
            <span class="status-pill">TARGETS</span>
            <span style="color:rgba(0,229,255,0.4)">{now}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    with st.sidebar:
        st.markdown("### ◈ CONTROL PANEL")
        source = st.radio("SOURCE", ["DÉMO", "IMPORT CSV"], label_visibility="collapsed")
        transactions = []
        if source == "IMPORT CSV":
            up = st.file_uploader("CSV", type=["csv"])
            if up:
                try:
                    transactions = load_data_from_upload(up)
                    st.success(f"{len(transactions)} targets")
                except Exception as e:
                    st.error(str(e))
        else:
            transactions = get_demo_transactions()
            st.info(f"{len(transactions)} signatures")

        st.markdown("---")
        threshold = st.slider("ALERT THRESHOLD", 0.0, 1.0, 0.5, 0.05)
        sim_speed = st.select_slider(
            "SCAN SPEED",
            [0.05, 0.1, 0.2, 0.35, 0.5],
            value=0.2,
            format_func=lambda x: f"{x:.2f}s",
        )
        threats_only = st.checkbox("Threats only", False)

        st.markdown("---")
        st.markdown(f"""
        <div style="font-size:0.65rem;color:rgba(0,229,255,0.4);line-height:1.9;">
        <span style="color:{CYAN_DIM}">● CLEAR</span> &lt; 35%<br>
        <span style="color:{AMBER}">◆ CAUTION</span> 35–65%<br>
        <span style="color:{RED}">▲ THREAT</span> ≥ 65%<br><br>
        🖱️ Drag to rotate globe<br>
        🔍 Scroll to zoom
        </div>
        """, unsafe_allow_html=True)

    if not transactions:
        st.markdown("""
        <div style="text-align:center;padding:5rem;color:rgba(0,229,255,0.25);">
            <div style="font-family:Orbitron;font-size:2.5rem;">◈</div>
            <div style="font-family:Orbitron;letter-spacing:4px;margin-top:1rem;">
                AWAITING TARGET DATA
            </div>
        </div>
        """, unsafe_allow_html=True)
        return

    with st.spinner("INITIALIZING TELEMETRY..."):
        try:
            results = detect_fraud(transactions)
        except Exception as e:
            st.error(f"ENGINE ERROR: {e}")
            return

    for r in results:
        r["is_suspicious"] = r["fraud_score"] >= threshold

    total = len(results)
    n_threats = sum(1 for r in results if r["is_suspicious"])
    n_clear = total - n_threats
    max_score = max((r["fraud_score"] for r in results), default=0)

    # KPI row
    k1, k2, k3, k4, k5 = st.columns(5)
    for col, lbl, val, cls in [
        (k1, "TARGETS", str(total), "v-info"),
        (k2, "THREATS", str(n_threats), "v-danger"),
        (k3, "CLEAR", str(n_clear), "v-safe"),
        (k4, "MAX SCORE", f"{max_score:.0%}", hud_class(max_score)),
        (k5, "COUNTRIES", str(len({t.get("country") for t in transactions if t.get("country")})), "v-info"),
    ]:
        with col:
            st.markdown(f"""
            <div class="hud">
                <div class="hud-lbl">{lbl}</div>
                <div class="hud-val {cls}">{val}</div>
            </div>
            """, unsafe_allow_html=True)

    tab_globe, tab_scan, tab_intel, tab_export = st.tabs([
        "◈ GLOBE 3D", "◈ LIVE SCAN", "◈ INTELLIGENCE", "◈ EXPORT"
    ])

    # ── GLOBE 3D ──────────────────────────────────────────────────────────
    with tab_globe:
        left, center, right = st.columns([1, 2.4, 1])

        with left:
            st.markdown('<div class="sec-title">Network Traffic</div>', unsafe_allow_html=True)
            scores = [r["fraud_score"] for r in results]
            traffic_fig = go.Figure(go.Bar(
                y=[f"T{i+1:02d}" for i in range(min(12, len(scores)))],
                x=[s * 100 for s in scores[:12]],
                orientation="h",
                marker=dict(
                    color=[score_color(s) for s in scores[:12]],
                    line=dict(color="rgba(0,0,0,0.3)", width=0.5),
                ),
            ))
            traffic_fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(4,14,28,0.6)",
                font=dict(family="Share Tech Mono", color=CYAN, size=9),
                xaxis=dict(range=[0, 100], gridcolor="rgba(0,229,255,0.05)", title=""),
                yaxis=dict(gridcolor="rgba(0,229,255,0.05)"),
                height=220, margin=dict(l=10, r=10, t=10, b=10),
                showlegend=False,
            )
            st.plotly_chart(traffic_fig, use_container_width=True)

            st.markdown('<div class="sec-title">Continental Scan</div>', unsafe_allow_html=True)
            cols_radar = st.columns(2)
            for idx, col in enumerate(cols_radar):
                with col:
                    st.markdown(
                        f'<div class="mini-radar"><div class="mini-sweep" style="animation-delay:{idx*0.5}s"></div></div>'
                        f'<div style="text-align:center;font-size:0.55rem;color:rgba(0,229,255,0.4);margin-top:0.3rem;">'
                        f'ZONE {idx+1}</div>',
                        unsafe_allow_html=True,
                    )

            st.markdown('<div class="sec-title">Signal Feed</div>', unsafe_allow_html=True)
            feed = "".join(
                render_tx_row(t, r)
                for t, r in zip(transactions[:5], results[:5])
            )
            st.markdown(feed, unsafe_allow_html=True)

        with center:
            st.markdown('<div class="sec-title">Global Transaction Map — 3D Orbit</div>', unsafe_allow_html=True)
            st.markdown(
                '<div class="globe-hint">🖱️ CLIQUEZ ET GLISSEZ POUR TOURNER LA PLANÈTE · SCROLL POUR ZOOMER</div>',
                unsafe_allow_html=True,
            )
            fig_globe = build_globe_3d(transactions, results)
            st.plotly_chart(fig_globe, use_container_width=True, key="globe_main")

        with right:
            st.markdown('<div class="sec-title">Target Lock</div>', unsafe_allow_html=True)
            tx_ids = [r["transaction_id"] for r in results]
            sel = st.selectbox("LOCK ON", tx_ids, label_visibility="collapsed")
            sel_idx = tx_ids.index(sel) if sel in tx_ids else 0
            sel_tx, sel_res = transactions[sel_idx], results[sel_idx]
            score = sel_res["fraud_score"]

            st.markdown(render_tx_row(sel_tx, sel_res), unsafe_allow_html=True)

            gauge = go.Figure(go.Indicator(
                mode="gauge+number",
                value=score * 100,
                number={"suffix": "%", "font": {"size": 28, "color": score_color(score), "family": "Orbitron"}},
                gauge={
                    "axis": {"range": [0, 100], "tickcolor": "rgba(0,229,255,0.3)"},
                    "bar": {"color": score_color(score), "thickness": 0.7},
                    "bgcolor": "rgba(4,14,28,0.8)",
                    "borderwidth": 0,
                    "steps": [
                        {"range": [0, 35], "color": "rgba(77,208,225,0.08)"},
                        {"range": [35, 65], "color": "rgba(255,176,32,0.08)"},
                        {"range": [65, 100], "color": "rgba(255,51,85,0.12)"},
                    ],
                },
            ))
            gauge.update_layout(
                height=180, margin=dict(l=15, r=15, t=25, b=10),
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Share Tech Mono", color=CYAN),
            )
            st.plotly_chart(gauge, use_container_width=True)

            lat, lon = COUNTRY_COORDS.get((sel_tx.get("country") or "FR").upper(), (46.0, 2.0))
            st.markdown(f"""
            <div class="hud" style="font-size:0.68rem;line-height:1.8;">
                <div class="hud-lbl">Geo Coordinates</div>
                LAT <span style="color:{CYAN}">{lat:.2f}°</span> ·
                LON <span style="color:{CYAN}">{lon:.2f}°</span><br>
                ALT <span style="color:{CYAN}">{(0.03 + score * 0.12):.3f}</span> (threat elevation)<br>
                STATUS <span style="color:{score_color(score)}">{score_label(score)}</span>
            </div>
            """, unsafe_allow_html=True)

            # Mini globe focused on selection
            mini_fig = build_globe_3d(transactions, results, highlight_idx=sel_idx)
            mini_fig.update_layout(
                height=220,
                scene=dict(camera=dict(eye=dict(x=1.2, y=1.2, z=0.6))),
            )
            st.plotly_chart(mini_fig, use_container_width=True, key=f"globe_mini_{sel_idx}")

    # ── LIVE SCAN ─────────────────────────────────────────────────────────
    with tab_scan:
        st.markdown('<div class="sec-title">Sequential Globe Scan Simulation</div>', unsafe_allow_html=True)
        c_btn, c_prog = st.columns([1, 3])
        with c_btn:
            launch = st.button("▶ INITIATE SCAN", use_container_width=True)
        with c_prog:
            prog_slot = st.empty()

        globe_slot = st.empty()
        st.markdown(
            '<div class="globe-hint">SIMULATION EN TEMPS RÉEL — ROTATION LIBRE PENDANT LE SCAN</div>',
            unsafe_allow_html=True,
        )
        c_log, c_tgt = st.columns([1.5, 1])
        with c_log:
            st.markdown('<div class="sec-title">Telemetry Console</div>', unsafe_allow_html=True)
            console_slot = st.empty()
        with c_tgt:
            st.markdown('<div class="sec-title">Active Target</div>', unsafe_allow_html=True)
            target_slot = st.empty()

        if launch:
            run_globe_simulation(
                transactions, results,
                globe_slot, console_slot, target_slot, prog_slot, sim_speed,
            )
        else:
            globe_slot.plotly_chart(
                build_globe_3d(transactions, results),
                use_container_width=True, key="globe_idle",
            )
            console_slot.markdown("""
            <div class="console">
                <div class="c-dim">// SYSTEM STANDBY</div>
                <div class="c-dim">// Press INITIATE SCAN to analyze each transaction on the 3D globe</div>
                <div class="c-dim">// Arcs connect transactions from the same user across countries</div>
            </div>
            """, unsafe_allow_html=True)

    # ── INTELLIGENCE ──────────────────────────────────────────────────────
    with tab_intel:
        data = list(zip(transactions, results))
        if threats_only:
            data = [(t, r) for t, r in data if r["is_suspicious"]]

        c1, c2 = st.columns(2)
        with c1:
            st.markdown('<div class="sec-title">Threat Spectrum</div>', unsafe_allow_html=True)
            hist = go.Figure(go.Histogram(
                x=[r["fraud_score"] for r in results], nbinsx=20,
                marker=dict(color=CYAN, line=dict(color="rgba(0,0,0,0.4)", width=0.5)),
            ))
            hist.add_vline(x=threshold, line_dash="dash", line_color=RED,
                           annotation_text=f"Threshold {threshold:.0%}")
            hist.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(4,14,28,0.6)",
                font=dict(family="Share Tech Mono", color=CYAN),
                height=260, margin=dict(l=10, r=10, t=10, b=10),
            )
            st.plotly_chart(hist, use_container_width=True)

            st.markdown('<div class="sec-title">Country Risk Heatmap</div>', unsafe_allow_html=True)
            df_geo = pd.DataFrame([
                {"country": t.get("country", "??"), "score": r["fraud_score"],
                 "suspicious": r["is_suspicious"]}
                for t, r in zip(transactions, results)
            ])
            if not df_geo.empty:
                agg = df_geo.groupby("country").agg(
                    avg=("score", "mean"), n=("score", "count"), threats=("suspicious", "sum"),
                ).reset_index().sort_values("avg", ascending=False)
                bar = go.Figure(go.Bar(
                    x=agg["country"], y=agg["avg"],
                    marker=dict(color=[score_color(s) for s in agg["avg"]]),
                    text=agg["threats"], textposition="outside",
                ))
                bar.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(4,14,28,0.6)",
                    font=dict(family="Share Tech Mono", color=CYAN, size=10),
                    yaxis=dict(range=[0, 1], title="Avg Score"),
                    height=260, margin=dict(l=10, r=10, t=10, b=10),
                )
                st.plotly_chart(bar, use_container_width=True)

        with c2:
            st.markdown('<div class="sec-title">Transaction Registry</div>', unsafe_allow_html=True)
            if not data:
                st.info("No threats detected.")
            else:
                st.markdown("".join(render_tx_row(t, r) for t, r in data), unsafe_allow_html=True)

    # ── EXPORT ────────────────────────────────────────────────────────────
    with tab_export:
        st.markdown('<div class="sec-title">Data Transmission</div>', unsafe_allow_html=True)
        df_out = pd.DataFrame(results)
        e1, e2 = st.columns(2)
        with e1:
            st.download_button(
                "⬇ EXPORT CSV", df_out.to_csv(index=False).encode("utf-8"),
                "global_fraud_track.csv", "text/csv", use_container_width=True,
            )
        with e2:
            st.download_button(
                "⬇ EXPORT JSON",
                json.dumps(results, ensure_ascii=False, indent=2).encode("utf-8"),
                "global_fraud_track.json", "application/json", use_container_width=True,
            )
        st.dataframe(df_out, use_container_width=True, hide_index=True)


render_interface()

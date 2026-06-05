"""
app.py — GLOBAL TRACK SYS · HUD fidèle référence + Plasmosphère 3D
LBS Hackathon IT 2026 — INTELO2026
"""

import io
import json
import math
import os
import random
import sys
import time
from datetime import datetime, timedelta, timezone

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fraud_detection import COUNTRY_COORDS, detect_fraud, load_transactions
from globe_renderer import build_plasma_globe_html

st.set_page_config(
    page_title="GLOBAL TRACK SYS",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="collapsed",
)

CYAN = "#00ffff"
CYAN2 = "#4dd0e1"
AMBER = "#ffb020"
RED = "#ff3355"
GLOBE_HEIGHT = 720

# ---------------------------------------------------------------------------
# CSS — reproduction exacte HUD référence
# ---------------------------------------------------------------------------
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@400;600;700;900&family=Share+Tech+Mono&display=swap');

/* Masquer chrome Streamlit */
[data-testid="stSidebar"] {{ display:none; }}
[data-testid="collapsedControl"] {{ display:none; }}
header[data-testid="stHeader"] {{ background:transparent; }}
.stApp {{
    background: #000810;
    color: {CYAN2};
    font-family: 'Share Tech Mono', monospace;
}}
.block-container {{ padding: 0.4rem 0.8rem 0.6rem; max-width:100%; }}
section[data-testid="stMain"] > div {{ gap:0; }}

/* ── Grille principale HUD ── */
.hud-root {{
    border: 1px solid rgba(0,255,255,0.22);
    background: #000810;
    box-shadow: 0 0 40px rgba(0,255,255,0.04), inset 0 0 60px rgba(0,40,80,0.15);
}}

/* Header */
.hud-top {{
    display:flex; align-items:center; justify-content:space-between;
    padding: 0.45rem 0.9rem;
    border-bottom: 1px solid rgba(0,255,255,0.2);
    background: linear-gradient(90deg, rgba(0,255,255,0.04), rgba(0,80,120,0.06), rgba(0,255,255,0.04));
}}
.hud-logo {{
    font-family:'Orbitron',sans-serif; font-size:1.05rem; font-weight:900;
    letter-spacing:5px; color:{CYAN};
    text-shadow: 0 0 12px rgba(0,255,255,0.6);
}}
.hud-clocks {{
    display:flex; gap:1.1rem; font-size:0.58rem; letter-spacing:1px;
    color:rgba(0,255,255,0.55);
}}
.hud-clocks span {{ color:{CYAN}; }}
.hud-status {{
    display:flex; gap:0.5rem; align-items:center; font-size:0.55rem; letter-spacing:2px;
}}
.pill {{
    padding:0.15rem 0.45rem; border:1px solid rgba(0,255,255,0.3);
    color:rgba(0,255,255,0.6); background:rgba(0,255,255,0.03);
}}
.pill.on {{
    color:{CYAN}; border-color:{CYAN};
    box-shadow:0 0 8px rgba(0,255,255,0.3);
    animation: blink 2s infinite;
}}
@keyframes blink {{ 50% {{ opacity:0.5; }} }}

/* Corps 3 colonnes */
.hud-body {{
    display:grid;
    grid-template-columns: 180px 1fr 180px;
    min-height: {GLOBE_HEIGHT}px;
    border-bottom: 1px solid rgba(0,255,255,0.15);
}}
.globe-zone {{
    margin: -0.3rem -0.5rem 0;
    padding: 0;
}}
.globe-zone [data-testid="stVerticalBlock"] {{
    gap: 0.2rem;
}}
.globe-zone iframe {{
    border: none !important;
    border-radius: 4px;
    box-shadow: 0 0 60px rgba(0,180,255,0.12), inset 0 0 40px rgba(0,60,120,0.2);
}}
.hud-col {{
    border-right: 1px solid rgba(0,255,255,0.12);
    padding: 0.5rem 0.55rem;
    overflow: hidden;
}}
.hud-col:last-child {{ border-right:none; }}
.hud-col-center {{
    border-right: 1px solid rgba(0,255,255,0.12);
    padding: 0;
    position: relative;
    background: radial-gradient(ellipse at center, rgba(0,60,100,0.12) 0%, transparent 70%);
}}

/* Panneaux */
.pnl-title {{
    font-family:'Orbitron',sans-serif; font-size:0.55rem;
    letter-spacing:2.5px; color:{CYAN}; text-transform:uppercase;
    border-bottom:1px solid rgba(0,255,255,0.18);
    padding-bottom:0.25rem; margin-bottom:0.4rem;
}}

/* Network traffic bars */
.traffic-bars {{ display:flex; gap:3px; align-items:flex-end; height:70px; margin-bottom:0.4rem; }}
.tbar {{
    flex:1; background:linear-gradient(180deg, {CYAN}, rgba(0,255,255,0.1));
    animation: barPulse 2s ease-in-out infinite;
    min-height:4px;
}}
@keyframes barPulse {{
    0%,100% {{ opacity:0.6; }} 50% {{ opacity:1; }}
}}

/* Bitstream */
.bitstream {{
    font-size:0.52rem; color:rgba(0,255,255,0.3); line-height:1.5;
    height:48px; overflow:hidden; position:relative;
}}
.bitstream-inner {{
    animation: scrollUp 8s linear infinite;
}}
@keyframes scrollUp {{ to {{ transform:translateY(-50%); }} }}

/* Radar router table */
.radar-table {{ width:100%; font-size:0.52rem; border-collapse:collapse; }}
.radar-table th {{
    color:rgba(0,255,255,0.45); text-align:left; padding:0.15rem 0.2rem;
    border-bottom:1px solid rgba(0,255,255,0.15); letter-spacing:1px;
}}
.radar-table td {{
    padding:0.12rem 0.2rem; color:rgba(77,208,225,0.7);
    border-bottom:1px solid rgba(0,255,255,0.05);
}}

/* Continental radars — 6 comme l'image */
.continental {{
    display:grid; grid-template-columns:repeat(3,1fr); gap:0.35rem; margin-top:0.4rem;
}}
.cont-radar {{
    text-align:center;
}}
.cr-circle {{
    width:52px; height:52px; border-radius:50%; margin:0 auto;
    border:1px solid rgba(0,255,255,0.3);
    background:
        radial-gradient(circle, transparent 30%, rgba(0,255,255,0.04) 31%, transparent 32%),
        radial-gradient(circle, transparent 60%, rgba(0,255,255,0.06) 61%, transparent 62%),
        #000810;
    position:relative; overflow:hidden;
}}
.cr-sweep {{
    position:absolute; top:50%; left:50%; width:50%; height:1px;
    background:linear-gradient(90deg,{CYAN},transparent);
    transform-origin:left center;
    animation:spin 2s linear infinite;
}}
@keyframes spin {{ to {{ transform:rotate(360deg); }} }}
.cr-label {{ font-size:0.45rem; color:rgba(0,255,255,0.4); margin-top:0.15rem; letter-spacing:0.5px; }}

/* Target panels droite */
.target-box {{
    background:rgba(0,20,40,0.6); border:1px solid rgba(0,255,255,0.15);
    padding:0.45rem 0.55rem; margin-bottom:0.4rem; font-size:0.58rem; line-height:1.7;
}}
.target-box .lbl {{ color:rgba(0,255,255,0.4); letter-spacing:1px; }}
.target-box .val {{ color:{CYAN}; }}

/* Bottom bar */
.hud-bottom {{
    display:grid; grid-template-columns: 1.4fr 1fr 180px;
    padding: 0.45rem 0.55rem; gap: 0.5rem;
    border-top: 1px solid rgba(0,255,255,0.12);
}}
.bottom-panel {{
    border: 1px solid rgba(0,255,255,0.12);
    padding: 0.4rem 0.55rem;
    background: rgba(0,15,30,0.5);
}}
.flight-bar {{
    height:4px; background:rgba(0,255,255,0.1); border-radius:2px; margin:0.35rem 0;
    overflow:hidden;
}}
.flight-fill {{
    height:100%; background:linear-gradient(90deg,{CYAN},{CYAN2});
    box-shadow:0 0 6px rgba(0,255,255,0.5);
    animation: flightMove 3s ease-in-out infinite;
}}
@keyframes flightMove {{
    0% {{ width:20%; }} 50% {{ width:75%; }} 100% {{ width:20%; }}
}}

/* Signal waveform */
.waveform {{
    display:flex; align-items:center; gap:2px; height:40px;
}}
.wbar {{
    flex:1; background:{CYAN}; opacity:0.5;
    animation: wave 1.2s ease-in-out infinite;
}}
@keyframes wave {{
    0%,100% {{ height:20%; opacity:0.3; }}
    50% {{ height:100%; opacity:0.9; }}
}}

/* Satellite wireframe SVG */
.sat-svg {{ width:100%; height:80px; }}

/* Controls discrets */
.ctrl-bar {{
    display:flex; gap:0.5rem; align-items:center;
    padding:0.3rem 0.55rem;
    border-bottom:1px solid rgba(0,255,255,0.08);
    font-size:0.58rem;
}}
.stButton > button {{
    font-family:'Orbitron',sans-serif !important; font-size:0.55rem !important;
    letter-spacing:1px; padding:0.2rem 0.6rem !important;
    background:rgba(0,255,255,0.06) !important;
    border:1px solid rgba(0,255,255,0.35) !important;
    color:{CYAN} !important;
}}
[data-testid="stPlotlyChart"] {{ background:transparent !important; }}

::-webkit-scrollbar {{ width:3px; }}
::-webkit-scrollbar-thumb {{ background:rgba(0,255,255,0.25); }}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Utilitaires
# ---------------------------------------------------------------------------

def hex_to_rgba(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"


def score_color(score: float) -> str:
    if score < 0.35:
        return CYAN2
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


def _parse_amount(raw) -> float:
    try:
        return max(float(raw), 0.0)
    except (TypeError, ValueError):
        return 0.0


def city_clock(offset_hours: int) -> str:
    dt = datetime.now(timezone.utc) + timedelta(hours=offset_hours)
    return dt.strftime("%H:%M:%S")


def clocks_html() -> str:
    return (
        f'<span>LOCAL {datetime.now().strftime("%H:%M:%S")}</span>'
        f'<span>LOS ANGELES {city_clock(-7)}</span>'
        f'<span>NEW YORK {city_clock(-4)}</span>'
        f'<span>LONDON {city_clock(0)}</span>'
        f'<span>PARIS {city_clock(1)}</span>'
        f'<span>BEIJING {city_clock(8)}</span>'
    )


CONTINENT_MAP = {
    "US": "NORTH USA", "CA": "NORTH USA", "MX": "NORTH USA",
    "BR": "SOUTH AM", "AR": "SOUTH AM", "CL": "SOUTH AM",
    "FR": "EUROPE", "DE": "EUROPE", "GB": "EUROPE", "IT": "EUROPE",
    "ES": "EUROPE", "NL": "EUROPE", "BE": "EUROPE", "RU": "EUROPE",
    "NG": "AFRICA", "ZA": "AFRICA", "EG": "AFRICA", "KE": "AFRICA",
    "CN": "ASIA", "JP": "ASIA", "IN": "ASIA", "KR": "ASIA",
    "AU": "AUSTRALIA", "NZ": "AUSTRALIA",
}


def continent_of(country: str) -> str:
    return CONTINENT_MAP.get((country or "").upper(), "EUROPE")


def build_globe_payload(
    transactions: list[dict],
    results: list[dict],
    threshold: float,
    highlight_idx: int | None = None,
) -> tuple[list[dict], list[dict], str | None]:
    points = []
    for i, (tx, res) in enumerate(zip(transactions, results)):
        code = (tx.get("country") or "FR").upper()
        lat, lon = COUNTRY_COORDS.get(code, (46.0, 2.0))
        score = res.get("fraud_score", 0)
        lift = 0.02 + score * 0.08
        points.append({
            "id": tx.get("transaction_id", f"T{i}"),
            "lat": lat, "lon": lon,
            "score": score,
            "lift": lift,
            "suspicious": res.get("fraud_score", 0) >= threshold,
        })

    arcs = []
    by_user: dict[str, list[int]] = {}
    for i, tx in enumerate(transactions):
        uid = tx.get("user_id") or ""
        if uid:
            by_user.setdefault(uid, []).append(i)

    for indices in by_user.values():
        for j in range(len(indices) - 1):
            i1, i2 = indices[j], indices[j + 1]
            c1 = (transactions[i1].get("country") or "FR").upper()
            c2 = (transactions[i2].get("country") or "FR").upper()
            lat1, lon1 = COUNTRY_COORDS.get(c1, (46.0, 2.0))
            lat2, lon2 = COUNTRY_COORDS.get(c2, (46.0, 2.0))
            arcs.append({
                "lat1": lat1, "lon1": lon1,
                "lat2": lat2, "lon2": lon2,
                "score": max(results[i1]["fraud_score"], results[i2]["fraud_score"]),
                "lift": 0.15,
            })

    highlight_id = None
    if highlight_idx is not None and highlight_idx < len(transactions):
        highlight_id = transactions[highlight_idx].get("transaction_id")

    return points, arcs, highlight_id


def render_plasma_globe(
    transactions: list[dict],
    results: list[dict],
    threshold: float,
    highlight_idx: int | None = None,
    height: int = 540,
):
    points, arcs, hid = build_globe_payload(transactions, results, threshold, highlight_idx)
    html = build_plasma_globe_html(points, arcs, hid, height)
    components.html(html, height=height + 4, scrolling=False)


def traffic_bars_html(scores: list[float]) -> str:
    bars = []
    for i, s in enumerate(scores[:16]):
        h = max(int(s * 100), 8)
        delay = i * 0.12
        bars.append(
            f'<div class="tbar" style="height:{h}%;animation-delay:{delay}s"></div>'
        )
    return f'<div class="traffic-bars">{"".join(bars)}</div>'


def bitstream_html() -> str:
    lines = []
    for _ in range(12):
        hexline = " ".join(f"{random.randint(0,255):02X}" for _ in range(8))
        lines.append(f"0x{hexline} // TX_STREAM_ACTIVE")
    content = "<br>".join(lines) * 2
    return f'<div class="bitstream"><div class="bitstream-inner">{content}</div></div>'


def radar_table_html(transactions: list[dict], results: list[dict]) -> str:
    rows = []
    for tx, res in list(zip(transactions, results))[:8]:
        tid = tx.get("transaction_id", "—")
        uid = tx.get("user_id", "—") or "—"
        score = res.get("fraud_score", 0)
        rows.append(
            f"<tr><td>{tid}</td><td>{uid}</td>"
            f"<td>{score:.0%}</td><td>{tx.get('country','—')}</td></tr>"
        )
    return f"""
    <table class="radar-table">
        <tr><th>TX ID</th><th>USER</th><th>SCORE</th><th>GEO</th></tr>
        {''.join(rows)}
    </table>
    """


def render_continental_radars(transactions: list[dict]) -> None:
    """Affiche les 6 radars continentaux via components.html (CSS embarqué)."""
    regions = ["NORTH USA", "SOUTH AM", "EUROPE", "AFRICA", "ASIA", "AUSTRALIA"]
    counts: dict[str, int] = {r: 0 for r in regions}
    for tx in transactions:
        region = continent_of(tx.get("country", ""))
        counts[region] = counts.get(region, 0) + 1

    cells = []
    for r in regions:
        n = counts.get(r, 0)
        dur = round(max(1.5, 1.5 + n * 0.1), 2)
        cells.append(f"""
        <div class="cont-radar">
            <div class="cr-circle">
                <div class="cr-sweep" style="animation-duration:{dur}s"></div>
            </div>
            <div class="cr-label">{r}<br>{n} sig</div>
        </div>""")

    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8">
    <style>
      * {{ margin:0; padding:0; box-sizing:border-box; }}
      body {{ background:#000810; font-family:'Courier New',monospace; }}
      .continental {{
        display:grid; grid-template-columns:repeat(3,1fr); gap:6px; padding:4px;
      }}
      .cont-radar {{ text-align:center; }}
      .cr-circle {{
        width:52px; height:52px; border-radius:50%; margin:0 auto;
        border:1px solid rgba(0,255,255,0.35);
        background:
          radial-gradient(circle, transparent 30%, rgba(0,255,255,0.04) 31%, transparent 32%),
          radial-gradient(circle, transparent 60%, rgba(0,255,255,0.07) 61%, transparent 62%),
          #000810;
        position:relative; overflow:hidden;
      }}
      .cr-sweep {{
        position:absolute; top:50%; left:50%; width:50%; height:1px;
        background:linear-gradient(90deg,#00ffff,transparent);
        transform-origin:left center;
        animation:spin linear infinite;
      }}
      @keyframes spin {{ to {{ transform:rotate(360deg); }} }}
      .cr-label {{
        font-size:9px; color:rgba(0,255,255,0.45); margin-top:4px;
        letter-spacing:0.5px; line-height:1.4;
      }}
    </style></head><body>
    <div class="continental">{"".join(cells)}</div>
    </body></html>"""

    components.html(html, height=145, scrolling=False)


def waveform_html() -> str:
    bars = []
    for i in range(40):
        delay = i * 0.05
        bars.append(f'<div class="wbar" style="animation-delay:{delay}s"></div>')
    return f'<div class="waveform">{"".join(bars)}</div>'


def satellite_svg() -> str:
    return """
    <svg class="sat-svg" viewBox="0 0 160 80" fill="none" xmlns="http://www.w3.org/2000/svg">
      <rect x="70" y="35" width="20" height="10" stroke="#00ffff" stroke-width="0.8" fill="rgba(0,255,255,0.05)"/>
      <line x1="50" y1="40" x2="70" y2="40" stroke="#00ffff" stroke-width="0.6" opacity="0.7"/>
      <line x1="90" y1="40" x2="110" y2="40" stroke="#00ffff" stroke-width="0.6" opacity="0.7"/>
      <rect x="30" y="38" width="20" height="4" stroke="#00ffff" stroke-width="0.5" fill="none"/>
      <rect x="110" y="38" width="20" height="4" stroke="#00ffff" stroke-width="0.5" fill="none"/>
      <line x1="80" y1="45" x2="80" y2="60" stroke="#00ffff" stroke-width="0.5" opacity="0.5"/>
      <circle cx="80" cy="30" r="3" stroke="#00ffff" stroke-width="0.6" fill="rgba(0,255,255,0.2)">
        <animate attributeName="opacity" values="0.3;1;0.3" dur="2s" repeatCount="indefinite"/>
      </circle>
      <text x="5" y="75" fill="rgba(0,255,255,0.4)" font-size="7" font-family="monospace">SAT-025 · ORBIT ACTIVE</text>
    </svg>
    """


def target_panels_html(tx: dict, res: dict) -> str:
    code = (tx.get("country") or "FR").upper()
    lat, lon = COUNTRY_COORDS.get(code, (46.0, 2.0))
    score = res.get("fraud_score", 0)
    color = score_color(score)
    return f"""
    <div class="target-box">
        <div class="pnl-title">Global Position</div>
        <div><span class="lbl">LAT </span><span class="val">{lat:.4f}°</span></div>
        <div><span class="lbl">LON </span><span class="val">{lon:.4f}°</span></div>
        <div><span class="lbl">ALT </span><span class="val">{(0.02+score*0.08):.4f}</span></div>
        <div><span class="lbl">ZONE </span><span class="val">{code}</span></div>
    </div>
    <div class="target-box">
        <div class="pnl-title">Target Data</div>
        <div><span class="lbl">ID </span><span class="val" style="color:{color}">{tx.get('transaction_id','—')}</span></div>
        <div><span class="lbl">USER </span><span class="val">{tx.get('user_id','—')}</span></div>
        <div><span class="lbl">SCORE </span><span class="val" style="color:{color}">{score:.0%}</span></div>
        <div><span class="lbl">STATUS </span><span class="val" style="color:{color}">{score_label(score)}</span></div>
        <div><span class="lbl">AMT </span><span class="val">{tx.get('amount','—')} {tx.get('currency','')}</span></div>
        <div style="margin-top:0.3rem;color:rgba(77,208,225,0.5);font-size:0.52rem;">{res.get('reason','')[:80]}</div>
    </div>
    """


def flight_track_html(tx: dict, res: dict) -> str:
    score = res.get("fraud_score", 0)
    c1 = (tx.get("country") or "—").upper()
    return f"""
    <div class="pnl-title">Transaction Track</div>
    <div style="font-size:0.58rem;line-height:1.7;color:rgba(77,208,225,0.7);">
        <span style="color:{CYAN}">{tx.get('transaction_id','—')}</span>
        · {tx.get('user_id','—')} · {tx.get('merchant','—')}<br>
        ORIGIN <span style="color:{CYAN}">{c1}</span>
        → DEST <span style="color:{CYAN}">{tx.get('currency','—')}</span>
        · SCORE <span style="color:{score_color(score)}">{score:.0%}</span>
    </div>
    <div class="flight-bar"><div class="flight-fill" style="width:{score*100:.0f}%"></div></div>
    <div style="font-size:0.5rem;color:rgba(0,255,255,0.35);">TRACK PROGRESS · {score_label(score)}</div>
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


# ---------------------------------------------------------------------------
# Résultats dynamiques post-scan
# ---------------------------------------------------------------------------

RESULTS_CSS = f"""
<style>
/* ── Résultats post-scan ── */
.results-header {{
    font-family:'Orbitron',sans-serif; font-size:0.7rem; letter-spacing:3px;
    color:{CYAN}; text-shadow:0 0 10px rgba(0,255,255,0.4);
    border-bottom:1px solid rgba(0,255,255,0.2); padding-bottom:0.4rem;
    margin:1.2rem 0 0.8rem;
    display:flex; justify-content:space-between; align-items:center;
}}
.results-grid {{
    display:grid;
    grid-template-columns:repeat(auto-fill, minmax(260px, 1fr));
    gap:0.5rem;
    margin-bottom:1rem;
}}
.res-card {{
    background:rgba(0,15,30,0.8);
    border:1px solid var(--cc);
    border-left:3px solid var(--cc);
    padding:0.6rem 0.75rem;
    position:relative;
    animation: cardIn 0.4s ease forwards;
    opacity:0;
}}
@keyframes cardIn {{
    from {{ opacity:0; transform:translateY(8px); }}
    to   {{ opacity:1; transform:translateY(0); }}
}}
.res-card-id {{
    font-family:'Orbitron',sans-serif; font-size:0.68rem; font-weight:700;
    color:var(--cc);
}}
.res-card-meta {{
    font-size:0.58rem; color:rgba(77,208,225,0.55); margin-top:0.2rem;
    line-height:1.6;
}}
.res-card-score {{
    font-family:'Orbitron',sans-serif; font-size:1.1rem; font-weight:700;
    color:var(--cc); text-align:right; position:absolute; top:0.5rem; right:0.75rem;
}}
.res-bar {{
    height:2px; background:rgba(0,255,255,0.08); margin:0.35rem 0 0.2rem; overflow:hidden;
}}
.res-bar-fill {{
    height:100%; background:var(--cc);
    box-shadow:0 0 6px var(--cc);
}}
.res-reason {{
    font-size:0.55rem; color:rgba(77,208,225,0.4); line-height:1.5; margin-top:0.15rem;
}}
.res-badge {{
    display:inline-block; font-size:0.5rem; letter-spacing:1px; font-family:'Orbitron',sans-serif;
    padding:0.1rem 0.3rem; border:1px solid var(--cc); color:var(--cc);
    background:rgba(0,0,0,0.4); margin-top:0.2rem;
}}
.kpi-strip {{
    display:flex; gap:0.6rem; margin-bottom:0.8rem; flex-wrap:wrap;
}}
.kpi-box {{
    flex:1; min-width:90px;
    background:rgba(0,15,30,0.85);
    border:1px solid rgba(0,255,255,0.15);
    border-top:2px solid var(--kc);
    padding:0.5rem 0.7rem; text-align:center;
    animation: cardIn 0.5s ease forwards; opacity:0;
}}
.kpi-val {{
    font-family:'Orbitron',sans-serif; font-size:1.4rem; font-weight:700; color:var(--kc);
    text-shadow:0 0 10px var(--kc);
}}
.kpi-lbl {{
    font-size:0.52rem; letter-spacing:1.5px; color:rgba(0,255,255,0.45); margin-top:0.15rem;
}}
.threat-row {{
    background:rgba(255,51,85,0.06);
    border:1px solid rgba(255,51,85,0.25);
    border-left:3px solid {RED};
    padding:0.55rem 0.75rem; margin:0.3rem 0;
    animation: cardIn 0.5s ease forwards; opacity:0;
    font-size:0.62rem;
}}
.threat-row-id {{
    font-family:'Orbitron',sans-serif; font-size:0.65rem; color:{RED}; font-weight:700;
}}
</style>
"""

def _render_scan_results(scan_data: list[tuple], threshold: float):
    """Affiche les résultats du scan de façon dynamique et visuelle."""
    st.markdown(RESULTS_CSS, unsafe_allow_html=True)

    all_tx = [d[0] for d in scan_data]
    all_res = [d[1] for d in scan_data]
    total = len(all_res)
    threats = [(tx, res) for tx, res in scan_data if res["fraud_score"] >= threshold]
    n_thr = len(threats)
    avg_score = sum(r["fraud_score"] for r in all_res) / total if total else 0
    max_score = max(r["fraud_score"] for r in all_res) if all_res else 0
    n_countries = len({tx.get("country") for tx in all_tx if tx.get("country")})

    # KPI strip
    kpis = [
        (str(total),   "SIGNATURES",  CYAN,  "0s"),
        (str(n_thr),   "THREATS",     RED,   "0.1s"),
        (f"{avg_score:.0%}", "AVG SCORE", AMBER, "0.2s"),
        (f"{max_score:.0%}", "MAX SCORE", RED if max_score >= 0.65 else AMBER, "0.3s"),
        (str(n_countries), "COUNTRIES", CYAN2, "0.4s"),
    ]
    st.markdown(
        f'<div class="results-header">'
        f'<span>◈ RAPPORT D\'ANALYSE — SCAN COMPLET</span>'
        f'<span style="font-size:0.55rem;color:rgba(0,255,255,0.4);">'
        f'{total} SIGNATURES · {n_thr} MENACES DÉTECTÉES'
        f'</span></div>',
        unsafe_allow_html=True,
    )

    kpi_cols = st.columns(len(kpis))
    for col, (v, l, c, d) in zip(kpi_cols, kpis):
        with col:
            st.markdown(
                f'<div class="kpi-box" style="--kc:{c};animation-delay:{d}">'
                f'<div class="kpi-val">{v}</div>'
                f'<div class="kpi-lbl">{l}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

    # Menaces en priorité
    if threats:
        st.markdown(f"""
        <div style="font-family:Orbitron;font-size:0.6rem;letter-spacing:2px;
             color:{RED};margin:0.6rem 0 0.4rem;text-shadow:0 0 8px rgba(255,51,85,0.4);">
            ▲ MENACES PRIORITAIRES ({n_thr})
        </div>
        """, unsafe_allow_html=True)

        for delay_i, (tx, res) in enumerate(sorted(threats, key=lambda x: -x[1]["fraud_score"])):
            score = res["fraud_score"]
            color = score_color(score)
            st.markdown(f"""
            <div class="threat-row" style="animation-delay:{delay_i*0.08}s">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <span class="threat-row-id">▲ {tx.get('transaction_id','—')} — {score:.0%}</span>
                    <span style="color:rgba(77,208,225,0.5);font-size:0.55rem;">
                        {tx.get('user_id','—')} · {tx.get('country','—')} ·
                        {tx.get('amount','—')} {tx.get('currency','')}
                    </span>
                </div>
                <div style="height:2px;background:rgba(255,51,85,0.12);margin:0.3rem 0;overflow:hidden;">
                    <div style="height:100%;width:{score*100:.0f}%;background:{RED};
                                box-shadow:0 0 8px {RED};"></div>
                </div>
                <div style="color:rgba(255,100,120,0.6);font-size:0.55rem;">{res.get('reason','')}</div>
            </div>
            """, unsafe_allow_html=True)

    # Toutes les transactions en grille
    st.markdown(
        f'<div style="font-family:Orbitron;font-size:0.6rem;letter-spacing:2px;'
        f'color:{CYAN};margin:0.8rem 0 0.4rem;">◈ TOUTES LES SIGNATURES ({total})</div>',
        unsafe_allow_html=True,
    )

    sorted_data = sorted(scan_data, key=lambda x: -x[1]["fraud_score"])
    # Affichage en 3 colonnes Streamlit
    col_w = 3
    for row_start in range(0, len(sorted_data), col_w):
        row_items = sorted_data[row_start: row_start + col_w]
        cols = st.columns(col_w)
        for col_i, (tx, res) in enumerate(row_items):
            score = res["fraud_score"]
            color = score_color(score)
            icon = "▲" if score >= threshold else ("◆" if score >= 0.35 else "●")
            delay = (row_start + col_i) * 0.04
            with cols[col_i]:
                st.markdown(
                    f'<div class="res-card" style="--cc:{color};animation-delay:{delay}s">'
                    f'<div class="res-card-id">{icon} {tx.get("transaction_id","—")}</div>'
                    f'<div class="res-card-score">{score:.0%}</div>'
                    f'<div class="res-card-meta">'
                    f'👤 {tx.get("user_id","—")}<br>'
                    f'🌍 {tx.get("country","—")} · 💰 {tx.get("amount","—")} {tx.get("currency","")}'
                    f'</div>'
                    f'<div class="res-bar"><div class="res-bar-fill" style="width:{score*100:.0f}%"></div></div>'
                    f'<div class="res-reason">{res.get("reason","")[:80]}</div>'
                    f'<span class="res-badge">{score_label(score)}</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

    # ── SECTION GRAPHIQUES D'INTERPRÉTATION ──────────────────────────────
    st.markdown(f"""
    <div style="font-family:Orbitron,sans-serif;font-size:0.7rem;letter-spacing:3px;
         color:{CYAN};border-bottom:1px solid rgba(0,255,255,0.2);
         padding-bottom:0.4rem;margin:1.4rem 0 1rem;
         text-shadow:0 0 10px rgba(0,255,255,0.3);">
        ◈ ANALYSE GRAPHIQUE — INTERPRÉTATION DES DONNÉES
    </div>
    """, unsafe_allow_html=True)

    _CHART_LAYOUT = dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,15,30,0.75)",
        font=dict(family="Share Tech Mono", color=CYAN2, size=9),
        margin=dict(l=40, r=20, t=30, b=40),
        legend=dict(font=dict(size=8), bgcolor="rgba(0,0,0,0)", bordercolor="rgba(0,255,255,0.1)"),
    )
    _GRID = dict(gridcolor="rgba(0,255,255,0.06)", zeroline=False)

    # Construire le dataframe global
    df = pd.DataFrame([
        {
            "id":        tx.get("transaction_id", f"T{i}"),
            "user":      tx.get("user_id", "—") or "—",
            "country":   (tx.get("country") or "??").upper(),
            "amount":    _parse_amount(tx.get("amount")),
            "timestamp": tx.get("timestamp", ""),
            "merchant":  tx.get("merchant", "—"),
            "score":     res["fraud_score"],
            "suspicious": res["fraud_score"] >= threshold,
            "reason":    res.get("reason", ""),
        }
        for i, (tx, res) in enumerate(scan_data)
    ])

    # ── Ligne 1 : Courbe des scores + Distribution ──────────────────────
    r1c1, r1c2 = st.columns(2)

    with r1c1:
        st.markdown(f'<div class="sec-title">Courbe des scores de fraude</div>',
                    unsafe_allow_html=True)
        df_sorted = df.sort_values("score", ascending=False).reset_index(drop=True)
        fig1 = go.Figure()
        # Zone remplie sous la courbe
        fig1.add_trace(go.Scatter(
            x=df_sorted["id"], y=df_sorted["score"],
            mode="lines+markers",
            line=dict(color=CYAN, width=2, shape="spline"),
            marker=dict(size=[10 if s else 5 for s in df_sorted["suspicious"]],
                        color=[score_color(s) for s in df_sorted["score"]],
                        line=dict(width=1, color="rgba(0,0,0,0.4)")),
            fill="tozeroy",
            fillcolor="rgba(0,255,255,0.06)",
            hovertemplate="<b>%{x}</b><br>Score: %{y:.0%}<extra></extra>",
            name="Score",
        ))
        fig1.add_hline(y=threshold, line_dash="dot", line_color=RED, line_width=1.5,
                       annotation_text=f"Seuil {threshold:.0%}",
                       annotation_font=dict(color=RED, size=8))
        fig1.add_hrect(y0=threshold, y1=1, fillcolor="rgba(255,51,85,0.04)",
                       line_width=0)
        fig1.update_layout(**_CHART_LAYOUT, height=280,
                           xaxis=dict(title="", tickangle=-40, **_GRID),
                           yaxis=dict(title="Score", range=[0, 1.05], **_GRID))
        st.plotly_chart(fig1, key="ch_curve")

    with r1c2:
        st.markdown('<div class="sec-title">Distribution des scores</div>',
                    unsafe_allow_html=True)
        fig2 = go.Figure()
        fig2.add_trace(go.Histogram(
            x=df["score"], nbinsx=20,
            marker=dict(color=CYAN, opacity=0.75,
                        line=dict(color="rgba(0,0,0,0.3)", width=0.5)),
            name="Toutes",
        ))
        fig2.add_trace(go.Histogram(
            x=df[df["suspicious"]]["score"], nbinsx=20,
            marker=dict(color=RED, opacity=0.55,
                        line=dict(color="rgba(0,0,0,0.3)", width=0.5)),
            name="Menaces",
        ))
        fig2.add_vline(x=threshold, line_dash="dot", line_color=AMBER, line_width=1.5,
                       annotation_text=f"Seuil", annotation_font=dict(color=AMBER, size=8))
        fig2.update_layout(**_CHART_LAYOUT, height=280, barmode="overlay",
                           xaxis=dict(title="Score de fraude", **_GRID),
                           yaxis=dict(title="Nb transactions", **_GRID))
        st.plotly_chart(fig2, key="ch_hist")

    # ── Ligne 2 : Montant vs Score + Risque par pays ────────────────────
    r2c1, r2c2 = st.columns(2)

    with r2c1:
        st.markdown('<div class="sec-title">Montant vs Score de fraude</div>',
                    unsafe_allow_html=True)
        df_amt = df[df["amount"] > 0].copy()
        fig3 = go.Figure()
        for label, mask, color in [
            ("CLEAR",   df_amt["score"] < 0.35,                   CYAN2),
            ("CAUTION", (df_amt["score"] >= 0.35) & (df_amt["score"] < 0.65), AMBER),
            ("THREAT",  df_amt["score"] >= 0.65,                  RED),
        ]:
            sub = df_amt[mask]
            if sub.empty:
                continue
            fig3.add_trace(go.Scatter(
                x=sub["amount"], y=sub["score"],
                mode="markers+text",
                marker=dict(size=9, color=color, opacity=0.85,
                            line=dict(width=1, color="rgba(0,0,0,0.3)")),
                text=sub["id"], textposition="top center",
                textfont=dict(size=7, color="rgba(77,208,225,0.5)"),
                name=label,
                hovertemplate="<b>%{text}</b><br>Montant: %{x:.0f}<br>Score: %{y:.0%}<extra></extra>",
            ))
        fig3.add_hline(y=threshold, line_dash="dot", line_color=RED, line_width=1,
                       annotation_text="Seuil", annotation_font=dict(color=RED, size=8))
        fig3.update_layout(**_CHART_LAYOUT, height=290,
                           xaxis=dict(title="Montant", type="log", **_GRID),
                           yaxis=dict(title="Score", range=[0, 1.05], **_GRID))
        st.plotly_chart(fig3, key="ch_scatter")

    with r2c2:
        st.markdown('<div class="sec-title">Risque moyen par pays</div>',
                    unsafe_allow_html=True)
        geo_agg = df.groupby("country").agg(
            avg_score=("score", "mean"),
            n=("score", "count"),
            threats=("suspicious", "sum"),
        ).reset_index().sort_values("avg_score", ascending=True)
        fig4 = go.Figure()
        fig4.add_trace(go.Bar(
            x=geo_agg["avg_score"],
            y=geo_agg["country"],
            orientation="h",
            marker=dict(
                color=[score_color(s) for s in geo_agg["avg_score"]],
                line=dict(color="rgba(0,0,0,0.3)", width=0.5),
            ),
            text=[f"{s:.0%} ({int(t)} ⚠)" for s, t in
                  zip(geo_agg["avg_score"], geo_agg["threats"])],
            textposition="outside",
            textfont=dict(size=8, color=CYAN2),
            hovertemplate="<b>%{y}</b><br>Score moyen: %{x:.0%}<extra></extra>",
        ))
        fig4.add_vline(x=threshold, line_dash="dot", line_color=AMBER, line_width=1)
        fig4.update_layout(**_CHART_LAYOUT,
                           height=max(200, len(geo_agg) * 28),
                           xaxis=dict(title="Score moyen", range=[0, 1.05], **_GRID),
                           yaxis=dict(title="", **_GRID))
        st.plotly_chart(fig4, key="ch_country")

    # ── Ligne 3 : Timeline + Radar utilisateurs ─────────────────────────
    r3c1, r3c2 = st.columns(2)

    with r3c1:
        st.markdown('<div class="sec-title">Timeline des transactions</div>',
                    unsafe_allow_html=True)
        df_ts = df[df["timestamp"] != ""].copy()
        df_ts["ts_parsed"] = pd.to_datetime(df_ts["timestamp"], errors="coerce", utc=True)
        df_ts = df_ts.dropna(subset=["ts_parsed"]).sort_values("ts_parsed")
        if not df_ts.empty:
            fig5 = go.Figure()
            for label, mask, color, sym in [
                ("CLEAR",   df_ts["score"] < 0.35,   CYAN2, "circle"),
                ("CAUTION", (df_ts["score"] >= 0.35) & (df_ts["score"] < 0.65), AMBER, "diamond"),
                ("THREAT",  df_ts["score"] >= 0.65,  RED,   "x"),
            ]:
                sub = df_ts[mask]
                if sub.empty:
                    continue
                fig5.add_trace(go.Scatter(
                    x=sub["ts_parsed"], y=sub["score"],
                    mode="markers",
                    marker=dict(size=10, color=color, symbol=sym, opacity=0.9,
                                line=dict(width=1, color="rgba(0,0,0,0.3)")),
                    text=sub["id"],
                    hovertemplate="<b>%{text}</b><br>%{x}<br>Score: %{y:.0%}<extra></extra>",
                    name=label,
                ))
            # Courbe lissée du risque dans le temps
            fig5.add_trace(go.Scatter(
                x=df_ts["ts_parsed"], y=df_ts["score"],
                mode="lines",
                line=dict(color="rgba(0,255,255,0.25)", width=1.5, dash="dot", shape="spline"),
                showlegend=False, hoverinfo="skip",
            ))
            fig5.add_hline(y=threshold, line_dash="dot", line_color=RED, line_width=1)
            fig5.update_layout(**_CHART_LAYOUT, height=290,
                               xaxis=dict(title="Heure", **_GRID),
                               yaxis=dict(title="Score", range=[0, 1.05], **_GRID))
            st.plotly_chart(fig5, key="ch_timeline")
        else:
            st.markdown(
                '<div style="color:rgba(0,255,255,0.3);font-size:0.65rem;padding:1rem;">'
                'Aucun horodatage disponible pour la timeline.</div>',
                unsafe_allow_html=True,
            )

    with r3c2:
        st.markdown('<div class="sec-title">Profil de risque par utilisateur</div>',
                    unsafe_allow_html=True)
        user_agg = df[df["user"] != "—"].groupby("user").agg(
            avg_score=("score", "mean"),
            max_score=("score", "max"),
            n_tx=("score", "count"),
            n_threats=("suspicious", "sum"),
            total_amount=("amount", "sum"),
        ).reset_index()

        if len(user_agg) >= 3:
            # Radar chart multi-axes
            categories = ["Score Moyen", "Score Max", "Fréquence", "Taux Menace", "Volume €"]
            fig6 = go.Figure()
            max_n = user_agg["n_tx"].max() or 1
            max_amt = user_agg["total_amount"].max() or 1

            for _, row in user_agg.iterrows():
                vals = [
                    row["avg_score"],
                    row["max_score"],
                    row["n_tx"] / max_n,
                    row["n_threats"] / row["n_tx"] if row["n_tx"] else 0,
                    min(row["total_amount"] / max_amt, 1.0),
                ]
                vals += [vals[0]]  # fermer le polygone
                fig6.add_trace(go.Scatterpolar(
                    r=vals,
                    theta=categories + [categories[0]],
                    fill="toself",
                    fillcolor=hex_to_rgba(score_color(row["avg_score"]), 0.08),
                    line=dict(color=score_color(row["avg_score"]), width=1.5),
                    name=row["user"],
                    hovertemplate=(
                        f"<b>{row['user']}</b><br>"
                        f"Score moy: {row['avg_score']:.0%}<br>"
                        f"Nb tx: {int(row['n_tx'])}<br>"
                        f"Menaces: {int(row['n_threats'])}<extra></extra>"
                    ),
                ))
            fig6.update_layout(
                **_CHART_LAYOUT,
                height=290,
                polar=dict(
                    bgcolor="rgba(0,15,30,0.6)",
                    radialaxis=dict(visible=True, range=[0, 1], gridcolor="rgba(0,255,255,0.1)",
                                    tickfont=dict(size=7, color=CYAN2)),
                    angularaxis=dict(gridcolor="rgba(0,255,255,0.12)",
                                     tickfont=dict(size=8, color=CYAN)),
                ),
            )
            st.plotly_chart(fig6, key="ch_radar")
        else:
            # Fallback: barres comparatives utilisateurs
            fig6b = go.Figure(go.Bar(
                x=user_agg["user"],
                y=user_agg["max_score"],
                marker=dict(color=[score_color(s) for s in user_agg["max_score"]]),
                text=[f"{s:.0%}" for s in user_agg["max_score"]],
                textposition="outside", textfont=dict(size=8, color=CYAN2),
            ))
            fig6b.update_layout(**_CHART_LAYOUT, height=290,
                                xaxis=dict(title="Utilisateur", **_GRID),
                                yaxis=dict(title="Score max", range=[0, 1.1], **_GRID))
            st.plotly_chart(fig6b, key="ch_users")


# ---------------------------------------------------------------------------
# Interface principale — layout exact référence
# ---------------------------------------------------------------------------

def render_interface():
    # Contrôles discrets en haut
    with st.expander("◈ CONTROL PANEL", expanded=False):
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            source = st.radio("SOURCE", ["DÉMO", "IMPORT CSV"], horizontal=True)
        with c2:
            threshold = st.slider("SEUIL ALERTE", 0.0, 1.0, 0.5, 0.05)
        with c3:
            sim_speed = st.select_slider("VITESSE SCAN", [0.05, 0.1, 0.2, 0.35], value=0.2)
        with c4:
            uploaded = None
            if source == "IMPORT CSV":
                uploaded = st.file_uploader("CSV", type=["csv"])

    transactions = []
    if source == "IMPORT CSV" and uploaded:
        try:
            transactions = load_data_from_upload(uploaded)
        except Exception as e:
            st.error(str(e))
    else:
        transactions = get_demo_transactions()

    if not transactions:
        st.markdown("""
        <div class="hud-root" style="text-align:center;padding:4rem;color:rgba(0,255,255,0.3);">
            <div style="font-family:Orbitron;font-size:1.5rem;letter-spacing:6px;">GLOBAL TRACK SYS</div>
            <div style="margin-top:1rem;letter-spacing:3px;">AWAITING TARGET DATA</div>
        </div>
        """, unsafe_allow_html=True)
        return

    with st.spinner(""):
        try:
            results = detect_fraud(transactions)
        except Exception as e:
            st.error(f"ENGINE ERROR: {e}")
            return

    for r in results:
        r["is_suspicious"] = r["fraud_score"] >= threshold

    scores = [r["fraud_score"] for r in results]
    n_threats = sum(1 for r in results if r["is_suspicious"])
    top_threat_idx = max(range(len(results)), key=lambda i: results[i]["fraud_score"])
    top_tx, top_res = transactions[top_threat_idx], results[top_threat_idx]

    sel_idx = st.session_state.get("sel_idx", top_threat_idx)
    if sel_idx >= len(transactions):
        sel_idx = 0
    sel_tx, sel_res = transactions[sel_idx], results[sel_idx]

    # ── HEADER ────────────────────────────────────────────────────────────
    st.markdown(f"""
    <div class="hud-root">
        <div class="hud-top">
            <div class="hud-logo">◈ GLOBAL TRACK SYS</div>
            <div class="hud-clocks">{clocks_html()}</div>
            <div class="hud-status">
                <span class="pill on">SCANNING</span>
                <span class="pill on">TELEMETRY</span>
                <span class="pill on">DATA</span>
                <span class="pill">TARGETS {len(transactions)}</span>
                <span class="pill" style="color:{RED if n_threats else CYAN}">
                    ALERTS {n_threats}
                </span>
            </div>
        </div>
    """, unsafe_allow_html=True)

    # ── CORPS ─────────────────────────────────────────────────────────────
    col_l, col_g, col_r = st.columns([0.55, 6.2, 0.55])
    with col_l:
        # Section : Network Traffic
        st.markdown(
            f'<div class="pnl-title">Network Traffic</div>{traffic_bars_html(scores)}',
            unsafe_allow_html=True,
        )
        # Bitstream
        st.markdown(bitstream_html(), unsafe_allow_html=True)
        # Radar Router table
        st.markdown(
            f'<div class="pnl-title" style="margin-top:0.5rem">Radar Router</div>'
            f'{radar_table_html(transactions, results)}',
            unsafe_allow_html=True,
        )
        # Continental Scanning radars
        st.markdown(
            '<div class="pnl-title" style="margin-top:0.5rem">Continental Scanning</div>',
            unsafe_allow_html=True,
        )
        render_continental_radars(transactions)
    with col_g:
        st.markdown('<div class="globe-zone">', unsafe_allow_html=True)
        render_plasma_globe(transactions, results, threshold, highlight_idx=sel_idx, height=GLOBE_HEIGHT)
        scan_col1, scan_col2 = st.columns([1, 3])
        with scan_col1:
            launch = st.button("▶ SCAN")
        with scan_col2:
            prog_ph = st.empty()

        if launch:
            # Réinitialiser les résultats affichés
            st.session_state["scan_done"] = False
            st.session_state["scan_results"] = []

            globe_ph = st.empty()
            prog = st.empty()

            for i, (tx, res) in enumerate(zip(transactions, results)):
                with globe_ph:
                    render_plasma_globe(transactions, results, threshold,
                                        highlight_idx=i, height=GLOBE_HEIGHT)
                prog.progress(
                    (i + 1) / len(transactions),
                    text=f"SCANNING {i+1}/{len(transactions)} — {tx.get('transaction_id','')} · {score_label(res['fraud_score'])}",
                )
                # Accumuler les résultats au fur et à mesure
                st.session_state.setdefault("scan_results", []).append((tx, res))
                time.sleep(sim_speed)

            prog.empty()
            st.session_state["scan_done"] = True
            st.session_state["sel_idx"] = top_threat_idx
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    with col_r:
        tx_ids = [t.get("transaction_id", f"T{i}") for i, t in enumerate(transactions)]
        picked = st.selectbox("LOCK TARGET", range(len(tx_ids)),
                              format_func=lambda i: tx_ids[i],
                              index=sel_idx, label_visibility="collapsed")
        st.session_state["sel_idx"] = picked
        st.markdown(target_panels_html(transactions[picked], results[picked]), unsafe_allow_html=True)

    # ── BOTTOM BAR ────────────────────────────────────────────────────────
    st.markdown('<div class="hud-bottom">', unsafe_allow_html=True)
    bc1, bc2, bc3 = st.columns([1.4, 1, 0.6])
    with bc1:
        st.markdown(
            f'<div class="bottom-panel">{flight_track_html(top_tx, top_res)}</div>',
            unsafe_allow_html=True,
        )
    with bc2:
        st.markdown(
            f'<div class="bottom-panel">'
            f'<div class="pnl-title">Signal Transmission</div>'
            f'{waveform_html()}'
            f'<div style="font-size:0.5rem;color:rgba(0,255,255,0.35);margin-top:0.3rem;">'
            f'FREQ 2.4GHz · BANDWIDTH 480Mbps · ENCRYPTION AES-256</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with bc3:
        st.markdown(
            f'<div class="bottom-panel">{satellite_svg()}</div>',
            unsafe_allow_html=True,
        )
    st.markdown('</div>', unsafe_allow_html=True)

    # ── RÉSULTATS POST-SCAN ───────────────────────────────────────────────
    if st.session_state.get("scan_done") and st.session_state.get("scan_results"):
        _render_scan_results(
            st.session_state["scan_results"],
            threshold,
        )

    # Export discret
    with st.expander("◈ DATA EXPORT"):
        df_out = pd.DataFrame(results)
        e1, e2 = st.columns(2)
        with e1:
            st.download_button("EXPORT CSV", df_out.to_csv(index=False).encode("utf-8"),
                               "global_track_report.csv", "text/csv")
        with e2:
            st.download_button("EXPORT JSON",
                               json.dumps(results, ensure_ascii=False, indent=2).encode("utf-8"),
                               "global_track_report.json", "application/json")
        st.dataframe(df_out, width="stretch", hide_index=True)


render_interface()

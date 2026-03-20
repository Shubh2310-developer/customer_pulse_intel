"""app.py — AI-Powered Customer Pulse & Process Intelligence System

Cyberpunk dark blue / black themed Streamlit dashboard.

Run with:
    streamlit run app.py
"""

from __future__ import annotations

import io
import logging
from pathlib import Path
from typing import Final

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from modules.automation import AutomationEngine
from modules.insights import InsightsEngine
from modules.report_generator import ReportGenerator
from modules.sentiment import SentimentAnalyser

# ── Constants ─────────────────────────────────────────────────────────────────
_DATA_PATH: Final[Path] = Path(__file__).parent / "data" / "customer_feedback.csv"
_APP_TITLE: Final[str] = "Customer Pulse Intel"

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title=_APP_TITLE,
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Cyberpunk CSS ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* ── Font ─────────────────────────────────────────────── */
@import url('https://fonts.googleapis.com/css2?family=Share+Tech+Mono&family=Orbitron:wght@400;700;900&family=Rajdhani:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Rajdhani', sans-serif;
}

/* ── Scrollbar ────────────────────────────────────────── */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: #000; }
::-webkit-scrollbar-thumb { background: #00b4ff; border-radius: 4px; }

/* ── App background ───────────────────────────────────── */
.stApp {
    background-color: #000510;
    background-image:
        linear-gradient(rgba(0,180,255,0.03) 1px, transparent 1px),
        linear-gradient(90deg, rgba(0,180,255,0.03) 1px, transparent 1px);
    background-size: 40px 40px;
}

/* ── Sidebar ──────────────────────────────────────────── */
[data-testid="stSidebar"] {
    background: #00070f !important;
    border-right: 1px solid #00b4ff30;
}
[data-testid="stSidebar"] * {
    color: #a0d4ff !important;
}
[data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {
    color: #00e5ff !important;
    font-family: 'Orbitron', monospace !important;
    font-size: 0.85rem !important;
    letter-spacing: 0.1em;
}

/* ── Header ───────────────────────────────────────────── */
.cyber-header {
    font-family: 'Orbitron', monospace;
    font-size: 2.6rem;
    font-weight: 900;
    color: #00e5ff;
    text-shadow:
        0 0 10px #00e5ff,
        0 0 30px #00b4ff,
        0 0 60px #0080ff44;
    letter-spacing: 0.06em;
    margin-bottom: 0.1rem;
    line-height: 1.1;
}

.cyber-subtitle {
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.82rem;
    color: #0077aa;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    margin-bottom: 1.8rem;
}

/* ── Divider ──────────────────────────────────────────── */
.cyber-line {
    border: none;
    height: 1px;
    background: linear-gradient(90deg, transparent, #00b4ff55, #00e5ff, #00b4ff55, transparent);
    margin: 1.4rem 0;
}

/* ── Section header ───────────────────────────────────── */
.cyber-section {
    font-family: 'Orbitron', monospace;
    font-size: 0.78rem;
    font-weight: 700;
    color: #00e5ff;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    margin: 1.4rem 0 0.8rem;
    padding-bottom: 0.45rem;
    border-bottom: 1px solid #00b4ff30;
    text-shadow: 0 0 8px #00e5ff88;
}

/* ── KPI card ─────────────────────────────────────────── */
.kpi-card {
    background: linear-gradient(135deg, #000d1a, #001525);
    border: 1px solid #00b4ff55;
    border-top: 2px solid #00e5ff;
    border-radius: 4px;
    padding: 1.2rem 1rem;
    text-align: center;
    position: relative;
    overflow: hidden;
    transition: border-color 0.25s ease, box-shadow 0.25s ease;
    clip-path: polygon(0 0, calc(100% - 10px) 0, 100% 10px, 100% 100%, 10px 100%, 0 calc(100% - 10px));
}
.kpi-card::before {
    content: '';
    position: absolute;
    top: 0; left: -100%;
    width: 60%; height: 100%;
    background: linear-gradient(90deg, transparent, rgba(0,180,255,0.05), transparent);
    transition: left 0.6s ease;
}
.kpi-card:hover::before { left: 150%; }
.kpi-card:hover {
    border-color: #00e5ff;
    box-shadow: 0 0 20px #00b4ff33, inset 0 0 20px #00b4ff08;
}

.kpi-label {
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.65rem;
    color: #005577;
    letter-spacing: 0.15em;
    text-transform: uppercase;
    margin-bottom: 0.5rem;
}
.kpi-value {
    font-family: 'Orbitron', monospace;
    font-size: 1.85rem;
    font-weight: 700;
    color: #00e5ff;
    text-shadow: 0 0 12px #00e5ffaa;
    line-height: 1;
}
.kpi-sub {
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.68rem;
    color: #004466;
    margin-top: 0.4rem;
    letter-spacing: 0.08em;
}
.kpi-card.negative .kpi-value { color: #ff3d71; text-shadow: 0 0 12px #ff3d71aa; }
.kpi-card.positive .kpi-value { color: #00ffaa; text-shadow: 0 0 12px #00ffaaaa; }
.kpi-card.neutral  .kpi-value { color: #00b4ff; text-shadow: 0 0 12px #00b4ffaa; }

/* ── Report block ─────────────────────────────────────── */
.report-block {
    background: #00070f;
    border: 1px solid #00b4ff33;
    border-left: 3px solid #00e5ff;
    border-radius: 4px;
    padding: 1.4rem 1.8rem;
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.78rem;
    color: #80d4ff;
    line-height: 1.8;
    white-space: pre-wrap;
    word-wrap: break-word;
    text-shadow: 0 0 4px rgba(0,229,255,0.15);
}

/* ── Automation card ──────────────────────────────────── */
.auto-card {
    border-radius: 4px;
    padding: 1.1rem 1.4rem;
    margin-bottom: 0.9rem;
    position: relative;
    clip-path: polygon(0 0, calc(100% - 14px) 0, 100% 14px, 100% 100%, 0 100%);
}
.auto-card-high {
    background: linear-gradient(135deg, #1a0008, #250010);
    border: 1px solid #ff3d7166;
    border-left: 3px solid #ff3d71;
}
.auto-card-medium {
    background: linear-gradient(135deg, #1a1200, #251800);
    border: 1px solid #ffaa0066;
    border-left: 3px solid #ffaa00;
}
.auto-card-low {
    background: linear-gradient(135deg, #001a0d, #002518);
    border: 1px solid #00ffaa55;
    border-left: 3px solid #00ffaa;
}
.auto-badge {
    font-family: 'Orbitron', monospace;
    font-size: 0.6rem;
    font-weight: 700;
    letter-spacing: 0.15em;
    padding: 0.15rem 0.55rem;
    border-radius: 2px;
    display: inline-block;
    margin-bottom: 0.5rem;
}
.badge-high   { background: #ff3d7122; color: #ff3d71; border: 1px solid #ff3d7166; }
.badge-medium { background: #ffaa0022; color: #ffaa00; border: 1px solid #ffaa0066; }
.badge-low    { background: #00ffaa22; color: #00ffaa; border: 1px solid #00ffaa66; }

.auto-title {
    font-family: 'Rajdhani', sans-serif;
    font-weight: 700;
    font-size: 1rem;
    color: #e0f4ff;
    margin-bottom: 0.4rem;
    letter-spacing: 0.04em;
}
.auto-issue {
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.7rem;
    color: #005577;
    margin-bottom: 0.5rem;
    letter-spacing: 0.08em;
}
.auto-desc {
    font-family: 'Rajdhani', sans-serif;
    font-size: 0.92rem;
    color: #6699bb;
    line-height: 1.55;
    margin-bottom: 0.5rem;
}
.auto-impact {
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.72rem;
    color: #00b4ff;
    letter-spacing: 0.04em;
}

/* ── Streamlit overrides ──────────────────────────────── */
.stDataFrame { background: #000d1a !important; border: 1px solid #00b4ff22 !important; }
.stDataFrame th { background: #001020 !important; color: #00e5ff !important; font-family: 'Orbitron', monospace !important; font-size: 0.65rem !important; }
.stDataFrame td { color: #80b4cc !important; font-family: 'Share Tech Mono', monospace !important; font-size: 0.78rem !important; }

[data-testid="stDownloadButton"] button, div.stDownloadButton button {
    background: transparent !important;
    border: 1px solid #00b4ff !important;
    color: #00e5ff !important;
    font-family: 'Orbitron', monospace !important;
    font-size: 0.7rem !important;
    letter-spacing: 0.1em !important;
    border-radius: 2px !important;
    transition: all 0.2s ease !important;
}
[data-testid="stDownloadButton"] button:hover, div.stDownloadButton button:hover {
    background: #00b4ff22 !important;
    box-shadow: 0 0 16px #00b4ff55 !important;
}

div.stAlert { background: #000d1a !important; border: 1px solid #00b4ff44 !important; color: #80d4ff !important; border-radius: 4px !important; }
div.stSpinner > div > div { border-top-color: #00e5ff !important; }

.stFileUploader { border: 1px dashed #00b4ff44 !important; border-radius: 4px !important; background: #000d1a !important; }

/* Expander */
details { background: #000d1a !important; border: 1px solid #00b4ff22 !important; border-radius: 4px !important; }
summary { color: #00b4ff !important; font-family: 'Orbitron', monospace !important; font-size: 0.72rem !important; letter-spacing: 0.1em !important; }
</style>
""", unsafe_allow_html=True)

# ── Color palette ─────────────────────────────────────────────────────────────
_CYAN      = "#00e5ff"
_BLUE      = "#00b4ff"
_DARK_BLUE = "#005577"
_GREEN     = "#00ffaa"
_RED       = "#ff3d71"
_YELLOW    = "#ffaa00"
_PURPLE    = "#7b61ff"
_DARK_BG   = "#000d1a"

_CHART_PAPER = "rgba(0,0,0,0)"
_CHART_PLOT  = "rgba(0,0,0,0)"
_CHART_FONT  = dict(family="Share Tech Mono, monospace", color="#80c4dd", size=11)
_CHART_GRID  = "rgba(0,180,255,0.08)"
_CHART_MARGIN = dict(t=30, b=30, l=10, r=10)

_ISSUE_COLORS = [_CYAN, _BLUE, _GREEN, _YELLOW, _RED, _PURPLE, "#0055ff", "#ff6600"]
_SENTIMENT_COLORS = {"Positive": _GREEN, "Neutral": _BLUE, "Negative": _RED}


# ── Session-cached pipeline ───────────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def _run_pipeline(csv_bytes: bytes):
    raw_df = pd.read_csv(io.BytesIO(csv_bytes))
    analyser = SentimentAnalyser()
    df = analyser.analyse_dataframe(raw_df)
    engine = InsightsEngine()
    df = engine.extract_issues(df)
    kpis = engine.compute_kpis(df)
    breakdown = engine.issue_breakdown(df)
    auto_engine = AutomationEngine()
    suggestions = auto_engine.generate(breakdown, kpis)
    return df, kpis, breakdown, suggestions


def _load_default_csv() -> bytes:
    return _DATA_PATH.read_bytes()


# ── Charts ────────────────────────────────────────────────────────────────────
def _sentiment_chart(kpis) -> go.Figure:
    dist = kpis.sentiment_distribution
    labels = ["Positive", "Neutral", "Negative"]
    values = [dist.get(l, 0.0) for l in labels]
    colors = [_SENTIMENT_COLORS[l] for l in labels]

    fig = go.Figure(go.Bar(
        x=values, y=labels, orientation="h",
        marker=dict(
            color=colors,
            line=dict(color="#000d1a", width=1),
        ),
        text=[f" {v}%" for v in values],
        textposition="outside",
        textfont=dict(color="#a0d4ff", size=13, family="Share Tech Mono, monospace"),
    ))
    fig.update_layout(
        paper_bgcolor=_CHART_PAPER, plot_bgcolor=_CHART_PLOT,
        font=_CHART_FONT, margin=_CHART_MARGIN,
        xaxis=dict(showgrid=False, showticklabels=False, range=[0, 70]),
        yaxis=dict(showgrid=False, tickfont=dict(size=12, color="#80c4dd")),
        showlegend=False, height=220,
    )
    return fig


def _issue_pie_chart(breakdown) -> go.Figure:
    top = breakdown.top_issues[:7]
    labels = [t[0] for t in top]
    values = [t[1] for t in top]
    colors = _ISSUE_COLORS[:len(labels)]

    fig = go.Figure(go.Pie(
        labels=labels, values=values,
        hole=0.6,
        marker=dict(
            colors=colors,
            line=dict(color="#000d1a", width=2),
        ),
        textinfo="label+percent",
        textfont=dict(size=10.5, color="#c0e8ff", family="Rajdhani, sans-serif"),
        hovertemplate="<b>%{label}</b><br>Count: %{value}<br>Share: %{percent}<extra></extra>",
    ))
    fig.update_layout(
        paper_bgcolor=_CHART_PAPER, plot_bgcolor=_CHART_PLOT,
        font=_CHART_FONT, margin=dict(t=20, b=20, l=10, r=10),
        showlegend=False, height=340,
        annotations=[dict(
            text=f"<b style='font-family:Orbitron'>{breakdown.total_rows}</b><br>records",
            x=0.5, y=0.5, font_size=13, showarrow=False,
            font=dict(color=_CYAN, family="Orbitron, monospace"),
        )],
    )
    return fig


def _region_bar_chart(kpis) -> go.Figure:
    regions = list(kpis.region_counts.keys())
    counts  = list(kpis.region_counts.values())

    fig = go.Figure(go.Bar(
        x=regions, y=counts,
        marker=dict(
            color=counts,
            colorscale=[[0, "#001a2e"], [0.5, "#004a88"], [1.0, _CYAN]],
            line=dict(color="#001a2e", width=1),
        ),
        text=counts, textposition="outside",
        textfont=dict(color="#80c4dd", size=12, family="Share Tech Mono, monospace"),
    ))
    fig.update_layout(
        paper_bgcolor=_CHART_PAPER, plot_bgcolor=_CHART_PLOT,
        font=_CHART_FONT, margin=_CHART_MARGIN,
        xaxis=dict(showgrid=False, tickfont=dict(color="#80c4dd", size=12)),
        yaxis=dict(showgrid=True, gridcolor=_CHART_GRID, tickfont=dict(color="#004466", size=10)),
        showlegend=False, height=300,
    )
    return fig


# ── Sidebar ───────────────────────────────────────────────────────────────────
def _render_sidebar() -> bytes:
    with st.sidebar:
        st.markdown("## ⚡ DATA SOURCE")
        uploaded = st.file_uploader("Upload Feedback CSV", type=["csv"],
                                    help="Columns: order_id, customer_feedback, rating, delivery_time, region")
        st.markdown("---")
        st.markdown("### // SCHEMA")
        st.markdown("""
| Column | Type |
|---|---|
| `order_id` | string |
| `customer_feedback` | text |
| `rating` | 1–5 |
| `delivery_time` | int (days) |
| `issue_type` | optional |
| `region` | city |
""")
        st.markdown("---")
        st.markdown("### // STACK")
        st.markdown("""
`VADER NLP` · `Plotly` · `Jinja2` · `Pandas`
        
No API keys. No cloud. Fully offline.
""")
    return uploaded.read() if uploaded else _load_default_csv()


# ── KPI Cards ─────────────────────────────────────────────────────────────────
def _render_kpis(kpis) -> None:
    c1, c2, c3, c4, c5 = st.columns(5)
    neg = kpis.sentiment_distribution.get("Negative", 0.0)
    pos = kpis.sentiment_distribution.get("Positive", 0.0)

    cards = [
        (c1, "CSAT SCORE",    f"{kpis.csat_score:.1f}/5", kpis.csat_label(),         "neutral"),
        (c2, "NPS SCORE",     str(kpis.nps_score),         "Net Promoter",            "negative" if kpis.nps_score < 0 else "positive"),
        (c3, "% POSITIVE",    f"{pos}%",                   "Sentiment",               "positive"),
        (c4, "% NEGATIVE",    f"{neg}%",                   "Sentiment",               "negative"),
        (c5, "TOTAL RECORDS", str(kpis.total_records),     "Analysed",                "neutral"),
    ]

    for col, label, value, sub, cls in cards:
        with col:
            st.markdown(
                f"""<div class="kpi-card {cls}">
                    <div class="kpi-label">// {label}</div>
                    <div class="kpi-value">{value}</div>
                    <div class="kpi-sub">{sub}</div>
                </div>""",
                unsafe_allow_html=True,
            )


# ── Automation Panel ──────────────────────────────────────────────────────────
def _render_automation(suggestions: list) -> None:
    st.markdown('<div class="cyber-section">⚡ Automation Opportunities</div>', unsafe_allow_html=True)

    if not suggestions:
        st.markdown(
            '<div class="auto-card auto-card-low"><div class="auto-title">✅ All metrics within healthy thresholds</div>'
            '<div class="auto-desc">No automation triggers required at this time. Continue routine monitoring.</div></div>',
            unsafe_allow_html=True,
        )
        return

    for s in suggestions:
        cls = f"auto-card-{s.priority.lower()}"
        badge_cls = f"badge-{s.priority.lower()}"
        st.markdown(
            f"""<div class="auto-card {cls}">
                <span class="auto-badge {badge_cls}">▲ {s.priority}</span>
                <div class="auto-title">{s.title}</div>
                <div class="auto-issue">// TRIGGER: {s.issue} @ {s.trigger_value}%  |  THRESHOLD: {s.threshold}%</div>
                <div class="auto-desc">{s.description}</div>
                <div class="auto-impact">→ {s.estimated_impact}</div>
            </div>""",
            unsafe_allow_html=True,
        )


# ── Main ──────────────────────────────────────────────────────────────────────
def main() -> None:
    # ── Header ────────────────────────────────────────────────────────────────
    st.markdown(
        '<div class="cyber-header">⚡ CUSTOMER PULSE INTEL</div>'
        '<div class="cyber-subtitle">> AI-Powered Feedback Analysis & Process Intelligence for D2C Operations_</div>',
        unsafe_allow_html=True,
    )
    st.markdown('<hr class="cyber-line">', unsafe_allow_html=True)

    # ── Sidebar ───────────────────────────────────────────────────────────────
    csv_bytes = _render_sidebar()

    # ── Pipeline ──────────────────────────────────────────────────────────────
    with st.spinner("INITIALISING ANALYSIS PIPELINE..."):
        try:
            enriched_df, kpis, breakdown, suggestions = _run_pipeline(csv_bytes)
        except Exception as exc:
            st.error(f"PIPELINE ERROR: {exc}")
            st.stop()

    st.success(f"SYSTEM ONLINE — {kpis.total_records} feedback records processed successfully.", icon="⚡")

    # ── KPIs ──────────────────────────────────────────────────────────────────
    st.markdown('<div class="cyber-section">// Key Performance Indicators</div>', unsafe_allow_html=True)
    _render_kpis(kpis)
    st.markdown('<hr class="cyber-line">', unsafe_allow_html=True)

    # ── Charts row ────────────────────────────────────────────────────────────
    col_l, col_r = st.columns([1, 1], gap="large")
    with col_l:
        st.markdown('<div class="cyber-section">// Sentiment Distribution</div>', unsafe_allow_html=True)
        st.plotly_chart(_sentiment_chart(kpis), use_container_width=True, config={"displayModeBar": False})
    with col_r:
        st.markdown('<div class="cyber-section">// Issue Breakdown</div>', unsafe_allow_html=True)
        st.plotly_chart(_issue_pie_chart(breakdown), use_container_width=True, config={"displayModeBar": False})

    st.markdown('<hr class="cyber-line">', unsafe_allow_html=True)

    # ── Region chart ──────────────────────────────────────────────────────────
    st.markdown('<div class="cyber-section">// Region-wise Complaint Volume</div>', unsafe_allow_html=True)
    st.plotly_chart(_region_bar_chart(kpis), use_container_width=True, config={"displayModeBar": False})
    st.markdown('<hr class="cyber-line">', unsafe_allow_html=True)

    # ── Issue table ───────────────────────────────────────────────────────────
    st.markdown('<div class="cyber-section">// Issue Frequency Table</div>', unsafe_allow_html=True)
    table_rows = [
        {"#": i + 1, "Issue Category": issue, "Count": count, "Share": f"{pct}%"}
        for i, (issue, count, pct) in enumerate(breakdown.top_issues)
    ]
    st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)
    st.markdown('<hr class="cyber-line">', unsafe_allow_html=True)

    # ── Pulse Report ──────────────────────────────────────────────────────────
    st.markdown('<div class="cyber-section">// Weekly Pulse Report</div>', unsafe_allow_html=True)
    report_gen = ReportGenerator()
    report = report_gen.build(kpis, breakdown)
    st.markdown(f'<div class="report-block">{report.text}</div>', unsafe_allow_html=True)
    st.download_button(
        label="⬇ EXPORT REPORT (.txt)",
        data=report.text,
        file_name=f"pulse_report_{report.generated_date}.txt",
        mime="text/plain",
        use_container_width=True,
    )
    st.markdown('<hr class="cyber-line">', unsafe_allow_html=True)

    # ── Automation ────────────────────────────────────────────────────────────
    _render_automation(suggestions)
    st.markdown('<hr class="cyber-line">', unsafe_allow_html=True)

    # ── Raw data explorer ─────────────────────────────────────────────────────
    with st.expander("// RAW DATA EXPLORER"):
        display_cols = [c for c in [
            "order_id", "customer_feedback", "rating", "delivery_time",
            "region", "sentiment_label", "sentiment_score", "detected_issue",
        ] if c in enriched_df.columns]
        st.dataframe(enriched_df[display_cols], use_container_width=True, height=380)
        st.download_button(
            label="⬇ EXPORT ENRICHED CSV",
            data=enriched_df.to_csv(index=False).encode("utf-8"),
            file_name="enriched_feedback.csv",
            mime="text/csv",
            use_container_width=True,
        )

    # ── Footer ────────────────────────────────────────────────────────────────
    st.markdown(
        """<div style="text-align:center; color:#003344; font-family:'Share Tech Mono',monospace;
                        font-size:0.7rem; letter-spacing:0.12em; margin-top:2.5rem;">
            CUSTOMER_PULSE_INTEL v1.0 &nbsp;|&nbsp; D2C OPS &nbsp;//&nbsp;
            VADER NLP &nbsp;//&nbsp; PLOTLY &nbsp;//&nbsp; STREAMLIT &nbsp;|&nbsp;
            NO PAID APIs &nbsp;·&nbsp; FULLY OFFLINE
        </div>""",
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()

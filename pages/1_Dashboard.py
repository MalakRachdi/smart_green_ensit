"""
1_Dashboard.py
Smart Green ENSIT — Main Dashboard

Drop into your pages/ folder. Reads from st.session_state.carbon_report
set by 2_Data_Entry.py, or shows live demo data if no report exists yet.
"""

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent / "modules"))

# ─────────────────────────────────────────────────────────────
# Page config
# ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Smart Green ENSIT",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────────────────
# Custom CSS — dark green industrial theme
# ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=DM+Sans:wght@300;400;600;700&display=swap');

:root {
    --green-dark:   #0d2818;
    --green-mid:    #1a4731;
    --green-accent: #2dce6c;
    --green-light:  #a8f0c0;
    --amber:        #f5a623;
    --red-soft:     #ef5350;
    --blue-soft:    #42a5f5;
    --bg:           #0a1a0f;
    --card-bg:      #0f2318;
    --border:       #1e4030;
    --text-main:    #e8f5ed;
    --text-dim:     #7aab8f;
}

html, body, [data-testid="stAppViewContainer"] {
    background-color: var(--bg) !important;
    color: var(--text-main) !important;
}

[data-testid="stSidebar"] {
    background-color: var(--green-dark) !important;
    border-right: 1px solid var(--border);
}

/* KPI cards */
.kpi-card {
    background: linear-gradient(135deg, var(--card-bg) 0%, #0d2010 100%);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.4rem 1.6rem;
    position: relative;
    overflow: hidden;
}
.kpi-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
    background: linear-gradient(90deg, var(--green-accent), transparent);
}
.kpi-label {
    font-family: 'Space Mono', monospace;
    font-size: 0.62rem;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--text-dim);
    margin-bottom: 0.5rem;
}
.kpi-value {
    font-family: 'DM Sans', sans-serif;
    font-size: 2.1rem;
    font-weight: 700;
    color: var(--green-accent);
    line-height: 1;
}
.kpi-unit {
    font-family: 'Space Mono', monospace;
    font-size: 0.7rem;
    color: var(--text-dim);
    margin-top: 0.25rem;
}
.kpi-delta {
    font-family: 'DM Sans', sans-serif;
    font-size: 0.8rem;
    margin-top: 0.5rem;
}

/* Section headers */
.section-title {
    font-family: 'Space Mono', monospace;
    font-size: 0.65rem;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    color: var(--text-dim);
    margin-bottom: 1rem;
    border-left: 3px solid var(--green-accent);
    padding-left: 0.75rem;
}

/* Scope badge */
.scope-badge {
    display: inline-block;
    padding: 0.2rem 0.6rem;
    border-radius: 4px;
    font-family: 'Space Mono', monospace;
    font-size: 0.65rem;
    letter-spacing: 0.08em;
    font-weight: 700;
}
.s1 { background: rgba(239,83,80,0.15); color: #ef5350; border: 1px solid rgba(239,83,80,0.3); }
.s2 { background: rgba(255,167,38,0.15); color: #ffa726; border: 1px solid rgba(255,167,38,0.3); }
.s3 { background: rgba(66,165,245,0.15); color: #42a5f5; border: 1px solid rgba(66,165,245,0.3); }

/* Alert banners */
.alert-red   { background: rgba(239,83,80,0.1);  border:1px solid rgba(239,83,80,0.3);  border-radius:8px; padding:0.8rem 1rem; }
.alert-green { background: rgba(45,206,108,0.1); border:1px solid rgba(45,206,108,0.3); border-radius:8px; padding:0.8rem 1rem; }

/* Hide Streamlit chrome */
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding-top: 1.5rem !important; }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# Constants & demo data
# ─────────────────────────────────────────────────────────────
ENSIT_STUDENTS   = 1200
ENSIT_SURFACE_M2 = 8500
ENSIT_LABS       = 14

DEMO = {
    "scope1": 141.52, "scope2": 305.66, "scope3": 556.39,
    "total":  1003.57,
    "per_student": 0.836, "per_lab": 71.68, "per_m2": 0.118,
    "s1_pct": 14.1, "s2_pct": 30.5, "s3_pct": 55.4,
    "year": 2024,
}

HISTORICAL = pd.DataFrame({
    "year":   [2020, 2021, 2022, 2023, 2024],
    "scope1": [119.0, 126.0, 132.5, 138.0, 141.52],
    "scope2": [268.0, 280.0, 291.0, 300.0, 305.66],
    "scope3": [492.0, 508.0, 527.0, 542.0, 556.39],
})
HISTORICAL["total"] = HISTORICAL[["scope1","scope2","scope3"]].sum(axis=1)

# ─────────────────────────────────────────────────────────────
# Load report from session or fall back to demo
# ─────────────────────────────────────────────────────────────
report = st.session_state.get("carbon_report")

if report and hasattr(report, "kpis"):
    k = report.kpis
    data = {
        "scope1": report.scope1_tco2e, "scope2": report.scope2_tco2e,
        "scope3": report.scope3_tco2e, "total":  k.total_tco2e,
        "per_student": k.per_student, "per_lab": k.per_lab, "per_m2": k.per_m2,
        "s1_pct": k.scope1_pct, "s2_pct": k.scope2_pct, "s3_pct": k.scope3_pct,
        "year": 2024,
    }
    using_demo = False
else:
    data = DEMO
    using_demo = True

# ─────────────────────────────────────────────────────────────
# Sidebar
# ─────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🌿 Smart Green ENSIT")
    st.caption("Carbon Intelligence Platform")
    st.divider()
    st.markdown(f"**Reporting year:** {data['year']}")
    st.markdown(f"**Students:** {ENSIT_STUDENTS:,}")
    st.markdown(f"**Labs:** {ENSIT_LABS}")
    st.markdown(f"**Campus area:** {ENSIT_SURFACE_M2:,} m²")
    st.divider()
    if using_demo:
        st.warning("📊 Showing demo data.\nGo to **Data Entry** to load real data.")
    else:
        st.success("✅ Live data loaded")
    st.divider()
    st.caption("Methodology: GHG Protocol · ADEME Base Carbone · STEG grid factor 0.493 kgCO₂e/kWh")

# ─────────────────────────────────────────────────────────────
# Header
# ─────────────────────────────────────────────────────────────
st.markdown("""
<div style="margin-bottom:1.5rem;">
  <div style="font-family:'Space Mono',monospace;font-size:0.6rem;letter-spacing:0.2em;
              color:#2dce6c;text-transform:uppercase;margin-bottom:0.3rem;">
    ENSIT · BILAN CARBONE {year}
  </div>
  <h1 style="font-family:'DM Sans',sans-serif;font-size:2.4rem;font-weight:700;
             color:#e8f5ed;margin:0;line-height:1.1;">
    Smart Green ENSIT
  </h1>
  <p style="font-family:'DM Sans',sans-serif;color:#7aab8f;font-size:1rem;margin-top:0.4rem;">
    Campus generates <strong style="color:#f5a623;">{total:.0f} tCO₂e</strong> per year —
    this platform is how you cut that in half.
  </p>
</div>
""".format(**data), unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# KPI Cards — 4 mandatory normalised indicators
# ─────────────────────────────────────────────────────────────
st.markdown('<div class="section-title">Indicateurs Clés de Performance</div>', unsafe_allow_html=True)

k1, k2, k3, k4 = st.columns(4)

def kpi_card(col, label, value, unit, icon, delta=None):
    delta_html = ""
    if delta:
        colour = "#ef5350" if delta.startswith("+") else "#2dce6c"
        delta_html = f'<div class="kpi-delta" style="color:{colour};">{delta} vs 2023</div>'
    col.markdown(f"""
    <div class="kpi-card">
      <div class="kpi-label">{icon} {label}</div>
      <div class="kpi-value">{value}</div>
      <div class="kpi-unit">{unit}</div>
      {delta_html}
    </div>
    """, unsafe_allow_html=True)

kpi_card(k1, "Total émissions", f"{data['total']:,.0f}", "tCO₂e / an", "📊", "+2.4%")
kpi_card(k2, "Par étudiant",    f"{data['per_student']:.3f}", "tCO₂e / étudiant", "🎓", "+1.8%")
kpi_card(k3, "Par laboratoire", f"{data['per_lab']:.1f}", "tCO₂e / labo", "🔬", "+2.0%")
kpi_card(k4, "Par m²",          f"{data['per_m2']:.4f}", "tCO₂e / m²", "🏛️", "+1.9%")

st.markdown("<br>", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# Row 2: Scope donut + Trend chart
# ─────────────────────────────────────────────────────────────
col_left, col_right = st.columns([1, 2])

# — Donut —
with col_left:
    st.markdown('<div class="section-title">Répartition par Scope</div>', unsafe_allow_html=True)

    fig_donut = go.Figure(go.Pie(
        labels=["Scope 1 — Direct", "Scope 2 — Électricité", "Scope 3 — Mobilité"],
        values=[data["scope1"], data["scope2"], data["scope3"]],
        hole=0.62,
        marker=dict(colors=["#ef5350", "#ffa726", "#42a5f5"],
                    line=dict(color="#0a1a0f", width=3)),
        textfont=dict(family="Space Mono", size=10, color="#e8f5ed"),
        textinfo="percent",
        hovertemplate="<b>%{label}</b><br>%{value:.1f} tCO₂e<br>%{percent}<extra></extra>",
    ))
    fig_donut.add_annotation(
        text=f"<b>{data['total']:,.0f}</b><br><span style='font-size:10px'>tCO₂e</span>",
        x=0.5, y=0.5, showarrow=False,
        font=dict(size=18, color="#e8f5ed", family="DM Sans"),
    )
    fig_donut.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font_color="#e8f5ed",
        showlegend=True,
        legend=dict(font=dict(family="Space Mono", size=9), orientation="v",
                    bgcolor="rgba(0,0,0,0)", x=0, y=-0.15),
        margin=dict(t=10, b=10, l=10, r=10),
        height=320,
    )
    st.plotly_chart(fig_donut, use_container_width=True, config={"displayModeBar": False})

    # Scope badges
    col_s1, col_s2, col_s3 = st.columns(3)
    col_s1.markdown(f'<div class="scope-badge s1">S1 {data["s1_pct"]}%</div>', unsafe_allow_html=True)
    col_s2.markdown(f'<div class="scope-badge s2">S2 {data["s2_pct"]}%</div>', unsafe_allow_html=True)
    col_s3.markdown(f'<div class="scope-badge s3">S3 {data["s3_pct"]}%</div>', unsafe_allow_html=True)

# — Trend chart —
with col_right:
    st.markdown('<div class="section-title">Évolution Historique (2020–2024)</div>', unsafe_allow_html=True)

    fig_trend = go.Figure()

    rgba_colors = {
    "scope1": "rgba(239,83,80,0.75)",
    "scope2": "rgba(255,167,38,0.75)",
    "scope3": "rgba(66,165,245,0.75)",
}
    names   = {"scope3": "Scope 3 — Mobilité", "scope2": "Scope 2 — Électricité", "scope1": "Scope 1 — Direct"}

    for scope in ["scope3", "scope2", "scope1"]:
        fig_trend.add_trace(go.Scatter(
            x=HISTORICAL["year"], y=HISTORICAL[scope],
            name=names[scope],
            stackgroup="one",
            mode="lines",
            line=dict(width=0.5, color=colours[scope]),
            fillcolor=rgba_colors[scope],
                      else colours[scope] + "bf",
            hovertemplate="%{y:.1f} tCO₂e<extra>" + names[scope] + "</extra>",
        ))

    # Total line
    fig_trend.add_trace(go.Scatter(
        x=HISTORICAL["year"], y=HISTORICAL["total"],
        name="Total",
        mode="lines+markers",
        line=dict(color="#2dce6c", width=2.5, dash="dot"),
        marker=dict(size=7, color="#2dce6c"),
        hovertemplate="Total: %{y:.0f} tCO₂e<extra></extra>",
    ))

    fig_trend.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(showgrid=False, color="#7aab8f", tickfont=dict(family="Space Mono", size=10)),
        yaxis=dict(showgrid=True, gridcolor="rgba(30,64,48,0.5)", color="#7aab8f",
                   tickfont=dict(family="Space Mono", size=10), title="tCO₂e"),
        legend=dict(font=dict(family="Space Mono", size=9), bgcolor="rgba(0,0,0,0)",
                    orientation="h", yanchor="bottom", y=1.02),
        font_color="#e8f5ed",
        margin=dict(t=30, b=10, l=10, r=10),
        height=320,
        hovermode="x unified",
    )
    st.plotly_chart(fig_trend, use_container_width=True, config={"displayModeBar": False})

st.markdown("<br>", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# Row 3: Scope breakdown bar + Intensity benchmarks
# ─────────────────────────────────────────────────────────────
col_bar, col_bench = st.columns([3, 2])

with col_bar:
    st.markdown('<div class="section-title">Détail par Scope — Année en Cours</div>', unsafe_allow_html=True)

    scope_df = pd.DataFrame({
        "Scope": ["Scope 1\nDirect", "Scope 2\nÉlectricité", "Scope 3\nMobilité"],
        "tCO2e": [data["scope1"], data["scope2"], data["scope3"]],
        "colour": ["#ef5350", "#ffa726", "#42a5f5"],
        "pct":   [data["s1_pct"], data["s2_pct"], data["s3_pct"]],
    })

    fig_bar = go.Figure()
    for _, row in scope_df.iterrows():
        fig_bar.add_trace(go.Bar(
            x=[row["tCO2e"]], y=[row["Scope"]],
            orientation="h",
            marker_color=row["colour"],
            marker_line_width=0,
            name=row["Scope"].replace("\n", " "),
            text=f"  {row['tCO2e']:.1f} tCO₂e  ({row['pct']}%)",
            textposition="outside",
            textfont=dict(family="Space Mono", size=10, color="#e8f5ed"),
            hovertemplate="%{x:.1f} tCO₂e<extra></extra>",
        ))

    fig_bar.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        barmode="group", showlegend=False,
        xaxis=dict(showgrid=True, gridcolor="rgba(30,64,48,0.5)",
                   color="#7aab8f", tickfont=dict(family="Space Mono", size=9),
                   title="tCO₂e"),
        yaxis=dict(showgrid=False, color="#e8f5ed",
                   tickfont=dict(family="DM Sans", size=11)),
        margin=dict(t=10, b=10, l=10, r=120),
        height=220,
    )
    st.plotly_chart(fig_bar, use_container_width=True, config={"displayModeBar": False})

with col_bench:
    st.markdown('<div class="section-title">Benchmarks d\'Intensité</div>', unsafe_allow_html=True)

    benchmarks = [
        ("tCO₂e / étudiant", data["per_student"], 0.6, 1.2, "tCO₂e"),
        ("tCO₂e / labo",     data["per_lab"],     50,  100, "tCO₂e"),
        ("tCO₂e / m²",       data["per_m2"],      0.08, 0.18, "tCO₂e"),
    ]

    for label, val, low, high, unit in benchmarks:
        # Normalise to 0–100 within range
        norm = max(0, min(100, (val - low) / (high - low) * 100))
        colour = "#2dce6c" if norm < 40 else "#ffa726" if norm < 70 else "#ef5350"
        st.markdown(f"""
        <div style="margin-bottom:1rem;">
          <div style="display:flex;justify-content:space-between;margin-bottom:0.25rem;">
            <span style="font-family:'Space Mono',monospace;font-size:0.65rem;
                         color:#7aab8f;letter-spacing:0.05em;">{label}</span>
            <span style="font-family:'DM Sans',sans-serif;font-weight:700;
                         color:{colour};font-size:0.9rem;">{val:.4g} {unit}</span>
          </div>
          <div style="background:rgba(30,64,48,0.4);border-radius:4px;height:6px;overflow:hidden;">
            <div style="width:{norm:.0f}%;height:100%;
                        background:linear-gradient(90deg,{colour},{colour}88);
                        border-radius:4px;transition:width 0.5s ease;"></div>
          </div>
          <div style="display:flex;justify-content:space-between;margin-top:0.15rem;">
            <span style="font-family:'Space Mono',monospace;font-size:0.55rem;color:#3d6b52;">{low}</span>
            <span style="font-family:'Space Mono',monospace;font-size:0.55rem;color:#3d6b52;">{high}</span>
          </div>
        </div>
        """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# Row 4: Top action recommendations
# ─────────────────────────────────────────────────────────────
st.markdown('<div class="section-title">Recommandations Prioritaires</div>', unsafe_allow_html=True)

actions = [
    ("🚌", "Programme navette campus", "Scope 3", "-195 tCO₂e/an", "200 kDT", "🟡 5 ans", "#42a5f5"),
    ("☀️", "Panneaux solaires (500 kWc)", "Scope 2", "-122 tCO₂e/an", "850 kDT", "🟡 7.5 ans", "#ffa726"),
    ("📅", "2 jours télétravail/semaine", "Scope 3", "-222 tCO₂e/an", "5 kDT", "🟢 0.3 ans", "#2dce6c"),
    ("💡", "Passage LED complet", "Scope 2", "-50 tCO₂e/an", "120 kDT", "🟢 3 ans", "#a8f0c0"),
]

cols = st.columns(4)
for col, (icon, title, scope, reduction, capex, payback, accent) in zip(cols, actions):
    scope_class = "s1" if "1" in scope else "s2" if "2" in scope else "s3"
    col.markdown(f"""
    <div class="kpi-card" style="border-top:3px solid {accent};">
      <div style="font-size:1.5rem;margin-bottom:0.5rem;">{icon}</div>
      <div style="font-family:'DM Sans',sans-serif;font-weight:600;
                  color:#e8f5ed;font-size:0.9rem;margin-bottom:0.4rem;">{title}</div>
      <div style="margin-bottom:0.5rem;"><span class="scope-badge {scope_class}">{scope}</span></div>
      <div style="font-family:'Space Mono',monospace;font-size:0.75rem;
                  color:{accent};font-weight:700;margin-bottom:0.2rem;">{reduction}</div>
      <div style="font-family:'Space Mono',monospace;font-size:0.6rem;color:#7aab8f;">
        CAPEX: {capex}<br>Retour: {payback}
      </div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# Footer status bar
# ─────────────────────────────────────────────────────────────
st.markdown("""
<div style="border-top:1px solid #1e4030;padding-top:1rem;display:flex;
            justify-content:space-between;align-items:center;">
  <span style="font-family:'Space Mono',monospace;font-size:0.6rem;color:#3d6b52;">
    SMART GREEN ENSIT · GHG PROTOCOL · ADEME BASE CARBONE · © 2024
  </span>
  <span style="font-family:'Space Mono',monospace;font-size:0.6rem;color:#3d6b52;">
    Facteur réseau STEG: 0.493 kgCO₂e/kWh · Scope 1/2/3 normalisé
  </span>
</div>
""", unsafe_allow_html=True)
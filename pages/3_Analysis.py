"""
3_AI_Simulation.py
Smart Green ENSIT — AI Forecasting & What-If Scenarios Streamlit page

Drop this file into your pages/ folder.
Reads scope data from st.session_state (set by 2_Data_Entry.py).
"""

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent / "modules"))

from ai_simulation import (
    AISimulationEngine,
    HistoricalRecord,
    PREDEFINED_SCENARIOS,
    SimulationReport,
)

st.set_page_config(page_title="AI Simulation — Smart Green ENSIT", page_icon="🤖", layout="wide")

# ─────────────────────────────────────────────────────────────
# Sidebar — configuration
# ─────────────────────────────────────────────────────────────

with st.sidebar:
    st.header("⚙️ Simulation Settings")
    horizon = st.slider("Forecast horizon (years)", 3, 10, 5)
    confidence = st.slider("Confidence band (%)", 5, 30, 15)
    st.divider()
    st.caption("💡 Forecasts use an ARIMA + LSTM ensemble model trained on your historical data.")

# ─────────────────────────────────────────────────────────────
# Header
# ─────────────────────────────────────────────────────────────

st.title("🤖 AI Simulation & Carbon Forecasting")
st.caption("ARIMA + LSTM ensemble forecasting · What-if scenario analysis · ROI indicators")

# ─────────────────────────────────────────────────────────────
# Historical data input
# ─────────────────────────────────────────────────────────────

st.subheader("📅 Historical Emissions Data")
st.info("Enter at least 3 years of past emissions data to enable AI forecasting. "
        "The more data points, the better the ARIMA and LSTM models will generalise.")

# Default mock history (pre-filled for demo)
default_rows = [
    {"Year": 2020, "Scope 1 (tCO₂e)": 130.0, "Scope 2 (tCO₂e)": 290.0, "Scope 3 (tCO₂e)": 510.0},
    {"Year": 2021, "Scope 1 (tCO₂e)": 135.0, "Scope 2 (tCO₂e)": 298.0, "Scope 3 (tCO₂e)": 525.0},
    {"Year": 2022, "Scope 1 (tCO₂e)": 138.0, "Scope 2 (tCO₂e)": 302.0, "Scope 3 (tCO₂e)": 548.0},
    {"Year": 2023, "Scope 1 (tCO₂e)": 141.5, "Scope 2 (tCO₂e)": 305.7, "Scope 3 (tCO₂e)": 556.4},
]

hist_df = st.data_editor(
    pd.DataFrame(default_rows),
    num_rows="dynamic",
    use_container_width=True,
    column_config={
        "Year": st.column_config.NumberColumn("Year", min_value=2010, max_value=2030, format="%d"),
        "Scope 1 (tCO₂e)": st.column_config.NumberColumn(min_value=0.0, format="%.1f"),
        "Scope 2 (tCO₂e)": st.column_config.NumberColumn(min_value=0.0, format="%.1f"),
        "Scope 3 (tCO₂e)": st.column_config.NumberColumn(min_value=0.0, format="%.1f"),
    },
    key="history_editor",
)

# ─────────────────────────────────────────────────────────────
# Current year values (from session or manual)
# ─────────────────────────────────────────────────────────────

st.subheader("📊 Current Year Emissions (for scenario analysis)")

report = st.session_state.get("carbon_report")
if report and hasattr(report, "kpis"):
    s1 = report.scope1_tco2e
    s2 = report.scope2_tco2e
    s3 = report.scope3_tco2e
    st.success("✅ Values loaded from your Data Entry module.")
    col1, col2, col3 = st.columns(3)
    col1.metric("Scope 1", f"{s1:.1f} tCO₂e")
    col2.metric("Scope 2", f"{s2:.1f} tCO₂e")
    col3.metric("Scope 3", f"{s3:.1f} tCO₂e")
else:
    st.warning("No data from Data Entry — using demo values. Go to **Data Entry** first, or enter manually below.")
    col1, col2, col3 = st.columns(3)
    s1 = col1.number_input("Scope 1 (tCO₂e)", value=141.5, min_value=0.0, format="%.1f")
    s2 = col2.number_input("Scope 2 (tCO₂e)", value=305.7, min_value=0.0, format="%.1f")
    s3 = col3.number_input("Scope 3 (tCO₂e)", value=556.4, min_value=0.0, format="%.1f")

total = s1 + s2 + s3

# ─────────────────────────────────────────────────────────────
# Run simulation
# ─────────────────────────────────────────────────────────────

if st.button("🚀 Run AI Simulation", type="primary", use_container_width=True):

    # Parse history
    history = []
    for _, row in hist_df.iterrows():
        try:
            history.append(HistoricalRecord(
                year=int(row["Year"]),
                scope1_tco2e=float(row["Scope 1 (tCO₂e)"]),
                scope2_tco2e=float(row["Scope 2 (tCO₂e)"]),
                scope3_tco2e=float(row["Scope 3 (tCO₂e)"]),
            ))
        except Exception:
            continue

    if len(history) < 2:
        st.error("Please enter at least 2 years of historical data.")
        st.stop()

    engine = AISimulationEngine(horizon_years=horizon, confidence_pct=confidence)

    with st.spinner("Running ARIMA + LSTM ensemble forecast…"):
        sim: SimulationReport = engine.full_simulation(
            history=history, scope1=s1, scope2=s2, scope3=s3
        )

    st.session_state["simulation_report"] = sim
    st.success("Simulation complete ✅")

# ─────────────────────────────────────────────────────────────
# Results display
# ─────────────────────────────────────────────────────────────

sim: SimulationReport | None = st.session_state.get("simulation_report")
if sim is None:
    st.info("Click **Run AI Simulation** to see results.")
    st.stop()

fc = sim.forecast
hist_years = [r["Year"] for _, r in hist_df.iterrows()]
hist_totals = [r["Scope 1 (tCO₂e)"] + r["Scope 2 (tCO₂e)"] + r["Scope 3 (tCO₂e)"] for _, r in hist_df.iterrows()]

# ── Tab layout ────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs(["📈 Forecast", "🎛️ Scenarios", "🔗 Combined Strategy", "📥 Export"])

# ─── Tab 1: Forecast ─────────────────────────────────────────
with tab1:
    st.subheader("Emission Trajectory — ARIMA + LSTM Ensemble")

    fig = go.Figure()

    # Historical
    fig.add_trace(go.Scatter(
        x=hist_years, y=hist_totals,
        name="Historical", mode="lines+markers",
        line=dict(color="#4CAF50", width=3),
        marker=dict(size=8),
    ))

    # ARIMA
    fig.add_trace(go.Scatter(
        x=fc.years, y=fc.arima_forecast,
        name="ARIMA Forecast", mode="lines+markers",
        line=dict(color="#2196F3", width=2, dash="dot"),
    ))

    # LSTM (MLP)
    fig.add_trace(go.Scatter(
        x=fc.years, y=fc.lstm_forecast,
        name="LSTM Forecast", mode="lines+markers",
        line=dict(color="#FF9800", width=2, dash="dash"),
    ))

    # Ensemble baseline
    fig.add_trace(go.Scatter(
        x=fc.years, y=fc.baseline_total,
        name="Ensemble (avg)", mode="lines",
        line=dict(color="#9C27B0", width=3),
    ))

    # Confidence band
    fig.add_trace(go.Scatter(
        x=fc.years + fc.years[::-1],
        y=fc.confidence_upper + fc.confidence_lower[::-1],
        fill="toself",
        fillcolor="rgba(33, 150, 243, 0.10)",
        line=dict(color="rgba(255,255,255,0)"),
        name=f"±{confidence}% confidence",
        showlegend=True,
    ))

    fig.update_layout(
        xaxis_title="Year",
        yaxis_title="tCO₂e",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        template="plotly_white",
        height=420,
    )
    st.plotly_chart(fig, use_container_width=True)

    # Scope breakdown forecast
    st.subheader("Scope Breakdown Forecast (Linear Trend)")
    scope_df = pd.DataFrame({
        "Year": fc.years,
        "Scope 1": [round(v, 1) for v in fc.baseline_scope1],
        "Scope 2": [round(v, 1) for v in fc.baseline_scope2],
        "Scope 3": [round(v, 1) for v in fc.baseline_scope3],
    })
    fig2 = px.bar(scope_df, x="Year", y=["Scope 1", "Scope 2", "Scope 3"],
                  barmode="stack",
                  color_discrete_map={"Scope 1": "#EF5350", "Scope 2": "#FFA726", "Scope 3": "#42A5F5"},
                  labels={"value": "tCO₂e", "variable": "Scope"},
                  template="plotly_white", height=350)
    st.plotly_chart(fig2, use_container_width=True)

# ─── Tab 2: Individual Scenarios ─────────────────────────────
with tab2:
    st.subheader("🎛️ What-If Scenario Analysis")
    st.caption("Each slider shows the potential tCO₂e avoided if that measure is implemented at the displayed intensity.")

    scenario_results = sim.scenarios

    # Summary table
    table_data = []
    for r in scenario_results:
        table_data.append({
            "Scenario": r.scenario.name,
            "Avoided (tCO₂e/yr)": r.avoided_tco2e,
            "New Total (tCO₂e)": r.new_total_tco2e,
            "Reduction (%)": f"{r.reduction_pct_on_total}%",
            "CAPEX (kDT)": r.scenario.capex_estimate_kdt,
            "Payback (yr)": r.scenario.payback_years,
            "ROI": r.roi_indicator.upper(),
        })
    st.dataframe(pd.DataFrame(table_data), use_container_width=True, hide_index=True)

    st.divider()

    # Interactive sliders — custom what-if
    st.subheader("🔧 Custom Reduction Sliders")
    c1, c2, c3 = st.columns(3)
    custom_s1_pct = c1.slider("Scope 1 reduction (%)", 0, 100, 20, key="cs1")
    custom_s2_pct = c2.slider("Scope 2 reduction (%)", 0, 100, 30, key="cs2")
    custom_s3_pct = c3.slider("Scope 3 reduction (%)", 0, 100, 25, key="cs3")

    new_s1 = s1 * (1 - custom_s1_pct / 100)
    new_s2 = s2 * (1 - custom_s2_pct / 100)
    new_s3 = s3 * (1 - custom_s3_pct / 100)
    new_total = new_s1 + new_s2 + new_s3
    avoided_custom = total - new_total

    col1, col2, col3 = st.columns(3)
    col1.metric("Custom New Total", f"{new_total:.1f} tCO₂e", delta=f"-{avoided_custom:.1f}", delta_color="inverse")
    col2.metric("CO₂ Avoided", f"{avoided_custom:.1f} tCO₂e/yr")
    col3.metric("10-year cumulative", f"{avoided_custom * 10:.0f} tCO₂e")

    # Waterfall chart
    fig_wf = go.Figure(go.Waterfall(
        name="Custom scenario",
        orientation="v",
        measure=["absolute", "relative", "relative", "relative", "total"],
        x=["Baseline", "Scope 1 cut", "Scope 2 cut", "Scope 3 cut", "New Total"],
        y=[total, -(s1 - new_s1), -(s2 - new_s2), -(s3 - new_s3), 0],
        connector={"line": {"color": "rgb(63, 63, 63)"}},
        decreasing={"marker": {"color": "#4CAF50"}},
        increasing={"marker": {"color": "#EF5350"}},
        totals={"marker": {"color": "#2196F3"}},
    ))
    fig_wf.update_layout(template="plotly_white", height=350, title="Custom Reduction Waterfall")
    st.plotly_chart(fig_wf, use_container_width=True)

# ─── Tab 3: Combined Strategy ─────────────────────────────────
with tab3:
    st.subheader("🔗 Combined Strategy Builder")
    st.caption("Select multiple levers to see their combined stacked impact.")

    lever_options = {sc.lever: sc.name for sc in PREDEFINED_SCENARIOS}
    selected = st.multiselect(
        "Select levers to combine",
        options=list(lever_options.keys()),
        format_func=lambda k: lever_options[k],
        default=["solar_pv", "led_lighting", "shuttle_bus"],
    )

    if selected:
        engine2 = AISimulationEngine()
        combined = engine2.run_combined_scenario(selected, s1, s2, s3)
        r = combined

        colA, colB, colC, colD = st.columns(4)
        colA.metric("Avoided", f"{r.avoided_tco2e} tCO₂e/yr", delta=f"-{r.reduction_pct_on_total}%", delta_color="inverse")
        colB.metric("New Total", f"{r.new_total_tco2e} tCO₂e")
        colC.metric("10-yr cumulative", f"{r.cumulative_avoided_10yr} tCO₂e")
        colD.metric("Total CAPEX", f"{r.scenario.capex_estimate_kdt:.0f} kDT")

        roi_colours = {"excellent": "🟢", "good": "🟡", "moderate": "🟠", "high_cost": "🔴"}
        st.info(f"ROI indicator: {roi_colours.get(r.roi_indicator, '⚪')} **{r.roi_indicator.upper()}** "
                f"— estimated payback ~{r.scenario.payback_years:.1f} years")

        # Donut before/after
        fig_donut = go.Figure()
        fig_donut.add_trace(go.Pie(
            labels=["Remaining emissions", "Avoided"],
            values=[r.new_total_tco2e, r.avoided_tco2e],
            hole=0.55,
            marker_colors=["#42A5F5", "#4CAF50"],
        ))
        fig_donut.update_layout(template="plotly_white", height=320, title="Baseline → New Total")
        st.plotly_chart(fig_donut, use_container_width=True)
    else:
        st.info("Select at least one lever above.")

# ─── Tab 4: Export ────────────────────────────────────────────
with tab4:
    st.subheader("📥 Export Simulation Results")

    sim_dict = sim.to_dict()
    json_str = json.dumps(sim_dict, indent=2, ensure_ascii=False)
    st.download_button(
        "⬇️ Download JSON",
        data=json_str,
        file_name="smart_green_ensit_simulation.json",
        mime="application/json",
    )

    # CSV of scenario results
    csv_rows = []
    for r in sim.scenarios:
        csv_rows.append({
            "scenario": r.scenario.name,
            "avoided_tco2e": r.avoided_tco2e,
            "new_total": r.new_total_tco2e,
            "reduction_pct": r.reduction_pct_on_total,
            "capex_kdt": r.scenario.capex_estimate_kdt,
            "payback_yr": r.scenario.payback_years,
            "roi": r.roi_indicator,
        })
    csv_df = pd.DataFrame(csv_rows)
    st.download_button(
        "⬇️ Download Scenarios CSV",
        data=csv_df.to_csv(index=False),
        file_name="scenarios.csv",
        mime="text/csv",
    )

    st.divider()
    st.subheader("Raw JSON preview")
    st.json(sim_dict, expanded=False)
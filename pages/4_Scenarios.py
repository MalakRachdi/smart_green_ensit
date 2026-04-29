"""
4_Export.py
Smart Green ENSIT — Export Hub (PDF + Excel)

Drop into pages/ folder.
"""

import streamlit as st
import pandas as pd
import io
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent / "modules"))
from exporter import generate_pdf_report

st.set_page_config(page_title="Export — Smart Green ENSIT", page_icon="📥", layout="wide")

st.title("📥 Export & Rapports")
st.caption("Générez le rapport PDF officiel et exportez les données brutes en Excel.")

# ── Load data ────────────────────────────────────────────────
report  = st.session_state.get("carbon_report")
sim     = st.session_state.get("simulation_report")

if report and hasattr(report, "kpis"):
    s1, s2, s3 = report.scope1_tco2e, report.scope2_tco2e, report.scope3_tco2e
    using_demo = False
    st.success("✅ Données chargées depuis le module Data Entry.")
else:
    s1, s2, s3 = 141.52, 305.66, 556.39
    using_demo = True
    st.warning("⚠️ Données démo — allez dans **Data Entry** pour charger les données réelles.")

total = s1 + s2 + s3

# ── Config ───────────────────────────────────────────────────
st.subheader("⚙️ Paramètres du rapport")
col1, col2, col3 = st.columns(3)
year      = col1.number_input("Année de référence", value=2024, min_value=2000, max_value=2030)
students  = col2.number_input("Nombre d'étudiants", value=1200, min_value=1)
labs      = col3.number_input("Nombre de laboratoires", value=14, min_value=1)
surface   = col1.number_input("Surface campus (m²)", value=8500, min_value=1)
inst_name = col2.text_input("Nom de l'établissement", value="ENSIT")

st.divider()

# ── PDF Export ───────────────────────────────────────────────
st.subheader("📄 Rapport PDF Officiel")
st.markdown("""
Le rapport inclut:
- Résumé exécutif avec chiffre d'impact clé
- 4 indicateurs KPI normalisés (obligatoires)
- Tableau détaillé Scope 1 / 2 / 3 avec facteurs ADEME
- Note méthodologique complète (GHG Protocol + Base Carbone)
- Scénarios de réduction avec CAPEX et ROI
- Prévisions IA ARIMA + LSTM
- Recommandations court / moyen / long terme
""")

if st.button("🚀 Générer le PDF", type="primary", use_container_width=True):
    with st.spinner("Génération du rapport PDF en cours…"):
        scenario_results = sim.scenarios if sim else None
        fc_years  = sim.forecast.years          if sim else None
        fc_values = sim.forecast.baseline_total if sim else None

        pdf_bytes = generate_pdf_report(
            scope1=s1, scope2=s2, scope3=s3,
            year=int(year),
            ensit_students=int(students),
            ensit_labs=int(labs),
            ensit_surface=int(surface),
            institution_name=inst_name,
            scenario_results=scenario_results,
            forecast_years=fc_years,
            forecast_values=fc_values,
        )

    st.success("✅ Rapport généré avec succès!")
    st.download_button(
        label="⬇️ Télécharger le PDF",
        data=pdf_bytes,
        file_name=f"bilan_carbone_{inst_name}_{year}.pdf",
        mime="application/pdf",
        use_container_width=True,
    )

st.divider()

# ── Excel Export ─────────────────────────────────────────────
st.subheader("📊 Export Excel (données brutes)")

if st.button("📊 Générer l'Excel", use_container_width=True):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:

        # Sheet 1 — KPI summary
        kpi_df = pd.DataFrame([{
            "Indicateur": "Total tCO2e/an", "Valeur": round(total, 2), "Unité": "tCO2e"
        }, {
            "Indicateur": "Par étudiant", "Valeur": round(total/students, 4), "Unité": "tCO2e/étudiant"
        }, {
            "Indicateur": "Par laboratoire", "Valeur": round(total/labs, 2), "Unité": "tCO2e/labo"
        }, {
            "Indicateur": "Par m²", "Valeur": round(total/surface, 4), "Unité": "tCO2e/m²"
        }])
        kpi_df.to_excel(writer, sheet_name="KPIs", index=False)

        # Sheet 2 — Scope breakdown
        scope_df = pd.DataFrame([
            {"Scope": "Scope 1 — Direct", "tCO2e": s1, "Part (%)": round(s1/total*100, 1)},
            {"Scope": "Scope 2 — Électricité", "tCO2e": s2, "Part (%)": round(s2/total*100, 1)},
            {"Scope": "Scope 3 — Mobilité", "tCO2e": s3, "Part (%)": round(s3/total*100, 1)},
            {"Scope": "TOTAL", "tCO2e": total, "Part (%)": 100.0},
        ])
        scope_df.to_excel(writer, sheet_name="Scopes", index=False)

        # Sheet 3 — Scenarios
        if sim:
            sc_rows = []
            for r in sim.scenarios:
                sc_rows.append({
                    "Scénario": r.scenario.name,
                    "Scope affecté": r.scenario.affected_scope,
                    "Évité (tCO2e/an)": r.avoided_tco2e,
                    "Nouveau total (tCO2e)": r.new_total_tco2e,
                    "Réduction (%)": r.reduction_pct_on_total,
                    "CAPEX (kDT)": r.scenario.capex_estimate_kdt,
                    "Retour (ans)": r.scenario.payback_years,
                    "ROI": r.roi_indicator,
                })
            pd.DataFrame(sc_rows).to_excel(writer, sheet_name="Scénarios", index=False)

        # Sheet 4 — Forecast
        if sim:
            fc = sim.forecast
            fc_df = pd.DataFrame({
                "Année": fc.years,
                "ARIMA (tCO2e)": [round(v, 1) for v in fc.arima_forecast],
                "LSTM (tCO2e)":  [round(v, 1) for v in fc.lstm_forecast],
                "Ensemble (tCO2e)": [round(v, 1) for v in fc.baseline_total],
                "IC inférieur": [round(v, 1) for v in fc.confidence_lower],
                "IC supérieur": [round(v, 1) for v in fc.confidence_upper],
            })
            fc_df.to_excel(writer, sheet_name="Prévisions", index=False)

    st.download_button(
        label="⬇️ Télécharger l'Excel",
        data=buf.getvalue(),
        file_name=f"donnees_carbone_{inst_name}_{year}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )
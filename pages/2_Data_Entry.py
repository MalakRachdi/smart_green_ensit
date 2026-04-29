"""
Page 2 — Data Entry
Smart Green ENSIT · Streamlit multi-page app
"""

import streamlit as st
import pandas as pd
import io
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "modules"))

from data_collector import (
    load_file,
    parse_scope1_file, parse_scope2_file, parse_scope3_file,
    parse_scope1_manual, parse_scope2_manual, parse_scope3_manual,
    generate_scope1_template, generate_scope2_template, generate_scope3_template,
    VALID_TRANSPORT_MODES_LIST,
)
from calculator import CarbonEngine, Scope1Input, Scope2Input, Scope3Input

# ─── Page config ────────────────────────────────────────────────────────────
st.set_page_config(page_title="Saisie des données · Smart Green ENSIT",
                   page_icon="🌿", layout="wide")

# ─── Custom CSS ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
  [data-testid="stSidebar"] { background: #0f2e1e; }
  [data-testid="stSidebar"] * { color: #c8e6c0 !important; }
  .scope-header {
    background: linear-gradient(135deg, #1b4332 0%, #2d6a4f 100%);
    color: #d8f3dc; padding: 14px 20px; border-radius: 10px;
    font-size: 1.05rem; font-weight: 600; margin-bottom: 1rem;
    display: flex; align-items: center; gap: 10px;
  }
  .validation-ok   { background:#d8f3dc; border-left:4px solid #2d6a4f;
                     padding:10px 14px; border-radius:6px; color:#1b4332; }
  .validation-warn { background:#fff3cd; border-left:4px solid #f0a500;
                     padding:10px 14px; border-radius:6px; color:#7d4e00; }
  .validation-err  { background:#fde8e8; border-left:4px solid #c0392b;
                     padding:10px 14px; border-radius:6px; color:#7b241c; }
  .kpi-mini { background:#f0faf4; border:1px solid #b7e4c7;
              border-radius:8px; padding:12px 16px; text-align:center; }
  .kpi-mini .val { font-size:1.5rem; font-weight:700; color:#1b4332; }
  .kpi-mini .lbl { font-size:0.75rem; color:#52796f; margin-top:2px; }
  div[data-testid="stTabs"] button { font-size:0.9rem; }
</style>
""", unsafe_allow_html=True)

# ─── Session state init ──────────────────────────────────────────────────────
for key in ["scope1_input", "scope2_input", "scope3_input"]:
    if key not in st.session_state:
        st.session_state[key] = None

# ─── Header ─────────────────────────────────────────────────────────────────
st.title("🌿 Saisie des données")
st.caption("Renseignez les données de consommation du campus pour calculer le bilan carbone.")

progress_cols = st.columns(3)
for i, (label, key, icon) in enumerate([
    ("Scope 1 · Direct",        "scope1_input", "🔥"),
    ("Scope 2 · Énergie",       "scope2_input", "⚡"),
    ("Scope 3 · Transport",     "scope3_input", "🚗"),
]):
    with progress_cols[i]:
        filled = st.session_state[key] is not None
        color = "#2d6a4f" if filled else "#adb5bd"
        st.markdown(f"""
        <div style="border:2px solid {color};border-radius:10px;padding:10px;text-align:center">
          <div style="font-size:1.4rem">{icon}</div>
          <div style="font-size:0.8rem;font-weight:600;color:{color}">{label}</div>
          <div style="font-size:0.75rem;color:{color}">{'✓ Saisi' if filled else '○ En attente'}</div>
        </div>""", unsafe_allow_html=True)

st.divider()

# ─── Tabs ────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs([
    "🔥 Scope 1 · Émissions directes",
    "⚡ Scope 2 · Énergie importée",
    "🚗 Scope 3 · Transport domicile-campus",
    "📊 Résumé & calcul",
])

# ============================================================
# SCOPE 1
# ============================================================
with tab1:
    st.markdown('<div class="scope-header">🔥 Scope 1 — Émissions directes</div>', unsafe_allow_html=True)
    st.caption("Combustion sur site · Flotte de véhicules · Fluides frigorigènes")

    method1 = st.radio("Mode de saisie", ["📂 Import CSV/Excel", "✏️ Saisie manuelle"],
                        horizontal=True, key="method1")

    if method1 == "📂 Import CSV/Excel":
        col_dl, col_up = st.columns([1, 2])
        with col_dl:
            st.download_button("⬇️ Télécharger le modèle CSV",
                               data=generate_scope1_template(),
                               file_name="modele_scope1.csv",
                               mime="text/csv", use_container_width=True)
        with col_up:
            uploaded = st.file_uploader("Importer le fichier Scope 1",
                                        type=["csv", "xlsx"], key="up1")
        if uploaded:
            try:
                df = load_file(uploaded, uploaded.name)
                st.dataframe(df.head(5), use_container_width=True)
                s1, vr = parse_scope1_file(df)
                if vr.errors:
                    for e in vr.errors:
                        st.markdown(f'<div class="validation-err">❌ {e}</div>', unsafe_allow_html=True)
                else:
                    if vr.warnings:
                        for w in vr.warnings:
                            st.markdown(f'<div class="validation-warn">⚠️ {w}</div>', unsafe_allow_html=True)
                    st.markdown('<div class="validation-ok">✅ Fichier validé</div>', unsafe_allow_html=True)
                    st.session_state.scope1_input = s1
            except Exception as e:
                st.error(f"Erreur lors de la lecture: {e}")
    else:
        with st.expander("🔥 Combustion sur site", expanded=True):
            c1, c2, c3 = st.columns(3)
            gas_m3   = c1.number_input("Gaz naturel (m³/an)",    min_value=0.0, value=45000.0, step=100.0)
            fuel_l   = c2.number_input("Fioul (litres/an)",       min_value=0.0, value=0.0,     step=50.0)
            lpg_l    = c3.number_input("GPL (litres/an)",         min_value=0.0, value=0.0,     step=50.0)

        with st.expander("🚙 Flotte véhicules institutionnels", expanded=True):
            c1, c2 = st.columns(2)
            diesel_l  = c1.number_input("Diesel (litres/an)",  min_value=0.0, value=2800.0, step=50.0)
            petrol_l  = c2.number_input("Essence (litres/an)", min_value=0.0, value=1200.0, step=50.0)

        with st.expander("❄️ Fluides frigorigènes", expanded=False):
            c1, c2, c3 = st.columns(3)
            r410a = c1.number_input("R410A (kg/an)",  min_value=0.0, value=12.0, step=0.5)
            r22   = c2.number_input("R22 (kg/an)",    min_value=0.0, value=4.0,  step=0.5)
            r32   = c3.number_input("R32 (kg/an)",    min_value=0.0, value=0.0,  step=0.5)
            c4, c5, _ = st.columns(3)
            r134a = c4.number_input("R134a (kg/an)",  min_value=0.0, value=0.0,  step=0.5)
            r404a = c5.number_input("R404A (kg/an)",  min_value=0.0, value=0.0,  step=0.5)

        if st.button("💾 Enregistrer Scope 1", type="primary", use_container_width=True):
            form = dict(
                natural_gas_m3=gas_m3, fuel_oil_l=fuel_l, lpg_l=lpg_l,
                diesel_vehicle_l=diesel_l, petrol_vehicle_l=petrol_l,
                refrigerant_r410a_kg=r410a, refrigerant_r22_kg=r22,
                refrigerant_r32_kg=r32, refrigerant_r134a_kg=r134a, refrigerant_r404a_kg=r404a,
            )
            s1, vr = parse_scope1_manual(form)
            for w in vr.warnings:
                st.markdown(f'<div class="validation-warn">⚠️ {w}</div>', unsafe_allow_html=True)
            st.markdown('<div class="validation-ok">✅ Scope 1 enregistré</div>', unsafe_allow_html=True)
            st.session_state.scope1_input = s1

# ============================================================
# SCOPE 2
# ============================================================
with tab2:
    st.markdown('<div class="scope-header">⚡ Scope 2 — Émissions indirectes liées à l\'énergie</div>',
                unsafe_allow_html=True)
    st.caption("Électricité consommée · Facteur STEG : 0.493 kgCO₂e/kWh")

    method2 = st.radio("Mode de saisie", ["📂 Import CSV/Excel", "✏️ Saisie manuelle"],
                        horizontal=True, key="method2")

    if method2 == "📂 Import CSV/Excel":
        col_dl, col_up = st.columns([1, 2])
        with col_dl:
            st.download_button("⬇️ Télécharger le modèle CSV",
                               data=generate_scope2_template(),
                               file_name="modele_scope2.csv",
                               mime="text/csv", use_container_width=True)
        with col_up:
            uploaded2 = st.file_uploader("Importer le fichier Scope 2",
                                         type=["csv", "xlsx"], key="up2")
        if uploaded2:
            try:
                df2 = load_file(uploaded2, uploaded2.name)
                st.dataframe(df2.head(5), use_container_width=True)
                s2, vr2 = parse_scope2_file(df2)
                for e in vr2.errors:
                    st.markdown(f'<div class="validation-err">❌ {e}</div>', unsafe_allow_html=True)
                if not vr2.errors:
                    for w in vr2.warnings:
                        st.markdown(f'<div class="validation-warn">⚠️ {w}</div>', unsafe_allow_html=True)
                    st.markdown('<div class="validation-ok">✅ Fichier validé</div>', unsafe_allow_html=True)
                    st.session_state.scope2_input = s2
            except Exception as e:
                st.error(f"Erreur: {e}")
    else:
        st.subheader("Relevés de consommation annuelle")

        # Monthly bills input
        st.caption("Option A — Saisie mensuelle (les valeurs seront sommées automatiquement)")
        months = ["Jan", "Fév", "Mar", "Avr", "Mai", "Jun",
                  "Jul", "Aoû", "Sep", "Oct", "Nov", "Déc"]
        cols = st.columns(6)
        monthly_vals = []
        for i, month in enumerate(months):
            with cols[i % 6]:
                val = st.number_input(month, min_value=0.0, value=0.0, step=100.0,
                                      key=f"elec_{month}", label_visibility="visible")
                monthly_vals.append(val)

        total_elec = sum(monthly_vals)
        st.info(f"Total annuel calculé: **{total_elec:,.0f} kWh**")

        st.divider()
        st.caption("Option B — Saisie annuelle directe")
        elec_annual = st.number_input("Électricité totale annuelle (kWh)",
                                      min_value=0.0, value=620000.0, step=1000.0)
        heat_kwh = st.number_input("Chaleur réseau (kWh)", min_value=0.0, value=0.0, step=100.0)
        cold_kwh = st.number_input("Froid réseau (kWh)",  min_value=0.0, value=0.0, step=100.0)

        # Use monthly sum if filled, else annual direct
        final_elec = total_elec if total_elec > 0 else elec_annual

        if st.button("💾 Enregistrer Scope 2", type="primary", use_container_width=True):
            s2, vr2 = parse_scope2_manual(dict(
                electricity_kwh=final_elec,
                district_heat_kwh=heat_kwh,
                district_cold_kwh=cold_kwh,
            ))
            for w in vr2.warnings:
                st.markdown(f'<div class="validation-warn">⚠️ {w}</div>', unsafe_allow_html=True)
            st.markdown('<div class="validation-ok">✅ Scope 2 enregistré</div>', unsafe_allow_html=True)
            st.session_state.scope2_input = s2

# ============================================================
# SCOPE 3
# ============================================================
with tab3:
    st.markdown('<div class="scope-header">🚗 Scope 3 — Transport domicile-campus</div>',
                unsafe_allow_html=True)
    st.caption("Déplacements étudiants · enseignants · personnel administratif")

    method3 = st.radio("Mode de saisie", ["📂 Import CSV/Excel", "✏️ Saisie manuelle"],
                        horizontal=True, key="method3")

    if method3 == "📂 Import CSV/Excel":
        col_dl, col_up = st.columns([1, 2])
        with col_dl:
            st.download_button("⬇️ Télécharger le modèle CSV",
                               data=generate_scope3_template(),
                               file_name="modele_scope3.csv",
                               mime="text/csv", use_container_width=True)
        with col_up:
            uploaded3 = st.file_uploader("Importer le fichier Scope 3",
                                         type=["csv", "xlsx"], key="up3")
        if uploaded3:
            try:
                df3 = load_file(uploaded3, uploaded3.name)
                st.dataframe(df3, use_container_width=True)
                s3, vr3 = parse_scope3_file(df3)
                for e in vr3.errors:
                    st.markdown(f'<div class="validation-err">❌ {e}</div>', unsafe_allow_html=True)
                if not vr3.errors:
                    for w in vr3.warnings:
                        st.markdown(f'<div class="validation-warn">⚠️ {w}</div>', unsafe_allow_html=True)
                    st.markdown(f'<div class="validation-ok">✅ {len(s3.commute_records)} trajets importés</div>',
                                unsafe_allow_html=True)
                    st.session_state.scope3_input = s3
            except Exception as e:
                st.error(f"Erreur: {e}")
    else:
        st.subheader("Enquête mobilité")

        # Dynamic rows
        if "survey_rows" not in st.session_state:
            st.session_state.survey_rows = [
                {"transport_mode": "car_solo",   "distance_km": 8.0,  "days_per_year": 180, "num_people": 240, "person_category": "student"},
                {"transport_mode": "bus_public",  "distance_km": 15.0, "days_per_year": 180, "num_people": 450, "person_category": "student"},
                {"transport_mode": "motorcycle",  "distance_km": 6.0,  "days_per_year": 180, "num_people": 180, "person_category": "student"},
                {"transport_mode": "car_solo",    "distance_km": 18.0, "days_per_year": 200, "num_people": 100, "person_category": "teacher"},
                {"transport_mode": "car_solo",    "distance_km": 10.0, "days_per_year": 220, "num_people": 70,  "person_category": "staff"},
            ]

        header_cols = st.columns([2, 1.5, 1.5, 1.5, 2, 0.5])
        for col, label in zip(header_cols, ["Mode de transport", "Distance (km)",
                                             "Jours/an", "Nb personnes", "Catégorie", ""]):
            col.markdown(f"**{label}**")

        rows_to_delete = []
        updated_rows = []

        for i, row in enumerate(st.session_state.survey_rows):
            cols = st.columns([2, 1.5, 1.5, 1.5, 2, 0.5])
            mode = cols[0].selectbox("", VALID_TRANSPORT_MODES_LIST,
                                     index=VALID_TRANSPORT_MODES_LIST.index(row["transport_mode"])
                                     if row["transport_mode"] in VALID_TRANSPORT_MODES_LIST else 0,
                                     key=f"mode_{i}", label_visibility="collapsed")
            dist  = cols[1].number_input("", min_value=0.1, value=float(row["distance_km"]),
                                          step=0.5, key=f"dist_{i}", label_visibility="collapsed")
            days  = cols[2].number_input("", min_value=1, max_value=365,
                                          value=int(row["days_per_year"]),
                                          key=f"days_{i}", label_visibility="collapsed")
            ppl   = cols[3].number_input("", min_value=1, value=int(row["num_people"]),
                                          key=f"ppl_{i}", label_visibility="collapsed")
            cat   = cols[4].selectbox("", ["student", "teacher", "staff"],
                                       index=["student","teacher","staff"].index(row["person_category"])
                                       if row["person_category"] in ["student","teacher","staff"] else 0,
                                       key=f"cat_{i}", label_visibility="collapsed")
            if cols[5].button("✕", key=f"del_{i}"):
                rows_to_delete.append(i)
            else:
                updated_rows.append({"transport_mode": mode, "distance_km": dist,
                                     "days_per_year": days, "num_people": ppl,
                                     "person_category": cat})

        if rows_to_delete:
            st.session_state.survey_rows = [r for i, r in enumerate(st.session_state.survey_rows)
                                            if i not in rows_to_delete]
            st.rerun()

        if st.button("➕ Ajouter une ligne"):
            st.session_state.survey_rows.append(
                {"transport_mode": "car_solo", "distance_km": 5.0,
                 "days_per_year": 180, "num_people": 10, "person_category": "student"})
            st.rerun()

        if st.button("💾 Enregistrer Scope 3", type="primary", use_container_width=True):
            s3, vr3 = parse_scope3_manual(updated_rows)
            for e in vr3.errors:
                st.markdown(f'<div class="validation-err">❌ {e}</div>', unsafe_allow_html=True)
            for w in vr3.warnings:
                st.markdown(f'<div class="validation-warn">⚠️ {w}</div>', unsafe_allow_html=True)
            if vr3.valid:
                st.markdown(f'<div class="validation-ok">✅ {len(s3.commute_records)} trajets enregistrés</div>',
                            unsafe_allow_html=True)
                st.session_state.scope3_input = s3
                st.session_state.survey_rows = updated_rows

# ============================================================
# SUMMARY & CALCULATE
# ============================================================
with tab4:
    st.subheader("📊 Résumé des données saisies")

    ready = [
        st.session_state.scope1_input is not None,
        st.session_state.scope2_input is not None,
        st.session_state.scope3_input is not None,
    ]

    c1, c2, c3 = st.columns(3)
    for col, label, ok in zip([c1,c2,c3],
                               ["Scope 1","Scope 2","Scope 3"], ready):
        icon = "✅" if ok else "⏳"
        col.markdown(f"""<div class="kpi-mini">
            <div class="val">{icon}</div>
            <div class="lbl">{label}</div>
        </div>""", unsafe_allow_html=True)

    st.divider()

    if all(ready):
        if st.button("🧮 Lancer le calcul du bilan carbone", type="primary",
                     use_container_width=True):
            engine = CarbonEngine()
            report = engine.calculate(
                st.session_state.scope1_input,
                st.session_state.scope2_input,
                st.session_state.scope3_input,
            )
            st.session_state.carbon_report = report
            st.success("✅ Calcul terminé — rendez-vous sur le Dashboard !")

            k = report.kpis
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Total tCO₂e",       f"{k.total_tco2e:,.2f}")
            m2.metric("Par étudiant",       f"{k.per_student:.4f}")
            m3.metric("Par laboratoire",    f"{k.per_lab:.2f}")
            m4.metric("Par m²",             f"{k.per_m2:.5f}")

            scope_data = {
                "Scope": ["Scope 1", "Scope 2", "Scope 3"],
                "tCO₂e": [report.scope1.total_tco2e,
                           report.scope2.total_tco2e,
                           report.scope3.total_tco2e],
                "%": [k.scope1_pct, k.scope2_pct, k.scope3_pct],
            }
            st.dataframe(pd.DataFrame(scope_data), use_container_width=True, hide_index=True)

            # JSON export
            st.download_button("⬇️ Exporter les résultats (JSON)",
                               data=report.to_json(),
                               file_name="bilan_carbone_ensit.json",
                               mime="application/json")
    else:
        missing = [l for l, ok in zip(["Scope 1","Scope 2","Scope 3"], ready) if not ok]
        st.warning(f"Données manquantes: {', '.join(missing)}")
        st.info("Complétez les 3 scopes pour lancer le calcul.")
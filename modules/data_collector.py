"""
Data Collection Module — Smart Green ENSIT
Handles: CSV/Excel import, validation, manual entry parsing, survey aggregation
"""

from __future__ import annotations
import json
import io
from dataclasses import dataclass, field
from typing import Optional

import pandas as pd

from calculator import Scope1Input, Scope2Input, Scope3Input, CommuteRecord
from emission_factors import SCOPE3_TRANSPORT_FACTORS


# ---------------------------------------------------------------------------
# Validation result
# ---------------------------------------------------------------------------

@dataclass
class ValidationResult:
    valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# CSV / Excel column maps
# ---------------------------------------------------------------------------

SCOPE1_COLUMNS = {
    "natural_gas_m3":        ["natural_gas_m3", "gaz_naturel_m3", "gas_m3", "gaz (m3)"],
    "natural_gas_kwh":       ["natural_gas_kwh", "gaz_kwh", "gaz (kwh)"],
    "fuel_oil_l":            ["fuel_oil_l", "fioul_l", "fuel (l)", "fioul (l)"],
    "lpg_l":                 ["lpg_l", "gpl_l", "lpg (l)", "gpl (l)"],
    "coal_kg":               ["coal_kg", "charbon_kg", "coal (kg)"],
    "diesel_vehicle_l":      ["diesel_vehicle_l", "diesel_vehicule_l", "diesel (l)"],
    "petrol_vehicle_l":      ["petrol_vehicle_l", "essence_l", "petrol (l)", "essence (l)"],
    "refrigerant_r410a_kg":  ["refrigerant_r410a_kg", "r410a_kg", "r410a (kg)"],
    "refrigerant_r32_kg":    ["refrigerant_r32_kg",  "r32_kg"],
    "refrigerant_r22_kg":    ["refrigerant_r22_kg",  "r22_kg"],
    "refrigerant_r134a_kg":  ["refrigerant_r134a_kg","r134a_kg"],
    "refrigerant_r404a_kg":  ["refrigerant_r404a_kg","r404a_kg"],
}

SCOPE2_COLUMNS = {
    "electricity_kwh":    ["electricity_kwh", "electricite_kwh", "elec_kwh", "electricite (kwh)", "electricity (kwh)"],
    "district_heat_kwh":  ["district_heat_kwh", "chaleur_kwh", "heat (kwh)"],
    "district_cold_kwh":  ["district_cold_kwh", "froid_kwh",  "cold (kwh)"],
}

SCOPE3_COLUMNS = {
    "transport_mode":   ["transport_mode", "mode_transport", "mode", "transport"],
    "distance_km":      ["distance_km", "distance (km)", "km"],
    "days_per_year":    ["days_per_year", "jours_par_an", "jours/an", "days/year"],
    "num_people":       ["num_people", "nombre_personnes", "personnes", "people", "count"],
    "person_category":  ["person_category", "categorie", "category", "type"],
}

VALID_TRANSPORT_MODES = set(SCOPE3_TRANSPORT_FACTORS.keys())
VALID_PERSON_CATEGORIES = {"student", "teacher", "staff", "etudiant", "enseignant", "personnel"}

CATEGORY_MAP = {
    "etudiant": "student", "étudiants": "student", "etudiants": "student",
    "enseignant": "teacher", "enseignants": "teacher",
    "personnel": "staff", "administratif": "staff",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _normalise_col(name: str) -> str:
    return name.strip().lower().replace(" ", "_").replace("é", "e").replace("è", "e")


def _find_col(df_cols: list[str], aliases: list[str]) -> Optional[str]:
    normalised = {_normalise_col(c): c for c in df_cols}
    for alias in aliases:
        if _normalise_col(alias) in normalised:
            return normalised[_normalise_col(alias)]
    return None


def _safe_float(val, default=0.0) -> float:
    try:
        return float(str(val).replace(",", ".").strip())
    except (ValueError, TypeError):
        return default


def _safe_int(val, default=1) -> int:
    try:
        return int(float(str(val).strip()))
    except (ValueError, TypeError):
        return default


# ---------------------------------------------------------------------------
# File loader
# ---------------------------------------------------------------------------

def load_file(file_obj, filename: str) -> pd.DataFrame:
    """Load a CSV or Excel file into a DataFrame."""
    ext = filename.rsplit(".", 1)[-1].lower()
    if ext == "csv":
        try:
            return pd.read_csv(file_obj, sep=None, engine="python")
        except Exception:
            file_obj.seek(0)
            return pd.read_csv(file_obj, sep=";")
    elif ext in ("xlsx", "xls"):
        return pd.read_excel(file_obj)
    else:
        raise ValueError(f"Format non supporté: .{ext}. Utilisez .csv ou .xlsx")


# ---------------------------------------------------------------------------
# Scope 1 parser
# ---------------------------------------------------------------------------

def parse_scope1_file(df: pd.DataFrame) -> tuple[Scope1Input, ValidationResult]:
    result = ValidationResult(valid=True)
    kwargs = {}

    for field_name, aliases in SCOPE1_COLUMNS.items():
        col = _find_col(df.columns.tolist(), aliases)
        if col:
            val = _safe_float(df[col].iloc[0] if len(df) == 1 else df[col].sum())
            kwargs[field_name] = val
        else:
            kwargs[field_name] = 0.0

    # Warn if all zeros
    if all(v == 0.0 for v in kwargs.values()):
        result.warnings.append("Aucune donnée Scope 1 détectée. Vérifiez les noms de colonnes.")

    if kwargs.get("natural_gas_m3", 0) > 0 and kwargs.get("natural_gas_kwh", 0) > 0:
        result.warnings.append("Gaz naturel saisi en m³ ET en kWh — seul m³ sera utilisé.")
        kwargs["natural_gas_kwh"] = 0.0

    return Scope1Input(**kwargs), result


# ---------------------------------------------------------------------------
# Scope 2 parser
# ---------------------------------------------------------------------------

def parse_scope2_file(df: pd.DataFrame) -> tuple[Scope2Input, ValidationResult]:
    result = ValidationResult(valid=True)
    kwargs = {}

    for field_name, aliases in SCOPE2_COLUMNS.items():
        col = _find_col(df.columns.tolist(), aliases)
        if col:
            val = _safe_float(df[col].iloc[0] if len(df) == 1 else df[col].sum())
            kwargs[field_name] = val
        else:
            kwargs[field_name] = 0.0

    elec = kwargs.get("electricity_kwh", 0)
    if elec == 0:
        result.warnings.append("Consommation électrique introuvable. Colonne attendue: electricity_kwh")
    elif elec > 5_000_000:
        result.warnings.append(f"Consommation électrique élevée ({elec:,.0f} kWh) — vérifiez l'unité.")

    return Scope2Input(**kwargs), result


# ---------------------------------------------------------------------------
# Scope 3 parser
# ---------------------------------------------------------------------------

def parse_scope3_file(df: pd.DataFrame) -> tuple[Scope3Input, ValidationResult]:
    result = ValidationResult(valid=True)
    records = []
    row_errors = 0

    mode_col     = _find_col(df.columns.tolist(), SCOPE3_COLUMNS["transport_mode"])
    dist_col     = _find_col(df.columns.tolist(), SCOPE3_COLUMNS["distance_km"])
    days_col     = _find_col(df.columns.tolist(), SCOPE3_COLUMNS["days_per_year"])
    people_col   = _find_col(df.columns.tolist(), SCOPE3_COLUMNS["num_people"])
    cat_col      = _find_col(df.columns.tolist(), SCOPE3_COLUMNS["person_category"])

    if not mode_col:
        result.valid = False
        result.errors.append("Colonne 'transport_mode' introuvable. Requise pour le Scope 3.")
        return Scope3Input(), result

    if not dist_col:
        result.valid = False
        result.errors.append("Colonne 'distance_km' introuvable.")
        return Scope3Input(), result

    for idx, row in df.iterrows():
        mode = str(row[mode_col]).strip().lower().replace(" ", "_")
        dist = _safe_float(row.get(dist_col, 0))
        days = _safe_float(row.get(days_col, 180), 180) if days_col else 180.0
        people = _safe_int(row.get(people_col, 1)) if people_col else 1
        raw_cat = str(row.get(cat_col, "student")).strip().lower() if cat_col else "student"
        cat = CATEGORY_MAP.get(raw_cat, raw_cat if raw_cat in VALID_PERSON_CATEGORIES else "student")

        if mode not in VALID_TRANSPORT_MODES:
            result.warnings.append(f"Ligne {idx+2}: mode '{mode}' inconnu → 'car_solo' utilisé par défaut.")
            mode = "car_solo"
            row_errors += 1

        if dist <= 0:
            result.warnings.append(f"Ligne {idx+2}: distance nulle ou négative ignorée.")
            continue

        records.append(CommuteRecord(
            transport_mode=mode,
            distance_km=dist,
            days_per_year=days,
            num_people=people,
            person_category=cat,
        ))

    if not records:
        result.valid = False
        result.errors.append("Aucun trajet valide trouvé dans le fichier Scope 3.")

    if row_errors > len(df) * 0.3:
        result.warnings.append(f"{row_errors} lignes sur {len(df)} avaient des modes de transport non reconnus.")

    return Scope3Input(commute_records=records), result


# ---------------------------------------------------------------------------
# Manual entry parsers (from dict / form data)
# ---------------------------------------------------------------------------

def parse_scope1_manual(form: dict) -> tuple[Scope1Input, ValidationResult]:
    result = ValidationResult(valid=True)
    kwargs = {k: _safe_float(form.get(k, 0)) for k in [
        "natural_gas_m3", "natural_gas_kwh", "fuel_oil_l", "lpg_l", "coal_kg",
        "diesel_vehicle_l", "petrol_vehicle_l",
        "refrigerant_r410a_kg", "refrigerant_r32_kg",
        "refrigerant_r22_kg", "refrigerant_r134a_kg", "refrigerant_r404a_kg",
    ]}

    if kwargs["natural_gas_m3"] > 0 and kwargs["natural_gas_kwh"] > 0:
        result.warnings.append("Gaz naturel saisi en m³ ET en kWh — seul m³ sera utilisé.")
        kwargs["natural_gas_kwh"] = 0.0

    return Scope1Input(**kwargs), result


def parse_scope2_manual(form: dict) -> tuple[Scope2Input, ValidationResult]:
    result = ValidationResult(valid=True)
    kwargs = {k: _safe_float(form.get(k, 0)) for k in [
        "electricity_kwh", "district_heat_kwh", "district_cold_kwh"
    ]}
    if kwargs["electricity_kwh"] == 0:
        result.warnings.append("Consommation électrique = 0. Pensez à saisir vos relevés.")
    return Scope2Input(**kwargs), result


def parse_scope3_manual(survey_rows: list[dict]) -> tuple[Scope3Input, ValidationResult]:
    result = ValidationResult(valid=True)
    records = []

    for i, row in enumerate(survey_rows):
        mode = str(row.get("transport_mode", "car_solo")).strip().lower()
        if mode not in VALID_TRANSPORT_MODES:
            result.warnings.append(f"Ligne {i+1}: mode '{mode}' inconnu, 'car_solo' utilisé.")
            mode = "car_solo"

        dist = _safe_float(row.get("distance_km", 0))
        if dist <= 0:
            continue

        raw_cat = str(row.get("person_category", "student")).lower()
        cat = CATEGORY_MAP.get(raw_cat, raw_cat)

        records.append(CommuteRecord(
            transport_mode=mode,
            distance_km=dist,
            days_per_year=_safe_float(row.get("days_per_year", 180), 180),
            num_people=_safe_int(row.get("num_people", 1)),
            person_category=cat if cat in {"student", "teacher", "staff"} else "student",
        ))

    if not records:
        result.warnings.append("Aucun trajet saisi pour le Scope 3.")

    return Scope3Input(commute_records=records), result


# ---------------------------------------------------------------------------
# CSV template generators
# ---------------------------------------------------------------------------

def generate_scope1_template() -> str:
    df = pd.DataFrame([{
        "natural_gas_m3": 45000, "fuel_oil_l": 0, "lpg_l": 0, "coal_kg": 0,
        "diesel_vehicle_l": 2800, "petrol_vehicle_l": 1200,
        "refrigerant_r410a_kg": 12.0, "refrigerant_r22_kg": 4.0,
        "refrigerant_r32_kg": 0, "refrigerant_r134a_kg": 0, "refrigerant_r404a_kg": 0,
    }])
    return df.to_csv(index=False)


def generate_scope2_template() -> str:
    df = pd.DataFrame([{"electricity_kwh": 620000, "district_heat_kwh": 0, "district_cold_kwh": 0}])
    return df.to_csv(index=False)


def generate_scope3_template() -> str:
    rows = [
        {"transport_mode": "car_solo",      "distance_km": 8,  "days_per_year": 180, "num_people": 240, "person_category": "student"},
        {"transport_mode": "bus_public",     "distance_km": 15, "days_per_year": 180, "num_people": 450, "person_category": "student"},
        {"transport_mode": "motorcycle",     "distance_km": 6,  "days_per_year": 180, "num_people": 180, "person_category": "student"},
        {"transport_mode": "car_solo",       "distance_km": 18, "days_per_year": 200, "num_people": 100, "person_category": "teacher"},
        {"transport_mode": "car_solo",       "distance_km": 10, "days_per_year": 220, "num_people": 70,  "person_category": "staff"},
    ]
    return pd.DataFrame(rows).to_csv(index=False)


VALID_TRANSPORT_MODES_LIST = sorted(VALID_TRANSPORT_MODES)
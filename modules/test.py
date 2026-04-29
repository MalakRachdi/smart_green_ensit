"""
Test & demo for the Smart Green ENSIT carbon engine.
Run: python test_engine.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from calculator import (
    CarbonEngine,
    Scope1Input, Scope2Input, Scope3Input,
    CommuteRecord,
)


# ---------------------------------------------------------------------------
# Realistic ENSIT demo data
# ---------------------------------------------------------------------------

def run_demo():
    engine = CarbonEngine()

    # --- Scope 1: on-site combustion + fleet + refrigerants ---
    scope1 = Scope1Input(
        natural_gas_m3=       45_000,   # annual gas consumption
        diesel_vehicle_l=     2_800,    # institutional vehicle fleet
        petrol_vehicle_l=     1_200,
        refrigerant_r410a_kg= 12.0,     # annual recharge (leaks)
        refrigerant_r22_kg=   4.0,
    )

    # --- Scope 2: purchased electricity ---
    scope2 = Scope2Input(
        electricity_kwh=      620_000,  # annual kWh from STEG
    )

    # --- Scope 3: home→campus commutes ---
    scope3 = Scope3Input(
        commute_records=[
            # Students
            CommuteRecord("car_solo",       distance_km=8,  days_per_year=180, num_people=240,  person_category="student"),
            CommuteRecord("car_shared_2p",  distance_km=12, days_per_year=180, num_people=180,  person_category="student"),
            CommuteRecord("bus_public",     distance_km=15, days_per_year=180, num_people=450,  person_category="student"),
            CommuteRecord("motorcycle",     distance_km=6,  days_per_year=180, num_people=180,  person_category="student"),
            CommuteRecord("walking",        distance_km=1,  days_per_year=180, num_people=150,  person_category="student"),
            # Teachers
            CommuteRecord("car_solo",       distance_km=18, days_per_year=200, num_people=100,  person_category="teacher"),
            CommuteRecord("car_shared_2p",  distance_km=14, days_per_year=200, num_people=50,   person_category="teacher"),
            CommuteRecord("bus_public",     distance_km=12, days_per_year=200, num_people=30,   person_category="teacher"),
            # Staff
            CommuteRecord("car_solo",       distance_km=10, days_per_year=220, num_people=70,   person_category="staff"),
            CommuteRecord("bus_public",     distance_km=10, days_per_year=220, num_people=30,   person_category="staff"),
            CommuteRecord("motorcycle",     distance_km=5,  days_per_year=220, num_people=20,   person_category="staff"),
        ]
    )

    report = engine.calculate(scope1, scope2, scope3)
    print_report(report)
    return report


# ---------------------------------------------------------------------------
# Pretty printer
# ---------------------------------------------------------------------------

def print_report(report):
    SEP = "─" * 60

    print(f"\n{'═'*60}")
    print(f"  SMART GREEN ENSIT — BILAN CARBONE")
    print(f"{'═'*60}\n")

    # Scope 1
    s1 = report.scope1
    print(f"SCOPE 1 — Émissions directes")
    print(SEP)
    print(f"  Combustion gaz/fioul     : {s1.combustion_tco2e:>10.2f} tCO₂e")
    print(f"  Véhicules institutionnels: {s1.vehicles_tco2e:>10.2f} tCO₂e")
    print(f"  Fluides frigorigènes     : {s1.refrigerants_tco2e:>10.2f} tCO₂e")
    print(f"  {'TOTAL SCOPE 1':25}: {s1.total_tco2e:>10.2f} tCO₂e")

    # Scope 2
    s2 = report.scope2
    print(f"\nSCOPE 2 — Émissions indirectes énergie")
    print(SEP)
    print(f"  Électricité (STEG)       : {s2.electricity_tco2e:>10.2f} tCO₂e")
    print(f"  Chaleur réseau           : {s2.heating_tco2e:>10.2f} tCO₂e")
    print(f"  {'TOTAL SCOPE 2':25}: {s2.total_tco2e:>10.2f} tCO₂e")

    # Scope 3
    s3 = report.scope3
    print(f"\nSCOPE 3 — Transport domicile-campus")
    print(SEP)
    print(f"  Étudiants                : {s3.students_tco2e:>10.2f} tCO₂e")
    print(f"  Enseignants              : {s3.teachers_tco2e:>10.2f} tCO₂e")
    print(f"  Personnel administratif  : {s3.staff_tco2e:>10.2f} tCO₂e")
    print(f"  Détail par mode de transport:")
    for mode, val in s3.breakdown_by_mode.items():
        print(f"    {mode:<28}: {val:>8.2f} tCO₂e")
    print(f"  {'TOTAL SCOPE 3':25}: {s3.total_tco2e:>10.2f} tCO₂e")

    # KPIs
    k = report.kpis
    print(f"\n{'═'*60}")
    print(f"  INDICATEURS NORMALISÉS OBLIGATOIRES")
    print(f"{'═'*60}")
    print(f"  Émissions totales campus : {k.total_tco2e:>10.2f} tCO₂e")
    print(f"  Par étudiant             : {k.per_student:>10.4f} tCO₂e/étudiant")
    print(f"  Par laboratoire          : {k.per_lab:>10.4f} tCO₂e/labo")
    print(f"  Par m²                   : {k.per_m2:>10.6f} tCO₂e/m²")
    print(f"\n  Répartition:")
    print(f"  Scope 1  {k.scope1_pct:>6.1f}%  {'█' * int(k.scope1_pct / 2)}")
    print(f"  Scope 2  {k.scope2_pct:>6.1f}%  {'█' * int(k.scope2_pct / 2)}")
    print(f"  Scope 3  {k.scope3_pct:>6.1f}%  {'█' * int(k.scope3_pct / 2)}")
    print(f"\n{'═'*60}\n")


# ---------------------------------------------------------------------------
# Unit tests
# ---------------------------------------------------------------------------

def run_tests():
    engine = CarbonEngine()
    print("Running unit tests...\n")

    # Test 1: Zero input → zero output
    r = engine.calculate(Scope1Input(), Scope2Input(), Scope3Input())
    assert r.kpis.total_tco2e == 0.0, "Zero input should give zero total"
    print("  ✓ Zero input → zero output")

    # Test 2: Single electricity source
    r = engine.calculate(
        Scope1Input(),
        Scope2Input(electricity_kwh=1000),
        Scope3Input()
    )
    expected = round(1000 * 0.493 / 1000, 4)
    assert r.scope2.electricity_tco2e == expected, f"Expected {expected}, got {r.scope2.electricity_tco2e}"
    print(f"  ✓ Scope 2 electricity: 1000 kWh → {expected} tCO₂e")

    # Test 3: Scope 1 natural gas
    r = engine.calculate(
        Scope1Input(natural_gas_m3=1000),
        Scope2Input(),
        Scope3Input()
    )
    expected = round(1000 * 2.202 / 1000, 4)
    assert r.scope1.combustion_tco2e == expected
    print(f"  ✓ Scope 1 natural gas: 1000 m³ → {expected} tCO₂e")

    # Test 4: Scope 3 single commuter
    r = engine.calculate(
        Scope1Input(),
        Scope2Input(),
        Scope3Input(commute_records=[
            CommuteRecord("car_solo", distance_km=10, days_per_year=200, num_people=1)
        ])
    )
    expected = round(0.193 * 10 * 2 * 200 * 1 / 1000, 4)
    assert r.scope3.total_tco2e == expected, f"Expected {expected}, got {r.scope3.total_tco2e}"
    print(f"  ✓ Scope 3 single car commute: {expected} tCO₂e")

    # Test 5: KPI percentages sum to 100
    r = engine.calculate(
        Scope1Input(natural_gas_m3=1000),
        Scope2Input(electricity_kwh=10000),
        Scope3Input(commute_records=[
            CommuteRecord("bus_public", distance_km=5, days_per_year=180, num_people=100)
        ])
    )
    total_pct = r.kpis.scope1_pct + r.kpis.scope2_pct + r.kpis.scope3_pct
    assert abs(total_pct - 100.0) < 0.5, f"Percentages should sum to ~100, got {total_pct}"
    print(f"  ✓ KPI percentages sum to ~100% ({total_pct}%)")

    print("\n  All tests passed ✓\n")


if __name__ == "__main__":
    run_tests()
    run_demo()
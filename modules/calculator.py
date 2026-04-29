"""
Carbon Emission Calculation Engine — Smart Green ENSIT
Methodology: GHG Protocol + ADEME Base Carbone
Outputs: tCO2e per scope + normalized KPIs
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional
import json

from emission_factors import SCOPE1_FACTORS, SCOPE2_FACTORS, SCOPE3_TRANSPORT_FACTORS, CAMPUS


# ---------------------------------------------------------------------------
# Input data models
# ---------------------------------------------------------------------------

@dataclass
class Scope1Input:
    """All direct emission sources controlled by the institution."""
    # On-site combustion
    natural_gas_m3:         float = 0.0   # cubic metres consumed
    natural_gas_kwh:        float = 0.0   # alternative: kWh (use one or the other)
    fuel_oil_l:             float = 0.0
    lpg_l:                  float = 0.0
    coal_kg:                float = 0.0

    # Institution vehicle fleet
    diesel_vehicle_l:       float = 0.0
    petrol_vehicle_l:       float = 0.0

    # Fugitive refrigerants (kg leaked/recharged per year)
    refrigerant_r410a_kg:   float = 0.0
    refrigerant_r32_kg:     float = 0.0
    refrigerant_r22_kg:     float = 0.0
    refrigerant_r134a_kg:   float = 0.0
    refrigerant_r404a_kg:   float = 0.0


@dataclass
class Scope2Input:
    """Indirect emissions from purchased energy."""
    electricity_kwh:        float = 0.0
    district_heat_kwh:      float = 0.0
    district_cold_kwh:      float = 0.0


@dataclass
class CommuteRecord:
    """Single person-group commute pattern."""
    transport_mode:   str           # key from SCOPE3_TRANSPORT_FACTORS
    distance_km:      float         # one-way distance
    days_per_year:    float         # commuting days per year
    num_people:       int = 1       # number of people with this pattern
    person_category:  str = "student"  # "student" | "teacher" | "staff"


@dataclass
class Scope3Input:
    """Home-to-campus transport (restricted scope as per spec)."""
    commute_records: list[CommuteRecord] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Result models
# ---------------------------------------------------------------------------

@dataclass
class Scope1Result:
    combustion_tco2e:   float
    vehicles_tco2e:     float
    refrigerants_tco2e: float
    total_tco2e:        float
    breakdown:          dict


@dataclass
class Scope2Result:
    electricity_tco2e:  float
    heating_tco2e:      float
    cooling_tco2e:      float
    total_tco2e:        float
    breakdown:          dict


@dataclass
class Scope3Result:
    students_tco2e:     float
    teachers_tco2e:     float
    staff_tco2e:        float
    total_tco2e:        float
    breakdown_by_mode:  dict


@dataclass
class KPIs:
    total_tco2e:        float
    per_student:        float
    per_person:         float
    per_lab:            float
    per_m2:             float
    scope1_pct:         float
    scope2_pct:         float
    scope3_pct:         float


@dataclass
class CarbonReport:
    scope1: Scope1Result
    scope2: Scope2Result
    scope3: Scope3Result
    kpis:   KPIs
    campus: dict

    def to_dict(self) -> dict:
        return {
            "scope1": self.scope1.__dict__,
            "scope2": self.scope2.__dict__,
            "scope3": self.scope3.__dict__,
            "kpis":   self.kpis.__dict__,
            "campus": self.campus,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Calculation engine
# ---------------------------------------------------------------------------

class CarbonEngine:
    """
    Main calculation engine.
    Usage:
        engine = CarbonEngine()
        report = engine.calculate(scope1_input, scope2_input, scope3_input)
    """

    def __init__(self, campus_config: Optional[dict] = None):
        self.campus = campus_config or CAMPUS

    # -----------------------------------------------------------------------
    # SCOPE 1
    # -----------------------------------------------------------------------

    def calc_scope1(self, data: Scope1Input) -> Scope1Result:
        ef = SCOPE1_FACTORS

        # Combustion
        combustion_kg = (
            data.natural_gas_m3      * ef["natural_gas_m3"]
            + data.natural_gas_kwh   * ef["natural_gas_kwh"]
            + data.fuel_oil_l        * ef["fuel_oil_l"]
            + data.lpg_l             * ef["lpg_l"]
            + data.coal_kg           * ef["coal_kg"]
        )

        # Vehicles
        vehicles_kg = (
            data.diesel_vehicle_l    * ef["diesel_vehicle_l"]
            + data.petrol_vehicle_l  * ef["petrol_vehicle_l"]
        )

        # Refrigerants
        refrigerants_kg = (
            data.refrigerant_r410a_kg * ef["refrigerant_r410a_kg"]
            + data.refrigerant_r32_kg  * ef["refrigerant_r32_kg"]
            + data.refrigerant_r22_kg  * ef["refrigerant_r22_kg"]
            + data.refrigerant_r134a_kg * ef["refrigerant_r134a_kg"]
            + data.refrigerant_r404a_kg * ef["refrigerant_r404a_kg"]
        )

        total_kg = combustion_kg + vehicles_kg + refrigerants_kg

        breakdown = {
            "Combustion gaz/fioul":     round(combustion_kg / 1000, 4),
            "Véhicules institutionnels": round(vehicles_kg / 1000, 4),
            "Fluides frigorigènes":      round(refrigerants_kg / 1000, 4),
        }

        return Scope1Result(
            combustion_tco2e=    round(combustion_kg / 1000, 4),
            vehicles_tco2e=      round(vehicles_kg / 1000, 4),
            refrigerants_tco2e=  round(refrigerants_kg / 1000, 4),
            total_tco2e=         round(total_kg / 1000, 4),
            breakdown=breakdown,
        )

    # -----------------------------------------------------------------------
    # SCOPE 2
    # -----------------------------------------------------------------------

    def calc_scope2(self, data: Scope2Input) -> Scope2Result:
        ef = SCOPE2_FACTORS

        elec_kg     = data.electricity_kwh   * ef["electricity_kwh"]
        heating_kg  = data.district_heat_kwh * ef["district_heat_kwh"]
        cooling_kg  = data.district_cold_kwh * ef["district_cold_kwh"]
        total_kg    = elec_kg + heating_kg + cooling_kg

        breakdown = {
            "Électricité (réseau STEG)": round(elec_kg / 1000, 4),
            "Chaleur réseau":            round(heating_kg / 1000, 4),
            "Froid réseau":              round(cooling_kg / 1000, 4),
        }

        return Scope2Result(
            electricity_tco2e=  round(elec_kg / 1000, 4),
            heating_tco2e=      round(heating_kg / 1000, 4),
            cooling_tco2e=      round(cooling_kg / 1000, 4),
            total_tco2e=        round(total_kg / 1000, 4),
            breakdown=breakdown,
        )

    # -----------------------------------------------------------------------
    # SCOPE 3
    # -----------------------------------------------------------------------

    def calc_scope3(self, data: Scope3Input) -> Scope3Result:
        ef = SCOPE3_TRANSPORT_FACTORS

        students_kg  = 0.0
        teachers_kg  = 0.0
        staff_kg     = 0.0
        by_mode: dict[str, float] = {}

        for record in data.commute_records:
            factor = ef.get(record.transport_mode, ef["car_solo"])
            # Round trip × days × people × emission factor
            kg = factor * record.distance_km * 2 * record.days_per_year * record.num_people

            # Accumulate by person category
            if record.person_category == "teacher":
                teachers_kg += kg
            elif record.person_category == "staff":
                staff_kg += kg
            else:
                students_kg += kg

            # Accumulate by transport mode
            label = record.transport_mode.replace("_", " ").title()
            by_mode[label] = by_mode.get(label, 0.0) + kg

        total_kg = students_kg + teachers_kg + staff_kg

        breakdown_by_mode = {k: round(v / 1000, 4) for k, v in by_mode.items()}

        return Scope3Result(
            students_tco2e=    round(students_kg / 1000, 4),
            teachers_tco2e=    round(teachers_kg / 1000, 4),
            staff_tco2e=       round(staff_kg / 1000, 4),
            total_tco2e=       round(total_kg / 1000, 4),
            breakdown_by_mode= breakdown_by_mode,
        )

    # -----------------------------------------------------------------------
    # KPIs — 4 mandatory normalized indicators
    # -----------------------------------------------------------------------

    def calc_kpis(self, s1: Scope1Result, s2: Scope2Result, s3: Scope3Result) -> KPIs:
        total = s1.total_tco2e + s2.total_tco2e + s3.total_tco2e

        def pct(val):
            return round(val / total * 100, 1) if total else 0.0

        return KPIs(
            total_tco2e=  round(total, 2),
            per_student=  round(total / self.campus["students"], 4),
            per_person=   round(total / self.campus["total_people"], 4),
            per_lab=      round(total / self.campus["labs"], 4),
            per_m2=       round(total / self.campus["surface_m2"], 6),
            scope1_pct=   pct(s1.total_tco2e),
            scope2_pct=   pct(s2.total_tco2e),
            scope3_pct=   pct(s3.total_tco2e),
        )

    # -----------------------------------------------------------------------
    # Main entry point
    # -----------------------------------------------------------------------

    def calculate(
        self,
        scope1: Scope1Input,
        scope2: Scope2Input,
        scope3: Scope3Input,
    ) -> CarbonReport:
        s1 = self.calc_scope1(scope1)
        s2 = self.calc_scope2(scope2)
        s3 = self.calc_scope3(scope3)
        kpis = self.calc_kpis(s1, s2, s3)

        return CarbonReport(
            scope1=s1,
            scope2=s2,
            scope3=s3,
            kpis=kpis,
            campus=self.campus,
        )
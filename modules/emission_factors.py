"""
Emission Factors — Smart Green ENSIT
Source: ADEME Base Carbone + IEA (Tunisia national grid)
All factors in kgCO2e per unit unless noted.
"""

# ---------------------------------------------------------------------------
# SCOPE 1 — Direct emissions
# ---------------------------------------------------------------------------

SCOPE1_FACTORS = {
    # Combustion on-site
    "natural_gas_m3":       2.202,   # kgCO2e / m³
    "natural_gas_kwh":      0.203,   # kgCO2e / kWh (alternative unit)
    "fuel_oil_l":           2.997,   # kgCO2e / litre (fioul)
    "lpg_l":                1.887,   # kgCO2e / litre (GPL)
    "coal_kg":              2.423,   # kgCO2e / kg

    # Professional vehicle fleet (owned/leased by institution)
    "diesel_vehicle_l":     2.640,   # kgCO2e / litre
    "petrol_vehicle_l":     2.289,   # kgCO2e / litre

    # Fugitive emissions — refrigerants (GWP × mass lost)
    "refrigerant_r410a_kg": 2088.0,  # kgCO2e / kg
    "refrigerant_r32_kg":   675.0,
    "refrigerant_r22_kg":   1810.0,
    "refrigerant_r134a_kg": 1430.0,
    "refrigerant_r404a_kg": 3922.0,
}

# ---------------------------------------------------------------------------
# SCOPE 2 — Indirect energy emissions
# ---------------------------------------------------------------------------

SCOPE2_FACTORS = {
    # Tunisia national grid (STEG) — IEA 2022
    "electricity_kwh":      0.493,   # kgCO2e / kWh

    # District heating / cooling (if applicable)
    "district_heat_kwh":    0.080,
    "district_cold_kwh":    0.060,
}

# ---------------------------------------------------------------------------
# SCOPE 3 — Other indirect (restricted: home→campus transport only)
# ---------------------------------------------------------------------------

SCOPE3_TRANSPORT_FACTORS = {
    # kgCO2e / passenger-km
    "car_solo":             0.193,
    "car_shared_2p":        0.096,
    "car_shared_3p":        0.064,
    "car_shared_4p":        0.048,
    "motorcycle":           0.103,
    "scooter_electric":     0.020,
    "bus_public":           0.029,
    "bus_private_school":   0.038,
    "train":                0.009,
    "tram_metro":           0.004,
    "walking":              0.000,
    "cycling":              0.000,
    "electric_bike":        0.003,
}

# ---------------------------------------------------------------------------
# ENSIT campus constants (update with real values)
# ---------------------------------------------------------------------------

CAMPUS = {
    "students":     1200,
    "teachers":     180,
    "staff":        120,
    "total_people": 1500,
    "surface_m2":   8500,
    "labs":         14,
    "working_days": 220,   # academic year days
}
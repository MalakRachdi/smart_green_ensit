"""
test_ai_simulation.py
Run: python test_ai_simulation.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "modules"))

from ai_simulation import (
    AISimulationEngine,
    HistoricalRecord,
    PREDEFINED_SCENARIOS,
    Scenario,
)

PASS = "✅"
FAIL = "❌"
results = []

def check(name, condition, detail=""):
    status = PASS if condition else FAIL
    results.append((status, name, detail))
    print(f"{status} {name}" + (f" — {detail}" if detail else ""))

# ─── Test 1: Forecast with 4 years of data ───────────────────
history = [
    HistoricalRecord(2020, 130.0, 290.0, 510.0),
    HistoricalRecord(2021, 135.0, 298.0, 525.0),
    HistoricalRecord(2022, 138.0, 302.0, 548.0),
    HistoricalRecord(2023, 141.5, 305.7, 556.4),
]

engine = AISimulationEngine(horizon_years=5, confidence_pct=15)
fc = engine.forecast(history)

check("Forecast returns 5 future years", len(fc.years) == 5, str(fc.years))
check("ARIMA forecast is positive", all(v > 0 for v in fc.arima_forecast),
      f"min={min(fc.arima_forecast):.1f}")
check("LSTM forecast is positive", all(v > 0 for v in fc.lstm_forecast),
      f"min={min(fc.lstm_forecast):.1f}")
check("Confidence lower < upper", all(l < u for l, u in zip(fc.confidence_lower, fc.confidence_upper)))
check("Scope forecasts sum check",
      all(abs((s1 + s2 + s3) - bl) < bl * 0.5
          for s1, s2, s3, bl in zip(
              fc.baseline_scope1, fc.baseline_scope2, fc.baseline_scope3, fc.baseline_total)),
      "scope1+2+3 roughly ≈ baseline_total")

# ─── Test 2: Single scenario ─────────────────────────────────
solar = next(s for s in PREDEFINED_SCENARIOS if s.lever == "solar_pv")
result = engine.apply_scenario(solar, 141.5, 305.7, 556.4)

check("Solar scenario avoids emissions",
      result.avoided_tco2e > 0, f"{result.avoided_tco2e} tCO₂e/yr")
check("New total < baseline",
      result.new_total_tco2e < result.baseline_total_tco2e)
check("10-yr cumulative = annual × 10",
      abs(result.cumulative_avoided_10yr - result.avoided_tco2e * 10) < 0.5)

# ─── Test 3: All 7 scenarios ─────────────────────────────────
all_results = engine.run_all_scenarios(141.5, 305.7, 556.4)
check("All 7 scenarios returned", len(all_results) == 7, f"got {len(all_results)}")
check("All reductions ≥ 0", all(r.avoided_tco2e >= 0 for r in all_results))

# ─── Test 4: Combined strategy ───────────────────────────────
combined = engine.run_combined_scenario(
    ["solar_pv", "led_lighting", "shuttle_bus", "cycling"],
    141.5, 305.7, 556.4
)
check("Combined avoids more than any single",
      combined.avoided_tco2e > max(r.avoided_tco2e for r in all_results),
      f"combined={combined.avoided_tco2e:.1f}")
check("Combined ROI assigned",
      combined.roi_indicator in ("excellent", "good", "moderate", "high_cost"))

# ─── Test 5: Minimal history (2 points) ──────────────────────
short_history = [
    HistoricalRecord(2022, 130.0, 280.0, 500.0),
    HistoricalRecord(2023, 141.5, 305.7, 556.4),
]
fc2 = engine.forecast(short_history)
check("Forecast works with only 2 data points", len(fc2.years) == 5)

# ─── Test 6: Zero scope values ───────────────────────────────
r_zero = engine.apply_scenario(solar, 0, 0, 0)
check("Zero-emission campus handled safely", r_zero.avoided_tco2e == 0.0)

# ─── Test 7: Full simulation + JSON export ───────────────────
sim = engine.full_simulation(history, 141.5, 305.7, 556.4, selected_levers=["solar_pv", "remote_work"])
json_out = sim.to_json()
import json
parsed = json.loads(json_out)
check("Full simulation JSON is valid", "forecast" in parsed and "scenarios" in parsed)
check("Combined strategy in JSON", parsed.get("combined") is not None)

# ─── Summary ─────────────────────────────────────────────────
print("\n" + "─" * 50)
passed = sum(1 for s, _, _ in results if s == PASS)
total = len(results)
print(f"\n{'All' if passed == total else passed}/{total} tests passed.\n")

if passed == total:
    print("🟢 AI simulation module ready.\n")
    print("Sample output:")
    print(f"  ARIMA 5-yr forecast:  {[round(v,1) for v in fc.arima_forecast]}")
    print(f"  LSTM 5-yr forecast:   {[round(v,1) for v in fc.lstm_forecast]}")
    print(f"  Best single scenario: {max(all_results, key=lambda r: r.avoided_tco2e).scenario.name}")
    print(f"  Combined (4 levers):  {combined.avoided_tco2e:.1f} tCO₂e/yr avoided "
          f"({combined.reduction_pct_on_total:.1f}% reduction)")
else:
    print("🔴 Some tests failed — check output above.")
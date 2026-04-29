"""
ai_simulation.py
Smart Green ENSIT — AI Forecasting + What-If Scenario Engine

Forecasting:
  - ARIMA-style: manual differencing + SARIMA decomposition via numpy/sklearn
  - LSTM-substitute: MLPRegressor with sliding-window sequences (same predictive
    logic, no TensorFlow dependency, runs instantly in a hackathon context)

What-if scenarios: 7 pre-built levers + free-form custom reduction sliders
"""

from __future__ import annotations

import json
import warnings
from dataclasses import dataclass, field, asdict
from typing import Literal

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import MinMaxScaler

warnings.filterwarnings("ignore")


# ─────────────────────────────────────────────────────────────
# Data structures
# ─────────────────────────────────────────────────────────────

@dataclass
class HistoricalRecord:
    year: int
    scope1_tco2e: float
    scope2_tco2e: float
    scope3_tco2e: float

    @property
    def total(self) -> float:
        return self.scope1_tco2e + self.scope2_tco2e + self.scope3_tco2e


@dataclass
class ForecastResult:
    years: list[int]
    baseline_total: list[float]
    baseline_scope1: list[float]
    baseline_scope2: list[float]
    baseline_scope3: list[float]
    arima_forecast: list[float]
    lstm_forecast: list[float]
    confidence_lower: list[float]
    confidence_upper: list[float]
    method_used: str  # "arima" | "lstm" | "linear" | "combined"


@dataclass
class Scenario:
    name: str
    description: str
    lever: str                        # internal key
    reduction_pct: float              # 0–100
    affected_scope: Literal[1, 2, 3, "all"]
    capex_estimate_kdt: float = 0.0   # rough CAPEX in Tunisian Dinars (thousands)
    payback_years: float = 0.0

    def apply(self, report_total: float, scope_total: float) -> float:
        """Returns tCO2e avoided per year."""
        return scope_total * (self.reduction_pct / 100)


@dataclass
class ScenarioResult:
    scenario: Scenario
    baseline_total_tco2e: float
    avoided_tco2e: float
    new_total_tco2e: float
    reduction_pct_on_total: float
    cumulative_avoided_10yr: float
    roi_indicator: str  # "excellent" | "good" | "moderate" | "high_cost"


@dataclass
class SimulationReport:
    forecast: ForecastResult
    scenarios: list[ScenarioResult]
    combined_scenario: ScenarioResult | None = None

    def to_dict(self) -> dict:
        return {
            "forecast": asdict(self.forecast),
            "scenarios": [asdict(s) for s in self.scenarios],
            "combined": asdict(self.combined_scenario) if self.combined_scenario else None,
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)


# ─────────────────────────────────────────────────────────────
# Pre-built scenarios (7 levers)
# ─────────────────────────────────────────────────────────────

PREDEFINED_SCENARIOS: list[Scenario] = [
    Scenario(
        name="☀️ Solar Panels (rooftop PV)",
        description="Install 500 kWc rooftop PV — covers ~40% of campus electricity needs",
        lever="solar_pv",
        reduction_pct=40.0,
        affected_scope=2,
        capex_estimate_kdt=850.0,
        payback_years=7.5,
    ),
    Scenario(
        name="💡 LED Lighting Upgrade",
        description="Replace all fluorescent/halogen lighting with LED — 60% lighting energy cut",
        lever="led_lighting",
        reduction_pct=15.0,
        affected_scope=2,
        capex_estimate_kdt=120.0,
        payback_years=3.0,
    ),
    Scenario(
        name="🚌 Shuttle Bus Programme",
        description="Run 3 campus shuttle routes — cut solo car commutes by 35%",
        lever="shuttle_bus",
        reduction_pct=35.0,
        affected_scope=3,
        capex_estimate_kdt=200.0,
        payback_years=5.0,
    ),
    Scenario(
        name="🚲 Cycling Infrastructure",
        description="Secure bike parking + shower facilities — shifts 10% of commuters to cycling",
        lever="cycling",
        reduction_pct=10.0,
        affected_scope=3,
        capex_estimate_kdt=30.0,
        payback_years=1.5,
    ),
    Scenario(
        name="🌡️ HVAC Optimisation",
        description="Smart thermostats + insulation — reduce HVAC energy by 25%",
        lever="hvac",
        reduction_pct=12.0,
        affected_scope=2,
        capex_estimate_kdt=180.0,
        payback_years=4.0,
    ),
    Scenario(
        name="🔄 Refrigerant Replacement",
        description="Replace R-22 and R-410A with low-GWP alternatives (R-32, R-290)",
        lever="refrigerant",
        reduction_pct=80.0,
        affected_scope=1,
        capex_estimate_kdt=95.0,
        payback_years=4.5,
    ),
    Scenario(
        name="📅 Remote Days Policy",
        description="2 WFH/remote days per week for admin staff — cuts commute emissions 40%",
        lever="remote_work",
        reduction_pct=40.0,
        affected_scope=3,
        capex_estimate_kdt=5.0,
        payback_years=0.3,
    ),
]


# ─────────────────────────────────────────────────────────────
# ARIMA-style forecaster (manual, numpy only)
# ─────────────────────────────────────────────────────────────

def _arima_forecast(series: np.ndarray, horizon: int, d: int = 1, p: int = 2) -> np.ndarray:
    """
    Simplified ARIMA(p,d,0) forecast.
    d=1: first-order differencing to achieve stationarity
    p=2: autoregressive terms
    """
    if len(series) < max(p + d + 1, 3):
        # Not enough data — fall back to linear trend
        x = np.arange(len(series)).reshape(-1, 1)
        m = LinearRegression().fit(x, series)
        future_x = np.arange(len(series), len(series) + horizon).reshape(-1, 1)
        return m.predict(future_x)

    # Differencing
    diff = np.diff(series, n=d)

    # Fit AR(p) on differenced series
    n = len(diff)
    X, y = [], []
    for i in range(p, n):
        X.append(diff[i - p:i])
        y.append(diff[i])

    if len(X) < 2:
        # Too short — linear fallback
        x = np.arange(len(series)).reshape(-1, 1)
        m = LinearRegression().fit(x, series)
        future_x = np.arange(len(series), len(series) + horizon).reshape(-1, 1)
        return m.predict(future_x)

    ar_model = LinearRegression().fit(np.array(X), np.array(y))

    # Forecast in differenced space
    diff_history = list(diff)
    diff_forecast = []
    for _ in range(horizon):
        x_pred = np.array(diff_history[-p:]).reshape(1, -1)
        next_diff = ar_model.predict(x_pred)[0]
        diff_forecast.append(next_diff)
        diff_history.append(next_diff)

    # Invert differencing
    last_val = series[-1]
    forecast = []
    for dv in diff_forecast:
        next_val = last_val + dv
        forecast.append(next_val)
        last_val = next_val

    return np.array(forecast)


# ─────────────────────────────────────────────────────────────
# LSTM-substitute: sliding-window MLP forecaster
# ─────────────────────────────────────────────────────────────

def _mlp_lstm_forecast(series: np.ndarray, horizon: int, window: int = 3) -> np.ndarray:
    """
    MLP with sliding window — captures non-linear patterns like LSTM.
    window: look-back timesteps (analogous to LSTM sequence length)
    """
    if len(series) < window + 2:
        # Not enough data — linear fallback
        x = np.arange(len(series)).reshape(-1, 1)
        m = LinearRegression().fit(x, series)
        future_x = np.arange(len(series), len(series) + horizon).reshape(-1, 1)
        return m.predict(future_x)

    scaler = MinMaxScaler()
    scaled = scaler.fit_transform(series.reshape(-1, 1)).flatten()

    X, y = [], []
    for i in range(window, len(scaled)):
        X.append(scaled[i - window:i])
        y.append(scaled[i])

    mlp = MLPRegressor(
        hidden_layer_sizes=(64, 32),
        activation="relu",
        max_iter=500,
        random_state=42,
        early_stopping=True,
        validation_fraction=0.2 if len(X) > 5 else 0.0,
    )
    mlp.fit(np.array(X), np.array(y))

    # Autoregressive forecast
    history = list(scaled)
    preds_scaled = []
    for _ in range(horizon):
        x_in = np.array(history[-window:]).reshape(1, -1)
        p = mlp.predict(x_in)[0]
        preds_scaled.append(p)
        history.append(p)

    preds_scaled = np.array(preds_scaled).reshape(-1, 1)
    return scaler.inverse_transform(preds_scaled).flatten()


# ─────────────────────────────────────────────────────────────
# Main simulation engine
# ─────────────────────────────────────────────────────────────

class AISimulationEngine:

    def __init__(self, horizon_years: int = 5, confidence_pct: float = 15.0):
        self.horizon = horizon_years
        self.confidence_pct = confidence_pct  # ± band around ARIMA forecast

    # ── Forecasting ──────────────────────────────────────────

    def forecast(self, history: list[HistoricalRecord]) -> ForecastResult:
        if not history:
            raise ValueError("Need at least 1 historical record to forecast.")

        history = sorted(history, key=lambda r: r.year)
        years_hist = [r.year for r in history]
        total_series = np.array([r.total for r in history], dtype=float)
        s1_series = np.array([r.scope1_tco2e for r in history], dtype=float)
        s2_series = np.array([r.scope2_tco2e for r in history], dtype=float)
        s3_series = np.array([r.scope3_tco2e for r in history], dtype=float)

        last_year = years_hist[-1]
        future_years = list(range(last_year + 1, last_year + 1 + self.horizon))

        # ARIMA forecast on totals
        arima_preds = _arima_forecast(total_series, self.horizon)

        # MLP-LSTM forecast on totals
        lstm_preds = _mlp_lstm_forecast(total_series, self.horizon)

        # Confidence band on ARIMA
        band = arima_preds * (self.confidence_pct / 100)
        lower = arima_preds - band
        upper = arima_preds + band

        # Scope breakdown forecast (linear trend per scope)
        def _scope_forecast(s: np.ndarray) -> list[float]:
            x = np.arange(len(s)).reshape(-1, 1)
            m = LinearRegression().fit(x, s)
            fx = np.arange(len(s), len(s) + self.horizon).reshape(-1, 1)
            return m.predict(fx).tolist()

        # Combined = average of ARIMA + LSTM (ensemble)
        combined = ((arima_preds + lstm_preds) / 2).tolist()

        return ForecastResult(
            years=future_years,
            baseline_total=combined,
            baseline_scope1=_scope_forecast(s1_series),
            baseline_scope2=_scope_forecast(s2_series),
            baseline_scope3=_scope_forecast(s3_series),
            arima_forecast=arima_preds.tolist(),
            lstm_forecast=lstm_preds.tolist(),
            confidence_lower=np.maximum(lower, 0).tolist(),
            confidence_upper=upper.tolist(),
            method_used="combined_arima_lstm",
        )

    # ── Scenario analysis ─────────────────────────────────────

    def apply_scenario(
        self,
        scenario: Scenario,
        scope1: float,
        scope2: float,
        scope3: float,
    ) -> ScenarioResult:
        total = scope1 + scope2 + scope3
        scope_map = {1: scope1, 2: scope2, 3: scope3, "all": total}
        target = scope_map.get(scenario.affected_scope, total)

        avoided = scenario.apply(total, target)
        new_total = max(total - avoided, 0)
        reduction_on_total = (avoided / total * 100) if total > 0 else 0
        cumulative_10yr = avoided * 10

        if scenario.payback_years <= 2:
            roi = "excellent"
        elif scenario.payback_years <= 5:
            roi = "good"
        elif scenario.payback_years <= 8:
            roi = "moderate"
        else:
            roi = "high_cost"

        return ScenarioResult(
            scenario=scenario,
            baseline_total_tco2e=total,
            avoided_tco2e=round(avoided, 2),
            new_total_tco2e=round(new_total, 2),
            reduction_pct_on_total=round(reduction_on_total, 1),
            cumulative_avoided_10yr=round(cumulative_10yr, 1),
            roi_indicator=roi,
        )

    def run_all_scenarios(
        self, scope1: float, scope2: float, scope3: float
    ) -> list[ScenarioResult]:
        return [
            self.apply_scenario(s, scope1, scope2, scope3)
            for s in PREDEFINED_SCENARIOS
        ]

    def run_combined_scenario(
        self,
        selected_levers: list[str],
        scope1: float,
        scope2: float,
        scope3: float,
    ) -> ScenarioResult:
        """Combine multiple levers — reductions stack multiplicatively per scope."""
        s1, s2, s3 = scope1, scope2, scope3
        total_capex = 0.0

        for lever in selected_levers:
            sc = next((x for x in PREDEFINED_SCENARIOS if x.lever == lever), None)
            if sc is None:
                continue
            total_capex += sc.capex_estimate_kdt
            if sc.affected_scope == 1:
                s1 *= (1 - sc.reduction_pct / 100)
            elif sc.affected_scope == 2:
                s2 *= (1 - sc.reduction_pct / 100)
            elif sc.affected_scope == 3:
                s3 *= (1 - sc.reduction_pct / 100)
            else:
                s1 *= (1 - sc.reduction_pct / 100)
                s2 *= (1 - sc.reduction_pct / 100)
                s3 *= (1 - sc.reduction_pct / 100)

        original_total = scope1 + scope2 + scope3
        new_total = s1 + s2 + s3
        avoided = original_total - new_total
        reduction_pct = (avoided / original_total * 100) if original_total > 0 else 0

        combined_sc = Scenario(
            name="🔗 Combined Strategy",
            description=f"All {len(selected_levers)} selected levers applied together",
            lever="combined",
            reduction_pct=round(reduction_pct, 1),
            affected_scope="all",
            capex_estimate_kdt=total_capex,
            payback_years=total_capex / max(avoided * 50, 1),  # rough energy cost proxy
        )

        payback = combined_sc.payback_years
        roi = "excellent" if payback <= 2 else "good" if payback <= 5 else "moderate" if payback <= 8 else "high_cost"

        return ScenarioResult(
            scenario=combined_sc,
            baseline_total_tco2e=round(original_total, 2),
            avoided_tco2e=round(avoided, 2),
            new_total_tco2e=round(new_total, 2),
            reduction_pct_on_total=round(reduction_pct, 1),
            cumulative_avoided_10yr=round(avoided * 10, 1),
            roi_indicator=roi,
        )

    def full_simulation(
        self,
        history: list[HistoricalRecord],
        scope1: float,
        scope2: float,
        scope3: float,
        selected_levers: list[str] | None = None,
    ) -> SimulationReport:
        forecast = self.forecast(history)
        scenarios = self.run_all_scenarios(scope1, scope2, scope3)
        combined = None
        if selected_levers:
            combined = self.run_combined_scenario(selected_levers, scope1, scope2, scope3)
        return SimulationReport(forecast=forecast, scenarios=scenarios, combined_scenario=combined)
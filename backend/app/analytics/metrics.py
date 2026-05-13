from __future__ import annotations

from typing import Any

from app.simulation.state import SimulationState
from app.utils.math_utils import clamp


def compute_analytics(state: SimulationState) -> dict[str, Any]:
    fuel_eff = clamp(
        0.92
        - (100.0 - state.fuel_pct) * 0.004
        - state.turbulence * 0.12
        - max(0.0, 100.0 - state.engine_health_pct) * 0.002,
        0.15,
        1.0,
    )
    stability = clamp(
        1.0 - state.turbulence * 0.55 - (100.0 - state.engine_health_pct) * 0.003,
        0.05,
        1.0,
    )
    survival = clamp(
        0.55 * (state.fuel_pct / 100.0)
        + 0.25 * (state.engine_health_pct / 100.0)
        + 0.15 * float(state.global_weather.get("flight_safety_index", 0.5))
        + 0.05 * (state.signal_strength_pct / 100.0)
        - 0.12 * state.turbulence,
        0.0,
        1.0,
    )
    risk = "LOW"
    if survival < 0.45 or state.turbulence > 0.55:
        risk = "CRITICAL"
    elif survival < 0.62 or state.turbulence > 0.35:
        risk = "HIGH"
    elif survival < 0.78:
        risk = "ELEVATED"

    sev = "NONE"
    if state.active_emergencies:
        levels = {"critical": 3, "high": 2, "medium": 1, "low": 0}
        top = max(levels.get(e.severity, 1) for e in state.active_emergencies)
        sev = {3: "CRITICAL", 2: "HIGH", 1: "MEDIUM", 0: "LOW"}[top]

    return {
        "survival_score": round(survival * 100, 1),
        "flight_stability_score": round(stability * 100, 1),
        "risk_level": risk,
        "emergency_severity": sev,
        "fuel_efficiency_index": round(fuel_eff * 100, 1),
        "narrative": _narrative(state, survival, risk),
    }


def survival_detail(state: SimulationState) -> dict[str, Any]:
    base = compute_analytics(state)
    return {
        **base,
        "contributors": {
            "fuel": round(state.fuel_pct, 2),
            "engine_health": round(state.engine_health_pct, 2),
            "weather_safety": state.global_weather.get("flight_safety_index"),
            "link_quality": round(state.signal_strength_pct, 1),
            "turbulence_penalty": round(state.turbulence * 100, 1),
        },
    }


def _narrative(state: SimulationState, survival: float, risk: str) -> str:
    _ = survival
    if risk == "CRITICAL":
        return "Multiple stressors converging; recommend immediate contingency playbook."
    if risk == "LOW" and state.turbulence < 0.25:
        return "Nominal mission envelope; maintain surveillance on convective corridors."
    return "Elevated operational tempo; monitor fuel trend and SATCOM stability."

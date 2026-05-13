from __future__ import annotations

import math
from typing import Any

from app.simulation.state import SimulationState
from app.utils.math_utils import clamp


def _pseudo01(seed: int) -> float:
    x = math.sin(seed * 12.9898) * 43758.5453
    return x - math.floor(x)


def _tower_positions() -> list[dict[str, Any]]:
    return [
        {"id": "TWR-NORTH", "lat": 38.1, "lon": -122.5, "signal_db": -62.0},
        {"id": "TWR-EAST", "lat": 37.4, "lon": -121.6, "signal_db": -58.0},
        {"id": "TWR-SOUTH", "lat": 37.0, "lon": -122.9, "signal_db": -64.0},
    ]


def triangulation_payload(state: SimulationState) -> dict[str, Any]:
    towers = _tower_positions()
    seed = state.tick * 7919 + int(state.sim_time_s * 1000) % 9973
    noise_nm = (1.0 - state.signal_strength_pct / 100.0) * 12.0 + state.turbulence * 8.0
    est_lat = state.lat + (_pseudo01(seed) - 0.5) * 0.08 * (noise_nm / 10.0)
    est_lon = state.lon + (_pseudo01(seed + 1) - 0.5) * 0.08 * (noise_nm / 10.0)
    confidence = clamp(0.98 - noise_nm * 0.035 - state.turbulence * 0.22, 0.12, 0.98)

    readings = []
    for i, t in enumerate(towers):
        dist = _haversine_nm(state.lat, state.lon, t["lat"], t["lon"])
        est_db = float(t["signal_db"]) - dist * 0.08 + (_pseudo01(seed + 3 + i) - 0.5) * 3.0
        readings.append(
            {
                "tower_id": t["id"],
                "estimated_distance_nm": round(dist + (_pseudo01(seed + 7 + i) - 0.5) * 4.0, 2),
                "signal_db": round(est_db, 2),
            }
        )

    return {
        "estimated_lat": round(est_lat, 5),
        "estimated_lon": round(est_lon, 5),
        "confidence": round(confidence, 3),
        "towers": readings,
        "method": "weighted least-squares (SIM)",
        "last_update_ts": state.started_at + state.sim_time_s,
    }


def recovery_zone_payload(state: SimulationState) -> dict[str, Any]:
    tri = triangulation_payload(state)
    radius_nm = 6.0 + (1.0 - tri["confidence"]) * 35.0 + state.turbulence * 10.0
    return {
        "center_lat": tri["estimated_lat"],
        "center_lon": tri["estimated_lon"],
        "recovery_radius_nm": round(radius_nm, 2),
        "confidence": tri["confidence"],
        "search_grid_cells": int(24 + radius_nm * 1.5),
        "notes": "Synthetic recovery ellipse for cinematic SAR coordination.",
    }


def _haversine_nm(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 3440.065
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return r * c

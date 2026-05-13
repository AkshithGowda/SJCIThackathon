from __future__ import annotations

from typing import Any

from app.analytics.metrics import compute_analytics, survival_detail
from app.network.starlink import network_status_payload, starlink_payload
from app.network.triangulation import recovery_zone_payload, triangulation_payload
from app.simulation.state import SimulationState
from app.utils.time_utils import iso_now, utc_timestamp


def stream_payload(state: SimulationState) -> dict[str, Any]:
    analytics = compute_analytics(state)
    now = utc_timestamp()
    return {
        "type": "shadowgrid.tick",
        "ts": iso_now(),
        "replay_sequence": state.replay_sequence,
        "telemetry": {
            "aircraft": state.to_aircraft_dict(),
            "oat_c": round(state.oat_c, 1),
            "sim_time_s": round(state.sim_time_s, 2),
            "tick": state.tick,
        },
        "flight_path_tail": state.flight_path_history[-32:],
        "emergency": {
            "active": [
                {
                    "id": e.id,
                    "type": e.type.value,
                    "severity": e.severity,
                    "message": e.message,
                    "remaining_s": round(max(0.0, e.started_at + e.ttl_s - now), 1),
                }
                for e in state.active_emergencies
            ],
            "rerouting": state.rerouting,
        },
        "weather": {
            "global": state.global_weather,
            "zones": state.weather_zones,
        },
        "network": network_status_payload(state),
        "triangulation": triangulation_payload(state),
        "recovery_zone": recovery_zone_payload(state),
        "analytics": {"survival_score": analytics["survival_score"], "risk_level": analytics["risk_level"]},
        "replay_sync": {
            "sequence": state.replay_sequence,
            "sim_time_s": round(state.sim_time_s, 3),
        },
        "blackbox": {"warnings_tail": state.warning_buffer[-8:]},
    }

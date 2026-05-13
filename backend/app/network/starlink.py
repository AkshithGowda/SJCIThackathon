from __future__ import annotations

from typing import Any

from app.simulation.state import SimulationState


def starlink_payload(state: SimulationState) -> dict[str, Any]:
    return {
        "terminal_id": "SG-TERM-01",
        "state": state.starlink_state,
        "signal_strength_pct": round(state.signal_strength_pct, 1),
        "reconnect_eta_s": round(max(0.0, state.reconnect_eta_s), 1),
        "relay": state.relay_status,
        "constellation_window": "Tactical beam group 7B",
        "packet_loss_pct": round(0.4 + (100.0 - state.signal_strength_pct) * 0.06 + state.turbulence * 2.1, 2),
        "latency_ms": round(28 + (100.0 - state.signal_strength_pct) * 0.35 + state.turbulence * 40, 1),
    }


def network_status_payload(state: SimulationState) -> dict[str, Any]:
    return {
        "starlink": starlink_payload(state),
        "aircraft_comms": state.communication,
        "voice_channel": "GUARD + SATVOX-2",
        "data_channel": "LINK-16 SIMULATED",
        "encryption": "AES-256 (SIM)",
        "last_handshake_ts": state.started_at + state.sim_time_s,
    }

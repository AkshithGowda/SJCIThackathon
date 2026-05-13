from __future__ import annotations

import random
import uuid
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from app.utils.time_utils import utc_timestamp


class EmergencyType(StrEnum):
    ENGINE_FAILURE = "engine_failure"
    TURBULENCE = "turbulence"
    FUEL_LEAKAGE = "fuel_leakage"
    COMMUNICATION_LOSS = "communication_loss"
    SEVERE_WEATHER = "severe_weather"


@dataclass
class Waypoint:
    lat: float
    lon: float
    label: str = ""


def initial_route() -> list[Waypoint]:
    base_lat, base_lon = 37.62, -122.38
    return [
        Waypoint(base_lat, base_lon, "SG-ALPHA"),
        Waypoint(base_lat + 0.8, base_lon + 0.4, "SG-BRAVO"),
        Waypoint(base_lat + 1.6, base_lon + 0.2, "SG-CHARLIE"),
        Waypoint(base_lat + 2.2, base_lon - 0.5, "SG-DELTA"),
    ]


def initial_weather_zones() -> list[dict[str, Any]]:
    return [
        {
            "id": str(uuid.uuid4()),
            "name": "Cyclone MARA",
            "kind": "cyclone",
            "center_lat": 38.4,
            "center_lon": -121.2,
            "radius_nm": 85.0,
            "storm_intensity": 0.72,
            "wind_speed_kts": 94.0,
            "turbulence": 0.65,
            "visibility_nm": 2.5,
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Convective Corridor",
            "kind": "storm",
            "center_lat": 38.0,
            "center_lon": -122.0,
            "radius_nm": 45.0,
            "storm_intensity": 0.48,
            "wind_speed_kts": 52.0,
            "turbulence": 0.42,
            "visibility_nm": 6.0,
        },
    ]


@dataclass
class ActiveEmergency:
    id: str
    type: EmergencyType
    severity: str
    started_at: float
    ttl_s: float
    message: str


@dataclass
class SimulationState:
    tick: int = 0
    sim_time_s: float = 0.0
    started_at: float = field(default_factory=utc_timestamp)

    callsign: str = "Aero-Z99"
    lat: float = 37.62
    lon: float = -122.38
    alt_ft: float = 34200.0
    speed_kts: float = 482.0
    heading_deg: float = 42.0
    fuel_pct: float = 72.0
    engine_health_pct: float = 98.0
    oat_c: float = -42.0
    communication: str = "nominal"
    turbulence: float = 0.08

    route: list[Waypoint] = field(default_factory=initial_route)
    route_index: int = 0
    rerouting: bool = False
    reroute_until: float = 0.0

    weather_zones: list[dict[str, Any]] = field(default_factory=initial_weather_zones)
    global_weather: dict[str, Any] = field(
        default_factory=lambda: {
            "synopsis": "Unstable jet stream; embedded convection along route.",
            "flight_safety_index": 0.82,
            "emergency_pressure": 0.12,
        }
    )

    starlink_state: str = "connected"
    signal_strength_pct: float = 88.0
    relay_status: str = "nominal"
    reconnect_eta_s: float = 0.0

    active_emergencies: list[ActiveEmergency] = field(default_factory=list)
    warning_buffer: list[dict[str, Any]] = field(default_factory=list)

    flight_path_history: list[dict[str, Any]] = field(default_factory=list)
    replay_sequence: int = 0

    rng_seed: float = field(default_factory=lambda: random.random() * 1000)

    def to_aircraft_dict(self) -> dict[str, Any]:
        return {
            "callsign": self.callsign,
            "lat": round(self.lat, 5),
            "lon": round(self.lon, 5),
            "alt_ft": round(self.alt_ft, 1),
            "speed_kts": round(self.speed_kts, 1),
            "heading_deg": round(self.heading_deg % 360, 1),
            "fuel_pct": round(self.fuel_pct, 2),
            "engine_health_pct": round(self.engine_health_pct, 2),
            "oat_c": round(self.oat_c, 1),
            "communication": self.communication,
            "turbulence": round(self.turbulence, 3),
        }

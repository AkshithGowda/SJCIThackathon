from __future__ import annotations

import asyncio
import math
import random
import uuid

from app.core.config import settings
from app.simulation.state import (
    ActiveEmergency,
    EmergencyType,
    SimulationState,
    Waypoint,
)
from app.utils.math_utils import clamp, lerp, smooth_noise
from app.utils.time_utils import utc_timestamp


class SimulationEngine:
    """Async tick engine; mutable state guarded by asyncio.Lock."""

    def __init__(self) -> None:
        self._state = SimulationState()
        self._lock = asyncio.Lock()

    async def read_state(self) -> SimulationState:
        async with self._lock:
            return self._snapshot_unlocked()

    def _snapshot_unlocked(self) -> SimulationState:
        import copy

        s = self._state
        return SimulationState(
            tick=s.tick,
            sim_time_s=s.sim_time_s,
            started_at=s.started_at,
            callsign=s.callsign,
            lat=s.lat,
            lon=s.lon,
            alt_ft=s.alt_ft,
            speed_kts=s.speed_kts,
            heading_deg=s.heading_deg,
            fuel_pct=s.fuel_pct,
            engine_health_pct=s.engine_health_pct,
            oat_c=s.oat_c,
            communication=s.communication,
            turbulence=s.turbulence,
            route=[Waypoint(w.lat, w.lon, w.label) for w in s.route],
            route_index=s.route_index,
            rerouting=s.rerouting,
            reroute_until=s.reroute_until,
            weather_zones=copy.deepcopy(s.weather_zones),
            global_weather=copy.deepcopy(s.global_weather),
            starlink_state=s.starlink_state,
            signal_strength_pct=s.signal_strength_pct,
            relay_status=s.relay_status,
            reconnect_eta_s=s.reconnect_eta_s,
            active_emergencies=list(s.active_emergencies),
            warning_buffer=list(s.warning_buffer),
            flight_path_history=list(s.flight_path_history),
            replay_sequence=s.replay_sequence,
            rng_seed=s.rng_seed,
        )

    async def tick(self, dt: float) -> SimulationState:
        async with self._lock:
            s = self._state
            s.tick += 1
            s.sim_time_s += dt
            now = utc_timestamp()

            self._expire_emergencies(s, now)
            self._advance_aircraft(s, dt)
            self._apply_weather_influence(s, dt)
            self._update_network(s, dt)
            self._ambient_warnings(s)
            self._trim_history(s)
            return self._snapshot_unlocked()

    def _expire_emergencies(self, s: SimulationState, now: float) -> None:
        remaining: list[ActiveEmergency] = []
        for e in s.active_emergencies:
            if now < e.started_at + e.ttl_s:
                remaining.append(e)
        s.active_emergencies = remaining
        if not any(e.type == EmergencyType.COMMUNICATION_LOSS for e in s.active_emergencies):
            if s.communication == "lost" and s.starlink_state == "connected":
                s.communication = "degraded" if s.signal_strength_pct < 55 else "nominal"

    def _advance_aircraft(self, s: SimulationState, dt: float) -> None:
        t = s.sim_time_s
        n = smooth_noise(s.rng_seed, t)

        target = s.route[min(s.route_index, len(s.route) - 1)]
        bearing = self._bearing_deg(s.lat, s.lon, target.lat, target.lon)
        s.heading_deg = lerp(s.heading_deg, bearing, clamp(0.35 * dt, 0, 1))

        spd_factor = 1.0 - 0.25 * s.turbulence
        if any(e.type == EmergencyType.ENGINE_FAILURE for e in s.active_emergencies):
            spd_factor *= 0.72
        alt_wave = math.sin(t * 0.08) * 120.0 * (0.2 + s.turbulence)
        s.alt_ft = clamp(
            s.alt_ft + n * 18.0 * dt + alt_wave * dt * 0.02,
            18000.0,
            43000.0,
        )
        s.speed_kts = clamp(
            s.speed_kts + n * 6.0 * dt * spd_factor,
            220.0,
            540.0,
        )

        nm_per_s = s.speed_kts / 3600.0
        dist = nm_per_s * dt
        s.lat, s.lon = self._move_nm(s.lat, s.lon, s.heading_deg, dist)

        leak = 0.012
        if any(e.type == EmergencyType.FUEL_LEAKAGE for e in s.active_emergencies):
            leak += 0.08
        s.fuel_pct = clamp(s.fuel_pct - leak * dt, 0.0, 100.0)

        eng_decay = 0.02
        if any(e.type == EmergencyType.ENGINE_FAILURE for e in s.active_emergencies):
            s.engine_health_pct = clamp(s.engine_health_pct - 1.4 * dt, 0.0, 100.0)
        else:
            s.engine_health_pct = clamp(s.engine_health_pct + 0.15 * dt - eng_decay * dt, 0.0, 100.0)

        s.oat_c = clamp(-55.0 + 0.001 * (s.alt_ft - 28000.0) + n * 1.5, -65.0, -5.0)

        dist_to_wp = self._nm_distance(s.lat, s.lon, target.lat, target.lon)
        if dist_to_wp < 8.0 and s.route_index < len(s.route) - 1:
            s.route_index += 1

        if s.rerouting and utc_timestamp() > s.reroute_until:
            s.rerouting = False

        s.flight_path_history.append(
            {
                "ts": utc_timestamp(),
                "lat": round(s.lat, 5),
                "lon": round(s.lon, 5),
                "alt_ft": round(s.alt_ft, 1),
                "heading_deg": round(s.heading_deg % 360, 1),
            }
        )
        s.replay_sequence += 1

    def _apply_weather_influence(self, s: SimulationState, dt: float) -> None:
        max_turb = 0.05
        max_pressure = s.global_weather.get("emergency_pressure", 0.1)
        safety = 0.95
        for z in s.weather_zones:
            dist = self._nm_distance(s.lat, s.lon, z["center_lat"], z["center_lon"])
            edge = max(z["radius_nm"], 1.0)
            inside = clamp(1.0 - dist / edge, 0.0, 1.0)
            max_turb = max(max_turb, inside * float(z.get("turbulence", 0.3)))
            max_pressure = max(max_pressure, inside * float(z.get("storm_intensity", 0.2)) * 0.35)
            safety -= inside * 0.08

        s.turbulence = clamp(lerp(s.turbulence, max_turb, 0.5 * dt), 0.0, 1.0)
        s.global_weather["flight_safety_index"] = round(clamp(safety, 0.15, 0.99), 3)
        s.global_weather["emergency_pressure"] = round(clamp(max_pressure, 0.02, 0.95), 3)

        if any(e.type == EmergencyType.TURBULENCE for e in s.active_emergencies):
            s.turbulence = clamp(s.turbulence + 0.25, 0.0, 1.0)
        if any(e.type == EmergencyType.SEVERE_WEATHER for e in s.active_emergencies):
            s.turbulence = clamp(s.turbulence + 0.2, 0.0, 1.0)
            s.global_weather["flight_safety_index"] = clamp(s.global_weather["flight_safety_index"] - 0.12, 0.1, 0.99)

        for z in s.weather_zones:
            wobble = smooth_noise(s.rng_seed + 3.1, s.sim_time_s * 0.05)
            z["storm_intensity"] = clamp(float(z["storm_intensity"]) + wobble * 0.002 * dt, 0.05, 1.0)
            z["wind_speed_kts"] = clamp(float(z["wind_speed_kts"]) + wobble * 0.4 * dt, 10.0, 160.0)

    def _update_network(self, s: SimulationState, dt: float) -> None:
        comms_bad = s.turbulence > 0.55 or s.engine_health_pct < 55
        if any(e.type == EmergencyType.COMMUNICATION_LOSS for e in s.active_emergencies):
            s.starlink_state = "searching"
            s.signal_strength_pct = clamp(s.signal_strength_pct - 18.0 * dt, 0.0, 100.0)
            s.communication = "lost"
            s.relay_status = "degraded"
            s.reconnect_eta_s = max(2.0, s.reconnect_eta_s - dt)
            if s.signal_strength_pct < 8.0:
                s.starlink_state = "outage"
        else:
            target_sig = 92.0 - 35.0 * s.turbulence - (100.0 - s.engine_health_pct) * 0.08
            if comms_bad and s.starlink_state == "connected":
                s.starlink_state = "degraded"
            if s.starlink_state == "degraded" and not comms_bad and s.turbulence < 0.35:
                s.starlink_state = "connected"
            if s.starlink_state == "searching":
                s.signal_strength_pct = clamp(s.signal_strength_pct + 12.0 * dt, 0.0, 100.0)
                if s.signal_strength_pct > 55.0:
                    s.starlink_state = "connected"
                    s.communication = "degraded"
                    s.relay_status = "nominal"
            elif s.starlink_state == "outage":
                s.signal_strength_pct = clamp(s.signal_strength_pct + 4.0 * dt, 0.0, 45.0)
                if s.signal_strength_pct > 20.0:
                    s.starlink_state = "searching"
            else:
                s.signal_strength_pct = clamp(
                    lerp(s.signal_strength_pct, target_sig, 0.25 * dt),
                    0.0,
                    100.0,
                )
                if s.signal_strength_pct < 30.0:
                    s.starlink_state = "degraded"
                s.relay_status = "nominal" if s.starlink_state == "connected" else "relay_active"

    def _ambient_warnings(self, s: SimulationState) -> None:
        if s.tick % 37 == 0 and s.global_weather["emergency_pressure"] > 0.45:
            self._push_warning(
                s,
                "WX",
                "CONVECTIVE_SIGMET",
                "Convective energy trending high along corridor.",
            )

    def _push_warning(self, s: SimulationState, level: str, code: str, message: str) -> None:
        entry = {
            "ts": utc_timestamp(),
            "level": level,
            "code": code,
            "message": message,
        }
        s.warning_buffer.append(entry)
        s.warning_buffer = s.warning_buffer[-200:]

    def _trim_history(self, s: SimulationState) -> None:
        max_pts = settings.flight_path_max_points
        if len(s.flight_path_history) > max_pts:
            s.flight_path_history = s.flight_path_history[-max_pts:]

    async def trigger_emergency(
        self,
        event_type: EmergencyType,
        severity: str = "high",
    ) -> tuple[SimulationState, ActiveEmergency]:
        async with self._lock:
            s = self._state
            now = utc_timestamp()
            em = ActiveEmergency(
                id=str(uuid.uuid4()),
                type=event_type,
                severity=severity,
                started_at=now,
                ttl_s=self._ttl_for(event_type, severity),
                message=self._message_for(event_type),
            )
            s.active_emergencies.append(em)
            self._apply_emergency_effects(s, em)
            self._push_warning(s, "CRIT" if severity == "critical" else "WARN", event_type.value.upper(), em.message)
            return self._snapshot_unlocked(), em

    def _ttl_for(self, event_type: EmergencyType, severity: str) -> float:
        base = {
            EmergencyType.ENGINE_FAILURE: 90.0,
            EmergencyType.TURBULENCE: 45.0,
            EmergencyType.FUEL_LEAKAGE: 120.0,
            EmergencyType.COMMUNICATION_LOSS: 60.0,
            EmergencyType.SEVERE_WEATHER: 75.0,
        }[event_type]
        mult = 1.5 if severity == "critical" else 1.0 if severity == "high" else 0.7
        return base * mult

    def _message_for(self, event_type: EmergencyType) -> str:
        return {
            EmergencyType.ENGINE_FAILURE: "Engine vibration anomaly; automated thrust limiting engaged.",
            EmergencyType.TURBULENCE: "Severe chop detected; cabin crew advised to secure cabin.",
            EmergencyType.FUEL_LEAKAGE: "Uncommanded fuel trend; cross-feed isolation recommended.",
            EmergencyType.COMMUNICATION_LOSS: "SATCOM link unstable; switching to secondary relay search pattern.",
            EmergencyType.SEVERE_WEATHER: "Radar-indicated extreme cells; lateral offset authorized.",
        }[event_type]

    def _apply_emergency_effects(self, s: SimulationState, em: ActiveEmergency) -> None:
        if em.type == EmergencyType.ENGINE_FAILURE:
            s.engine_health_pct = clamp(s.engine_health_pct - 18.0, 0.0, 100.0)
            s.speed_kts = clamp(s.speed_kts - 40.0, 220.0, 540.0)
        elif em.type == EmergencyType.TURBULENCE:
            s.turbulence = clamp(s.turbulence + 0.35, 0.0, 1.0)
        elif em.type == EmergencyType.FUEL_LEAKAGE:
            s.fuel_pct = clamp(s.fuel_pct - 6.0, 0.0, 100.0)
        elif em.type == EmergencyType.COMMUNICATION_LOSS:
            s.starlink_state = "searching"
            s.signal_strength_pct = clamp(s.signal_strength_pct - 35.0, 0.0, 100.0)
            s.communication = "lost"
            s.reconnect_eta_s = 22.0
        elif em.type == EmergencyType.SEVERE_WEATHER:
            s.turbulence = clamp(s.turbulence + 0.22, 0.0, 1.0)
            s.global_weather["emergency_pressure"] = clamp(
                float(s.global_weather["emergency_pressure"]) + 0.25,
                0.0,
                1.0,
            )

        self._reroute(s)

    def _reroute(self, s: SimulationState) -> None:
        s.rerouting = True
        s.reroute_until = utc_timestamp() + 18.0
        offset = 0.12 if random.random() > 0.5 else -0.12
        new_wp: list[Waypoint] = []
        for i, w in enumerate(s.route):
            lat_o = w.lat + offset * math.sin(i + s.sim_time_s * 0.01)
            lon_o = w.lon + offset * math.cos(i * 0.7)
            new_wp.append(Waypoint(lat_o, lon_o, w.label + "-R"))
        s.route = new_wp

    @staticmethod
    def _bearing_deg(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        y = math.sin(math.radians(lon2 - lon1)) * math.cos(math.radians(lat2))
        x = math.cos(math.radians(lat1)) * math.sin(math.radians(lat2)) - math.sin(math.radians(lat1)) * math.cos(
            math.radians(lat2)
        ) * math.cos(math.radians(lon2 - lon1))
        brng = math.degrees(math.atan2(y, x))
        return (brng + 360.0) % 360.0

    @staticmethod
    def _nm_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        r = 3440.065
        p1, p2 = math.radians(lat1), math.radians(lat2)
        dp = math.radians(lat2 - lat1)
        dl = math.radians(lon2 - lon1)
        a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return r * c

    @staticmethod
    def _move_nm(lat: float, lon: float, heading_deg: float, distance_nm: float) -> tuple[float, float]:
        r = 3440.065
        h = math.radians(heading_deg)
        lat1 = math.radians(lat)
        lon1 = math.radians(lon)
        ang = distance_nm / r
        lat2 = math.asin(math.sin(lat1) * math.cos(ang) + math.cos(lat1) * math.sin(ang) * math.cos(h))
        lon2 = lon1 + math.atan2(
            math.sin(h) * math.sin(ang) * math.cos(lat1),
            math.cos(ang) - math.sin(lat1) * math.sin(lat2),
        )
        return math.degrees(lat2), math.degrees(lon2)


engine = SimulationEngine()

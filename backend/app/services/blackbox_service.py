from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.database.connection import SessionLocal
from app.database.models import (
    EmergencyEvent,
    IncidentReport,
    ReplayFrame,
    TelemetrySnapshot,
    WarningLog,
    WeatherStateRow,
)
from app.simulation.state import ActiveEmergency, SimulationState
from app.utils.time_utils import utc_timestamp


def serialize_simulation_state(state: SimulationState) -> dict[str, Any]:
    return {
        "tick": state.tick,
        "sim_time_s": state.sim_time_s,
        "replay_sequence": state.replay_sequence,
        "aircraft": state.to_aircraft_dict(),
        "rerouting": state.rerouting,
        "route": [{"lat": w.lat, "lon": w.lon, "label": w.label} for w in state.route],
        "route_index": state.route_index,
        "weather": {
            "global": state.global_weather,
            "zones": state.weather_zones,
        },
        "network": {
            "starlink_state": state.starlink_state,
            "signal_strength_pct": state.signal_strength_pct,
            "relay_status": state.relay_status,
            "communication": state.communication,
        },
        "emergencies": [
            {
                "id": e.id,
                "type": e.type.value,
                "severity": e.severity,
                "started_at": e.started_at,
                "ttl_s": e.ttl_s,
                "message": e.message,
            }
            for e in state.active_emergencies
        ],
        "warnings_tail": state.warning_buffer[-12:],
    }


class BlackBoxService:
    def __init__(self) -> None:
        self._last_snapshot_at = 0.0
        self._last_replay_at = 0.0

    def maybe_persist(
        self,
        db: Session,
        state: SimulationState,
        snapshot_interval_s: float,
        replay_interval_s: float,
    ) -> None:
        now = utc_timestamp()
        if now - self._last_snapshot_at >= snapshot_interval_s:
            self._last_snapshot_at = now
            db.add(
                TelemetrySnapshot(
                    ts=datetime.now(UTC),
                    payload=serialize_simulation_state(state),
                )
            )
        if now - self._last_replay_at >= replay_interval_s:
            self._last_replay_at = now
            db.add(
                ReplayFrame(
                    ts=datetime.now(UTC),
                    sequence=state.replay_sequence,
                    state=serialize_simulation_state(state),
                )
            )
        if state.tick % 80 == 0:
            db.add(
                WeatherStateRow(
                    ts=datetime.now(UTC),
                    payload={"zones": state.weather_zones, "global": state.global_weather},
                )
            )
        db.commit()

    def record_emergency(self, db: Session, em: ActiveEmergency) -> None:
        db.add(
            EmergencyEvent(
                ts=datetime.now(UTC),
                event_type=em.type.value,
                severity=em.severity,
                message=em.message,
                payload={"id": em.id, "ttl_s": em.ttl_s},
            )
        )
        db.commit()

    def record_warning(self, db: Session, level: str, code: str, message: str, context: dict | None) -> None:
        db.add(
            WarningLog(
                ts=datetime.now(UTC),
                level=level,
                code=code,
                message=message,
                context=context,
            )
        )
        db.commit()

    def list_recent(self, db: Session, limit: int = 50) -> list[dict[str, Any]]:
        rows = db.execute(select(TelemetrySnapshot).order_by(desc(TelemetrySnapshot.id)).limit(limit)).scalars().all()
        out = []
        for r in reversed(rows):
            out.append({"id": r.id, "ts": r.ts.isoformat(), "payload": r.payload})
        return out

    def replay(
        self,
        db: Session,
        from_ts: float | None = None,
        to_ts: float | None = None,
        limit: int = 400,
    ) -> list[dict[str, Any]]:
        q = select(ReplayFrame).order_by(ReplayFrame.id.desc()).limit(limit)
        rows = list(db.execute(q).scalars().all())
        rows.reverse()
        result: list[dict[str, Any]] = []
        for r in rows:
            ts_val = r.ts.timestamp()
            if from_ts is not None and ts_val < from_ts:
                continue
            if to_ts is not None and ts_val > to_ts:
                continue
            result.append(
                {
                    "id": r.id,
                    "ts": r.ts.isoformat(),
                    "sequence": r.sequence,
                    "state": r.state,
                }
            )
        return result

    def timeline(self, db: Session, limit: int = 200) -> list[dict[str, Any]]:
        events: list[tuple[float, str, dict[str, Any]]] = []

        for e in db.execute(select(EmergencyEvent).order_by(desc(EmergencyEvent.id)).limit(limit)).scalars().all():
            events.append(
                (e.ts.timestamp(), "emergency", {"type": e.event_type, "severity": e.severity, "message": e.message})
            )

        for w in db.execute(select(WarningLog).order_by(desc(WarningLog.id)).limit(limit)).scalars().all():
            events.append((w.ts.timestamp(), "warning", {"level": w.level, "code": w.code, "message": w.message}))

        for t in db.execute(select(TelemetrySnapshot).order_by(desc(TelemetrySnapshot.id)).limit(limit)).scalars().all():
            ac = t.payload.get("aircraft", {})
            events.append(
                (
                    t.ts.timestamp(),
                    "telemetry",
                    {"alt_ft": ac.get("alt_ft"), "fuel_pct": ac.get("fuel_pct"), "tick": t.payload.get("tick")},
                )
            )

        events.sort(key=lambda x: x[0])
        return [{"ts": datetime.fromtimestamp(ts, UTC).isoformat(), "kind": k, "data": d} for ts, k, d in events]

    def upsert_incident_stub(self, db: Session, title: str, summary: str) -> None:
        db.add(
            IncidentReport(
                ts=datetime.now(UTC),
                title=title,
                summary=summary,
                replay_from_ts=None,
                replay_to_ts=None,
                metadata_json={"source": "simulation"},
            )
        )
        db.commit()


blackbox_service = BlackBoxService()


async def maybe_persist_async(
    state: SimulationState,
    snapshot_interval_s: float,
    replay_interval_s: float,
) -> None:
    def _work() -> None:
        db = SessionLocal()
        try:
            blackbox_service.maybe_persist(db, state, snapshot_interval_s, replay_interval_s)
        finally:
            db.close()

    await asyncio.to_thread(_work)

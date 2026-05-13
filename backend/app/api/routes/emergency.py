from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.api.stream import stream_payload
from app.api.websocket_manager import ws_manager
from app.services.blackbox_service import blackbox_service
from app.simulation.engine import engine
from app.simulation.state import EmergencyType
from app.utils.time_utils import iso_now

router = APIRouter(tags=["emergency"])


class EmergencyRequest(BaseModel):
    type: EmergencyType
    severity: Literal["low", "medium", "high", "critical"] = "high"


@router.post("/emergency")
async def post_emergency(body: EmergencyRequest, db: Session = Depends(get_db)) -> dict:
    state, em = await engine.trigger_emergency(body.type, body.severity)
    blackbox_service.record_emergency(db, em)
    blackbox_service.record_warning(db, "ALERT", body.type.value.upper(), em.message, {"emergency_id": em.id})
    if ws_manager.connection_count:
        payload = stream_payload(state)
        payload["type"] = "shadowgrid.emergency"
        payload["trigger"] = {"source": "api", "type": body.type.value, "severity": body.severity}
        await ws_manager.broadcast_json(payload)
    return {
        "ts": iso_now(),
        "acknowledged": True,
        "event": {
            "id": em.id,
            "type": em.type.value,
            "severity": em.severity,
            "message": em.message,
            "ttl_s": em.ttl_s,
        },
        "aircraft": state.to_aircraft_dict(),
        "rerouting": state.rerouting,
    }


@router.get("/emergency/status")
async def get_emergency_status() -> dict:
    state = await engine.read_state()
    return {
        "ts": iso_now(),
        "active": [
            {
                "id": e.id,
                "type": e.type.value,
                "severity": e.severity,
                "message": e.message,
            }
            for e in state.active_emergencies
        ],
        "rerouting": state.rerouting,
        "warnings_tail": state.warning_buffer[-16:],
    }

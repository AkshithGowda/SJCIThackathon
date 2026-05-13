from fastapi import APIRouter

from app.network.triangulation import recovery_zone_payload, triangulation_payload
from app.simulation.engine import engine
from app.utils.time_utils import iso_now

router = APIRouter(tags=["triangulation"])


@router.get("/triangulation")
async def get_triangulation() -> dict:
    state = await engine.read_state()
    return {"ts": iso_now(), **triangulation_payload(state)}


@router.get("/recovery-zone")
async def get_recovery_zone() -> dict:
    state = await engine.read_state()
    return {"ts": iso_now(), **recovery_zone_payload(state)}

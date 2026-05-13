from fastapi import APIRouter

from app.network.starlink import network_status_payload, starlink_payload
from app.simulation.engine import engine
from app.utils.time_utils import iso_now

router = APIRouter(tags=["network"])


@router.get("/network/starlink")
async def get_starlink() -> dict:
    state = await engine.read_state()
    return {"ts": iso_now(), **starlink_payload(state)}


@router.get("/network/status")
async def get_network_status() -> dict:
    state = await engine.read_state()
    return {"ts": iso_now(), **network_status_payload(state)}

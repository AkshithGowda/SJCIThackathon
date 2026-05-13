from fastapi import APIRouter

from app.simulation.engine import engine
from app.utils.time_utils import iso_now

router = APIRouter(tags=["telemetry"])


@router.get("/telemetry")
async def get_telemetry() -> dict:
    state = await engine.read_state()
    return {
        "ts": iso_now(),
        "aircraft": state.to_aircraft_dict(),
        "oat_c": round(state.oat_c, 1),
        "sim_time_s": round(state.sim_time_s, 2),
        "tick": state.tick,
        "rerouting": state.rerouting,
    }


@router.get("/flight-path")
async def get_flight_path() -> dict:
    state = await engine.read_state()
    return {
        "ts": iso_now(),
        "history": state.flight_path_history,
        "planned_route": [{"lat": w.lat, "lon": w.lon, "label": w.label} for w in state.route],
        "route_index": state.route_index,
    }

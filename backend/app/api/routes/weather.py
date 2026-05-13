from fastapi import APIRouter

from app.simulation.engine import engine
from app.utils.time_utils import iso_now

router = APIRouter(tags=["weather"])


@router.get("/weather")
async def get_weather() -> dict:
    state = await engine.read_state()
    return {
        "ts": iso_now(),
        "global": state.global_weather,
        "zones": state.weather_zones,
        "influence": {
            "turbulence": state.turbulence,
            "flight_safety_index": state.global_weather.get("flight_safety_index"),
        },
    }


@router.get("/weather/zones")
async def get_weather_zones() -> dict:
    state = await engine.read_state()
    return {"ts": iso_now(), "zones": state.weather_zones}

from fastapi import APIRouter

from app.analytics.metrics import compute_analytics, survival_detail
from app.simulation.engine import engine
from app.utils.time_utils import iso_now

router = APIRouter(tags=["analytics"])


@router.get("/analytics")
async def get_analytics() -> dict:
    state = await engine.read_state()
    return {"ts": iso_now(), **compute_analytics(state)}


@router.get("/analytics/survival")
async def get_analytics_survival() -> dict:
    state = await engine.read_state()
    return {"ts": iso_now(), **survival_detail(state)}

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.services.blackbox_service import blackbox_service
from app.utils.time_utils import iso_now

router = APIRouter(tags=["blackbox"])


@router.get("/blackbox")
async def get_blackbox(db: Session = Depends(get_db), limit: int = Query(default=40, ge=1, le=200)) -> dict:
    return {"ts": iso_now(), "entries": blackbox_service.list_recent(db, limit)}


@router.get("/blackbox/replay")
async def get_blackbox_replay(
    db: Session = Depends(get_db),
    from_ts: float | None = Query(default=None),
    to_ts: float | None = Query(default=None),
    limit: int = Query(default=300, ge=1, le=2000),
) -> dict:
    frames = blackbox_service.replay(db, from_ts=from_ts, to_ts=to_ts, limit=limit)
    return {"ts": iso_now(), "frames": frames, "count": len(frames)}


@router.get("/blackbox/timeline")
async def get_blackbox_timeline(db: Session = Depends(get_db), limit: int = Query(default=120, ge=1, le=500)) -> dict:
    return {"ts": iso_now(), "events": blackbox_service.timeline(db, limit)}

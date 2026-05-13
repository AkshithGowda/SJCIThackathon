from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import analytics, blackbox, emergency, network, telemetry, triangulation, weather
from app.api.stream import stream_payload
from app.api.websocket_manager import ws_manager
from app.core.config import settings
from app.database.connection import init_db
from app.services.blackbox_service import maybe_persist_async
from app.simulation.engine import engine

_sim_task: asyncio.Task | None = None


async def _simulation_loop() -> None:
    interval = 1.0 / max(0.5, settings.sim_tick_hz)
    replay_interval = max(interval * 2, 1.0)
    while True:
        await asyncio.sleep(interval)
        state = await engine.tick(interval)
        await maybe_persist_async(
            state,
            snapshot_interval_s=settings.blackbox_snapshot_interval_s,
            replay_interval_s=replay_interval,
        )
        if ws_manager.connection_count:
            await ws_manager.broadcast_json(stream_payload(state))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global _sim_task
    init_db()
    _sim_task = asyncio.create_task(_simulation_loop())
    yield
    if _sim_task is not None:
        _sim_task.cancel()
        try:
            await _sim_task
        except asyncio.CancelledError:
            pass


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(telemetry.router)
app.include_router(emergency.router)
app.include_router(weather.router)
app.include_router(network.router)
app.include_router(triangulation.router)
app.include_router(blackbox.router)
app.include_router(analytics.router)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": settings.app_name}


@app.websocket("/ws/stream")
async def websocket_stream(websocket: WebSocket) -> None:
    await ws_manager.connect(websocket)
    state = await engine.read_state()
    try:
        await websocket.send_json(stream_payload(state))
    except Exception:
        ws_manager.disconnect(websocket)
        return
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)

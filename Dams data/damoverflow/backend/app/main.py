"""
DamOverflow — FastAPI main application.
Provides REST endpoints + WebSocket real-time sensor streaming.
"""
import asyncio
import json
import logging
from contextlib import asynccontextmanager
from datetime import datetime
from typing import List, Set

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import mimetypes

mimetypes.add_type('application/javascript', '.js')
mimetypes.add_type('text/css', '.css')
from fastapi.responses import FileResponse
from pathlib import Path

from app.config import CORS_ORIGINS, SENSOR_UPDATE_INTERVAL
from app.routers import sensors, predictions, alerts
from app.services.sensor_service import tick_sensors, get_system_status
from app.services.alert_service import get_alerts
from app.ml.model_loader import load_tft_model, load_seq2seq_model
from app.data.data_loader import load_dam_dataset

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s — %(message)s")
logger = logging.getLogger(__name__)


# ── WebSocket Connection Manager ───────────────────────────────────────────────

class ConnectionManager:
    def __init__(self):
        self.active: Set[WebSocket] = set()

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.add(ws)
        logger.info(f"WS connected. Total: {len(self.active)}")

    def disconnect(self, ws: WebSocket):
        self.active.discard(ws)
        logger.info(f"WS disconnected. Total: {len(self.active)}")

    async def broadcast(self, data: dict):
        if not self.active:
            return
        payload = json.dumps(data, default=str)
        dead = set()
        for ws in self.active:
            try:
                await ws.send_text(payload)
            except Exception:
                dead.add(ws)
        for ws in dead:
            self.active.discard(ws)


manager = ConnectionManager()


# ── Background sensor streaming task ──────────────────────────────────────────

async def sensor_stream_task():
    """Broadcast sensor updates to all connected WebSocket clients."""
    while True:
        await asyncio.sleep(SENSOR_UPDATE_INTERVAL)
        try:
            sensors_data = tick_sensors()
            system_status = get_system_status(sensors_data)
            unread_alerts = [
                a for a in get_alerts(limit=5, unacknowledged_only=True)
            ]

            message = {
                "type": "sensor_update",
                "payload": {
                    "sensors": sensors_data,
                    "system_status": system_status,
                    "active_alerts": len(unread_alerts),
                    "latest_alerts": [a.model_dump() for a in unread_alerts[:3]],
                },
                "timestamp": datetime.utcnow().isoformat(),
            }
            await manager.broadcast(message)
        except Exception as e:
            logger.error(f"Sensor stream error: {e}")


# ── App lifespan ───────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 DamOverflow starting up...")

    # Pre-load dataset
    logger.info("Loading dam dataset...")
    load_dam_dataset()

    # Pre-load ML models
    logger.info("Loading ML models...")
    tft, tft_mode = load_tft_model()
    seq2seq, seq_mode = load_seq2seq_model()
    logger.info(f"TFT model: {tft_mode} | Seq2Seq model: {seq_mode}")

    # Start background streaming task
    task = asyncio.create_task(sensor_stream_task())

    yield

    task.cancel()
    logger.info("DamOverflow shutdown complete.")


# ── FastAPI app ────────────────────────────────────────────────────────────────

app = FastAPI(
    title="DamOverflow API",
    description="Environmental monitoring and dam risk prediction API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(sensors.router)
app.include_router(predictions.router)
app.include_router(alerts.router)


# ── WebSocket endpoint ─────────────────────────────────────────────────────────

@app.websocket("/ws/sensors")
async def websocket_sensors(websocket: WebSocket):
    await manager.connect(websocket)
    # Send immediate snapshot on connection
    try:
        sensors_data = tick_sensors()
        await websocket.send_text(json.dumps({
            "type": "sensor_update",
            "payload": {
                "sensors": sensors_data,
                "system_status": get_system_status(sensors_data),
                "active_alerts": 0,
                "latest_alerts": [],
            },
            "timestamp": datetime.utcnow().isoformat(),
        }, default=str))

        # Keep alive — wait for disconnect
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)


# ── Health check ───────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "DamOverflow API",
        "version": "1.0.0",
        "ws_clients": len(manager.active),
        "timestamp": datetime.utcnow().isoformat(),
    }


# ── Static frontend ───────────────────────────────────────────────────────────
FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
else:
    @app.get("/")
    async def root():
        return {"message": "Frontend not found."}

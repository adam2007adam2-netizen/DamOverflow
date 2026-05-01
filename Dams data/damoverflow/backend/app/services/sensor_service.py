"""
Sensor Service — simulates 5 live sensors streamed via WebSocket.
Sensors: Humidity, Temperature, Soil Water Absorption, Precipitation, Dam Capacity
"""
import numpy as np
import random
from datetime import datetime, timedelta
from typing import Dict, List
import logging

from app.data.data_loader import load_dam_dataset, get_latest_sensor_snapshot
from app.models.schemas import SensorStatus

logger = logging.getLogger(__name__)

# ── Sensor definitions ─────────────────────────────────────────────────────────
SENSOR_DEFS = [
    {
        "id": "humidity",
        "name": "Humidity",
        "unit": "%",
        "min_value": 0.0,
        "max_value": 100.0,
        "threshold_warning": 80.0,
        "threshold_critical": 90.0,
        "base": 62.0,
        "noise": 3.0,
    },
    {
        "id": "temperature",
        "name": "Temperature",
        "unit": "°C",
        "min_value": 5.0,
        "max_value": 45.0,
        "threshold_warning": 35.0,
        "threshold_critical": 40.0,
        "base": 22.0,
        "noise": 1.5,
    },
    {
        "id": "soil_absorption",
        "name": "Soil Water Absorption",
        "unit": "%",
        "min_value": 0.0,
        "max_value": 100.0,
        "threshold_warning": 75.0,
        "threshold_critical": 88.0,
        "base": 48.0,
        "noise": 4.0,
    },
    {
        "id": "precipitation",
        "name": "Precipitation",
        "unit": "mm",
        "min_value": 0.0,
        "max_value": 200.0,
        "threshold_warning": 80.0,
        "threshold_critical": 130.0,
        "base": 12.0,
        "noise": 5.0,
    },
    {
        "id": "dam_capacity",
        "name": "Dam Current Capacity",
        "unit": "%",
        "min_value": 0.0,
        "max_value": 100.0,
        "threshold_warning": 70.0,
        "threshold_critical": 85.0,
        "base": 55.0,
        "noise": 2.0,
    },
]

# ── In-memory history store (last 100 readings per sensor) ────────────────────
_history: Dict[str, List[dict]] = {s["id"]: [] for s in SENSOR_DEFS}
_tick = 0

# Seed with real data from CSV
_real_snapshot: Dict = {}


def _init_from_real_data():
    """Seed sensor baselines from the real CSV dataset."""
    global _real_snapshot
    try:
        snap = get_latest_sensor_snapshot("Oued El Makhazine")
        _real_snapshot = snap
        # Override baselines with real values where applicable
        for s in SENSOR_DEFS:
            if s["id"] == "precipitation":
                s["base"] = float(snap.get("precipitation_mm", s["base"]))
            elif s["id"] == "temperature":
                s["base"] = float(snap.get("temperature_c", s["base"]))
    except Exception:
        pass


_init_from_real_data()


def _determine_status(value: float, sensor_def: dict) -> SensorStatus:
    if value >= sensor_def["threshold_critical"]:
        return SensorStatus.CRITICAL
    if value >= sensor_def["threshold_warning"]:
        return SensorStatus.WARNING
    return SensorStatus.WORKING


def tick_sensors() -> List[dict]:
    """
    Advance the sensor simulation by one tick (called every SENSOR_UPDATE_INTERVAL seconds).
    Returns the current snapshot of all 5 sensors with their history.
    """
    global _tick
    _tick += 1
    now = datetime.utcnow()

    sensors = []
    for s in SENSOR_DEFS:
        sid = s["id"]

        # Simulate value with bounded random walk + seasonal drift
        prev = _history[sid][-1]["value"] if _history[sid] else s["base"]
        drift = 0.1 * np.sin(_tick / 20.0)
        new_val = prev + np.random.normal(drift, s["noise"] * 0.3)
        new_val = float(np.clip(new_val, s["min_value"], s["max_value"]))

        reading = {"timestamp": now.isoformat(), "value": round(new_val, 2)}
        _history[sid].append(reading)
        if len(_history[sid]) > 120:  # keep last 120 readings
            _history[sid] = _history[sid][-120:]

        status = _determine_status(new_val, s)

        sensors.append({
            "id": sid,
            "name": s["name"],
            "unit": s["unit"],
            "current_value": round(new_val, 2),
            "status": status.value,
            "last_updated": now.isoformat(),
            "history": _history[sid][-30:],  # send last 30 for sparkline
            "min_value": s["min_value"],
            "max_value": s["max_value"],
            "threshold_warning": s["threshold_warning"],
            "threshold_critical": s["threshold_critical"],
        })

    return sensors


def get_sensor_history(sensor_id: str, limit: int = 100) -> List[dict]:
    """Return history for a specific sensor."""
    return _history.get(sensor_id, [])[-limit:]


def get_system_status(sensors: List[dict]) -> str:
    statuses = [s["status"] for s in sensors]
    if "critical" in statuses or "out_of_service" in statuses:
        return "critical"
    if statuses.count("warning") >= 2:
        return "degraded"
    return "healthy"

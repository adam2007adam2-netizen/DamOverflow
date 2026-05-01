from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse
from datetime import datetime
from typing import Optional
import csv, io, json

from app.services.sensor_service import tick_sensors, get_sensor_history, get_system_status, SENSOR_DEFS
from app.data.data_loader import get_available_dams

router = APIRouter(prefix="/api/sensors", tags=["sensors"])


@router.get("/")
async def get_all_sensors():
    """Return current snapshot of all 5 sensors."""
    sensors = tick_sensors()
    system_status = get_system_status(sensors)
    active_alerts = sum(1 for s in sensors if s["status"] != "working")
    return {
        "sensors": sensors,
        "system_status": system_status,
        "active_alerts": active_alerts,
        "last_refresh": datetime.utcnow().isoformat(),
    }


@router.get("/{sensor_id}/history")
async def get_history(
    sensor_id: str,
    limit: int = Query(default=100, ge=1, le=500),
):
    """Return time-series history for a specific sensor."""
    history = get_sensor_history(sensor_id, limit=limit)
    if not history:
        return JSONResponse(
            status_code=404,
            content={"detail": f"Sensor '{sensor_id}' not found or no history yet."}
        )
    return {"sensor_id": sensor_id, "history": history, "count": len(history)}


@router.get("/export/csv")
async def export_sensors_csv():
    """Export all sensor current values as CSV."""
    sensors = tick_sensors()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["sensor_id", "name", "unit", "current_value", "status", "last_updated"])
    for s in sensors:
        writer.writerow([s["id"], s["name"], s["unit"], s["current_value"], s["status"], s["last_updated"]])
    return JSONResponse(
        content={"csv": output.getvalue()},
        headers={"Content-Disposition": "attachment; filename=sensors.csv"},
    )


@router.get("/export/json")
async def export_sensors_json():
    """Export all sensor history as JSON."""
    result = {}
    for s in SENSOR_DEFS:
        result[s["id"]] = get_sensor_history(s["id"], limit=200)
    return result


@router.get("/dams/list")
async def list_dams():
    """Return available dam names from the dataset."""
    return {"dams": get_available_dams()}

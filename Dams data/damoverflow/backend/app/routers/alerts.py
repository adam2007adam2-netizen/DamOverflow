from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from app.services.alert_service import (
    get_alerts, acknowledge_alert, get_config, update_config
)
from app.models.schemas import AcknowledgeRequest, AlertConfig

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.get("/")
async def list_alerts(
    limit: int = Query(default=50, ge=1, le=200),
    unacknowledged_only: bool = Query(default=False),
):
    """Return alert history log."""
    alerts = get_alerts(limit=limit, unacknowledged_only=unacknowledged_only)
    return {
        "alerts": [a.model_dump() for a in alerts],
        "total": len(alerts),
        "unacknowledged": sum(1 for a in alerts if not a.acknowledged),
    }


@router.post("/acknowledge")
async def ack_alert(body: AcknowledgeRequest):
    """Mark an alert as acknowledged."""
    alert = acknowledge_alert(body.alert_id)
    if not alert:
        return JSONResponse(status_code=404, content={"detail": "Alert not found."})
    return {"acknowledged": True, "alert": alert.model_dump()}


@router.get("/config")
async def get_alert_config():
    """Return current alert configuration."""
    return get_config().model_dump()


@router.put("/config")
async def update_alert_config(config: AlertConfig):
    """Update alert thresholds and broadcast radius."""
    updated = update_config(config)
    return {"updated": True, "config": updated.model_dump()}

"""
Alert Service — evaluates predictions, generates multi-level alerts, stores alert log.
"""
import uuid
import logging
from datetime import datetime
from typing import List, Optional, Dict

from app.models.schemas import Alert, AlertLevel, AlertScope, AlertConfig
from app.config import ALERT_CAPACITY_THRESHOLD, DEFAULT_ALERT_RADIUS_KM

logger = logging.getLogger(__name__)

# ── In-memory alert store ──────────────────────────────────────────────────────
_alerts: List[Alert] = []
_config: AlertConfig = AlertConfig(
    capacity_threshold_pct=ALERT_CAPACITY_THRESHOLD * 100,
    broadcast_radius_km=DEFAULT_ALERT_RADIUS_KM,
)


def get_config() -> AlertConfig:
    return _config


def update_config(new_config: AlertConfig) -> AlertConfig:
    global _config
    _config = new_config
    return _config


def get_alerts(limit: int = 50, unacknowledged_only: bool = False) -> List[Alert]:
    alerts = _alerts if not unacknowledged_only else [a for a in _alerts if not a.acknowledged]
    return sorted(alerts, key=lambda a: a.triggered_at, reverse=True)[:limit]


def acknowledge_alert(alert_id: str) -> Optional[Alert]:
    for alert in _alerts:
        if alert.id == alert_id:
            alert.acknowledged = True
            alert.acknowledged_at = datetime.utcnow()
            return alert
    return None


def _create_alert(
    level: AlertLevel,
    scope: AlertScope,
    title: str,
    message: str,
    dam_name: Optional[str] = None,
    region: Optional[str] = None,
    radius_km: Optional[float] = None,
) -> Alert:
    alert = Alert(
        id=str(uuid.uuid4()),
        level=level,
        scope=scope,
        title=title,
        message=message,
        dam_name=dam_name,
        region=region,
        radius_km=radius_km,
        triggered_at=datetime.utcnow(),
    )
    _alerts.append(alert)
    # Keep only last 200 alerts
    if len(_alerts) > 200:
        _alerts.pop(0)
    logger.info(f"Alert created: [{level.value.upper()}] {title}")
    return alert


def evaluate_dam_prediction(
    dam_name: str, forecast: List[dict], current_capacity_pct: float, total_capacity: float
) -> Optional[Alert]:
    """
    Apply alert logic:
      - predicted_capacity > threshold → Staff alert
      - worsening trend AND > threshold → Public broadcast
    """
    threshold = _config.capacity_threshold_pct

    max_pct = max(p["capacity_pct"] for p in forecast)
    trend = forecast[-1]["predicted_level"] - forecast[0]["predicted_level"]
    is_worsening = trend > 0 and max_pct > (threshold * 0.85)

    if max_pct > threshold and is_worsening:
        return _create_alert(
            level=AlertLevel.CRITICAL,
            scope=AlertScope.PUBLIC,
            title=f"CRITICAL: {dam_name} Overflow Risk",
            message=(
                f"Predicted capacity reaches {max_pct:.1f}% with a worsening trend "
                f"(+{trend:.2f}m over 7 days). Immediate action required. "
                f"Public broadcast within {_config.broadcast_radius_km:.0f}km radius."
            ),
            dam_name=dam_name,
            region="Larache",
            radius_km=_config.broadcast_radius_km,
        )
    elif max_pct > threshold:
        return _create_alert(
            level=AlertLevel.WARNING,
            scope=AlertScope.STAFF,
            title=f"WARNING: {dam_name} Capacity Threshold Exceeded",
            message=(
                f"Predicted capacity reaches {max_pct:.1f}% (threshold: {threshold:.0f}%). "
                f"Current level: {current_capacity_pct:.1f}%. Monitor closely."
            ),
            dam_name=dam_name,
            region="Larache",
        )
    return None


def evaluate_flood_prediction(region: str, forecast: List[dict]) -> Optional[Alert]:
    """Raise alert when flood probability exceeds thresholds."""
    max_prob = max(p["flood_probability"] for p in forecast)
    max_day = max(forecast, key=lambda p: p["flood_probability"])

    if max_prob > 0.7:
        return _create_alert(
            level=AlertLevel.CRITICAL,
            scope=AlertScope.PUBLIC,
            title=f"CRITICAL: High Flood Risk — {region}",
            message=(
                f"Flood probability reaches {max_prob * 100:.1f}% on {max_day['date']}. "
                f"Risk level: {max_day['risk_label']}. Activate emergency protocols."
            ),
            region=region,
            radius_km=_config.broadcast_radius_km,
        )
    elif max_prob > 0.5:
        return _create_alert(
            level=AlertLevel.WARNING,
            scope=AlertScope.STAFF,
            title=f"WARNING: Moderate Flood Risk — {region}",
            message=(
                f"Flood probability reaches {max_prob * 100:.1f}% on {max_day['date']}. "
                f"Increase monitoring frequency and prepare resources."
            ),
            region=region,
        )
    return None


def create_sensor_alert(sensor_name: str, value: float, threshold: float, unit: str) -> Alert:
    """Create a sensor threshold breach alert."""
    return _create_alert(
        level=AlertLevel.WARNING,
        scope=AlertScope.STAFF,
        title=f"Sensor Alert: {sensor_name}",
        message=f"{sensor_name} reading {value:.1f}{unit} exceeds warning threshold ({threshold:.1f}{unit}).",
    )


# ── Seed with a startup info alert ─────────────────────────────────────────────
_create_alert(
    level=AlertLevel.INFO,
    scope=AlertScope.STAFF,
    title="DamOverflow System Online",
    message="All monitoring services initialised. Real-time sensor streaming active.",
)

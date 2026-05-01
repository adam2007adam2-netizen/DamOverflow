from pydantic import BaseModel, Field
from typing import Optional, List, Literal
from datetime import datetime
from enum import Enum


# ─── Enums ────────────────────────────────────────────────────────────────────

class SensorStatus(str, Enum):
    WORKING = "working"
    WARNING = "warning"
    CRITICAL = "critical"
    OUT_OF_SERVICE = "out_of_service"


class AlertLevel(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class AlertScope(str, Enum):
    STAFF = "staff"
    PUBLIC = "public"


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


# ─── Sensor Schemas ───────────────────────────────────────────────────────────

class SensorReading(BaseModel):
    timestamp: datetime
    value: float


class SensorData(BaseModel):
    id: str
    name: str
    unit: str
    current_value: float
    status: SensorStatus
    last_updated: datetime
    history: List[SensorReading] = []
    min_value: float
    max_value: float
    threshold_warning: float
    threshold_critical: float


class SensorListResponse(BaseModel):
    sensors: List[SensorData]
    system_status: Literal["healthy", "degraded", "critical"]
    active_alerts: int
    last_refresh: datetime


# ─── Prediction Schemas ───────────────────────────────────────────────────────

class DamLevelRequest(BaseModel):
    dam_name: str = Field(default="Oued El Makhazine")
    seq_length: int = Field(default=30, ge=7, le=90)


class DamLevelForecastPoint(BaseModel):
    date: str
    predicted_level: float
    lower_bound: float
    upper_bound: float
    capacity_pct: float


class DamLevelResponse(BaseModel):
    dam_name: str
    total_capacity_mcm: float
    current_level: float
    current_capacity_pct: float
    historical: List[dict]
    forecast: List[DamLevelForecastPoint]
    risk_level: RiskLevel
    alert_triggered: bool
    model_mode: str  # "trained" | "demo"
    generated_at: datetime


class FloodRequest(BaseModel):
    seq_length: int = Field(default=30, ge=7, le=90)


class FloodForecastPoint(BaseModel):
    date: str
    flood_probability: float
    risk_level: RiskLevel
    risk_label: str


class FloodResponse(BaseModel):
    region: str
    historical_floods: List[dict]
    forecast: List[FloodForecastPoint]
    max_probability: float
    overall_risk: RiskLevel
    model_mode: str
    generated_at: datetime


# ─── Alert Schemas ────────────────────────────────────────────────────────────

class Alert(BaseModel):
    id: str
    level: AlertLevel
    scope: AlertScope
    title: str
    message: str
    dam_name: Optional[str] = None
    region: Optional[str] = None
    radius_km: Optional[float] = None
    triggered_at: datetime
    acknowledged: bool = False
    acknowledged_at: Optional[datetime] = None


class AlertConfig(BaseModel):
    capacity_threshold_pct: float = Field(default=70.0, ge=50.0, le=95.0)
    broadcast_radius_km: float = Field(default=25.0, ge=1.0, le=100.0)
    staff_notification_enabled: bool = True
    public_notification_enabled: bool = True


class AcknowledgeRequest(BaseModel):
    alert_id: str


# ─── WebSocket Messages ───────────────────────────────────────────────────────

class WSMessage(BaseModel):
    type: Literal["sensor_update", "alert", "prediction_update", "system"]
    payload: dict
    timestamp: datetime

from fastapi import APIRouter, Query, BackgroundTasks
from datetime import datetime

from app.ml.tft_inference import run_tft_inference
from app.ml.seq2seq_inference import run_seq2seq_inference
from app.services.alert_service import evaluate_dam_prediction, evaluate_flood_prediction

router = APIRouter(prefix="/api/predictions", tags=["predictions"])

# Simple cache for latest predictions
_cache: dict = {}


@router.get("/dam-level")
async def get_dam_level_prediction(
    dam_name: str = Query(default="Oued El Makhazine"),
    seq_length: int = Query(default=30, ge=7, le=90),
    background_tasks: BackgroundTasks = None,
):
    """
    Run TFT model to predict dam water level for the next 7 days.
    Also triggers alert evaluation on the result.
    """
    cache_key = f"dam_{dam_name}_{seq_length}"
    result = run_tft_inference(dam_name=dam_name, seq_length=seq_length)

    # Evaluate alerts in background
    alert = evaluate_dam_prediction(
        dam_name=dam_name,
        forecast=result["forecast"],
        current_capacity_pct=result["current_capacity_pct"],
        total_capacity=result["total_capacity_mcm"],
    )
    result["new_alert"] = alert.model_dump() if alert else None
    _cache[cache_key] = result
    return result


@router.get("/dam-level/latest")
async def get_latest_dam_prediction(
    dam_name: str = Query(default="Oued El Makhazine"),
):
    """Return last cached dam-level prediction (avoids re-running model)."""
    cache_key = f"dam_{dam_name}_30"
    if cache_key in _cache:
        return _cache[cache_key]
    # If no cache, compute fresh
    return await get_dam_level_prediction(dam_name=dam_name)


@router.get("/flood")
async def get_flood_prediction(
    seq_length: int = Query(default=30, ge=7, le=90),
):
    """
    Run Seq2Seq LSTM to predict flood probability for Larache region (7 days).
    Also triggers alert evaluation.
    """
    result = run_seq2seq_inference(seq_length=seq_length)

    alert = evaluate_flood_prediction(
        region=result["region"],
        forecast=result["forecast"],
    )
    result["new_alert"] = alert.model_dump() if alert else None
    _cache["flood"] = result
    return result


@router.get("/flood/latest")
async def get_latest_flood_prediction():
    """Return last cached flood prediction."""
    if "flood" in _cache:
        return _cache["flood"]
    return await get_flood_prediction()

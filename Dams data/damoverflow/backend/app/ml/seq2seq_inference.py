"""
Seq2Seq Inference — wraps Seq2SeqLSTM for flood probability prediction.
"""
import numpy as np
import torch
import logging
from datetime import datetime, timedelta
from typing import Dict, List

from app.ml.model_loader import load_seq2seq_model
from app.data.data_loader import generate_soil_data, get_sequence_for_seq2seq

logger = logging.getLogger(__name__)

RISK_LABELS = ["Low Risk", "Medium Risk", "High Risk"]
RISK_LEVELS = ["low", "medium", "high"]


def _synthetic_flood_forecast(n_steps: int = 7) -> np.ndarray:
    """Generate a realistic flood probability curve as fallback."""
    np.random.seed(int(datetime.now().timestamp()) % 999)
    base = np.random.uniform(0.1, 0.4)
    probs = np.clip(
        [base + 0.05 * i + np.random.normal(0, 0.03) for i in range(n_steps)],
        0.0, 1.0
    )
    return np.array(probs)


def run_seq2seq_inference(seq_length: int = 30) -> Dict:
    """
    Run Seq2Seq LSTM to produce 7-day flood probability forecast.

    Returns a dict with:
        historical_floods   — list of {date, flood_occurred, soil_moisture, groundwater}
        forecast            — list of {date, flood_probability, risk_level, risk_label}
        max_probability, overall_risk, model_mode
    """
    model, mode = load_seq2seq_model()

    # ── Historical soil data ───────────────────────────────────────────────────
    soil_df = generate_soil_data(days=60)
    historical_floods = [
        {
            "date": str(row["date"].date()),
            "flood_occurred": int(row["flood_occurred"]),
            "soil_moisture": round(float(row["soil_moisture_pct"]), 1),
            "groundwater": round(float(row["groundwater_level_m"]), 2),
        }
        for _, row in soil_df.iterrows()
    ]
    last_date = soil_df["date"].iloc[-1]

    # ── Model inference ────────────────────────────────────────────────────────
    if model is not None and mode in ("demo", "trained"):
        try:
            seq, _ = get_sequence_for_seq2seq(seq_length)
            input_tensor = torch.FloatTensor(seq).unsqueeze(0)  # [1, seq, 3]

            with torch.no_grad():
                flood_probs_tensor, risk_levels_tensor = model(input_tensor)

            flood_probs = flood_probs_tensor.squeeze().cpu().numpy()  # [7]
            risk_levels_raw = risk_levels_tensor.squeeze().cpu().numpy()  # [7, 3]

            # If in demo mode, add some "jitter" so it's not stuck at 0.5 (common for random weights)
            if mode == "demo":
                jitter = np.random.normal(0, 0.15, size=flood_probs.shape)
                flood_probs = np.clip(flood_probs + jitter, 0.05, 0.95)

            # Clamp to valid probability range
            flood_probs = np.clip(flood_probs, 0.0, 1.0)

        except Exception as e:
            logger.warning(f"Seq2Seq inference failed ({e}), using synthetic forecast.")
            flood_probs = _synthetic_flood_forecast()
            risk_levels_raw = None
            mode = "synthetic"
    else:
        flood_probs = _synthetic_flood_forecast()
        risk_levels_raw = None
        mode = "synthetic"

    # Ensure flood_probs is 1-D with 7 elements
    if hasattr(flood_probs, "__len__") and len(flood_probs) >= 7:
        flood_probs = flood_probs[:7]
    else:
        flood_probs = _synthetic_flood_forecast()

    # ── Build forecast points ──────────────────────────────────────────────────
    forecast = []
    for i, prob in enumerate(flood_probs):
        prob = float(prob)
        # Determine risk from model output or thresholds
        if risk_levels_raw is not None and len(risk_levels_raw.shape) == 2:
            risk_idx = int(np.argmax(risk_levels_raw[i]))
        else:
            risk_idx = 2 if prob > 0.7 else (1 if prob > 0.4 else 0)

        forecast.append({
            "date": str((last_date + timedelta(days=i + 1)).date()),
            "flood_probability": round(prob, 3),
            "risk_level": RISK_LEVELS[risk_idx],
            "risk_label": RISK_LABELS[risk_idx],
        })

    max_prob = max(p["flood_probability"] for p in forecast)
    if max_prob > 0.7:
        overall_risk = "critical"
    elif max_prob > 0.5:
        overall_risk = "high"
    elif max_prob > 0.3:
        overall_risk = "medium"
    else:
        overall_risk = "low"

    return {
        "region": "Larache",
        "historical_floods": historical_floods,
        "forecast": forecast,
        "max_probability": round(max_prob, 3),
        "overall_risk": overall_risk,
        "model_mode": mode,
        "generated_at": datetime.utcnow().isoformat(),
    }

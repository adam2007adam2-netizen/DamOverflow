"""
Data loader — reads dam_dataset_clean.csv and generates mock sensor streams.
The CSV has columns: date, water_level_m, inflow_m3s, outflow_m3s, precipitation_mm, temperature_c, dam_name
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
import logging

from app.config import DATASET_PATH, PRIMARY_DAMS

logger = logging.getLogger(__name__)

# ── Singleton cache ────────────────────────────────────────────────────────────
_dam_df: Optional[pd.DataFrame] = None
_flood_df: Optional[pd.DataFrame] = None


def load_dam_dataset() -> pd.DataFrame:
    """Load and cache the dam CSV dataset."""
    global _dam_df
    if _dam_df is not None:
        return _dam_df

    if not DATASET_PATH.exists():
        logger.warning(f"Dataset not found at {DATASET_PATH}. Generating synthetic data.")
        _dam_df = _generate_synthetic_dam_data()
        return _dam_df

    try:
        df = pd.read_csv(DATASET_PATH, parse_dates=["date"])
        df.sort_values(["dam_name", "date"], inplace=True)
        df.reset_index(drop=True, inplace=True)
        _dam_df = df
        logger.info(f"Loaded {len(df)} records from {DATASET_PATH}")
        return _dam_df
    except Exception as e:
        logger.error(f"Failed to load dataset: {e}")
        _dam_df = _generate_synthetic_dam_data()
        return _dam_df


def get_dam_history(dam_name: str, days: int = 60) -> pd.DataFrame:
    """Return the last `days` of records for a given dam."""
    df = load_dam_dataset()
    dam_df = df[df["dam_name"] == dam_name].copy()
    if dam_df.empty:
        # Fallback: pick first available dam
        dam_df = df[df["dam_name"] == df["dam_name"].iloc[0]].copy()
    cutoff = dam_df["date"].max() - timedelta(days=days)
    return dam_df[dam_df["date"] >= cutoff].reset_index(drop=True)


def get_available_dams() -> List[str]:
    """Return list of unique dam names in the dataset."""
    df = load_dam_dataset()
    return sorted(df["dam_name"].unique().tolist())


def get_latest_sensor_snapshot(dam_name: str = "Oued El Makhazine") -> Dict:
    """
    Return the most recent sensor reading for a dam as a dict.
    Keys: water_level_m, inflow_m3s, outflow_m3s, precipitation_mm, temperature_c
    """
    df = load_dam_dataset()
    dam_df = df[df["dam_name"] == dam_name]
    if dam_df.empty:
        dam_df = df
    row = dam_df.iloc[-1]
    return {
        "water_level_m": float(row["water_level_m"]),
        "inflow_m3s": float(row["inflow_m3s"]),
        "outflow_m3s": float(row["outflow_m3s"]),
        "precipitation_mm": float(row["precipitation_mm"]),
        "temperature_c": float(row["temperature_c"]),
        "date": str(row["date"].date()),
    }


def generate_soil_data(days: int = 60) -> pd.DataFrame:
    """
    Generate synthetic soil/flood data for the Larache region.
    Uses seasonal patterns matching ML.py's FloodDataCollector.
    """
    global _flood_df
    if _flood_df is not None and len(_flood_df) >= days:
        return _flood_df.tail(days).reset_index(drop=True)

    end = datetime.now()
    start = end - timedelta(days=max(days, 365))
    dates = pd.date_range(start=start, end=end, freq="D")
    n = len(dates)

    np.random.seed(123)
    seasonal_moisture = 40 + 20 * np.sin(np.linspace(0, 4 * np.pi, n))
    soil_moisture = np.clip(seasonal_moisture + np.random.normal(0, 5, n), 0, 100)
    soil_saturation = np.clip(soil_moisture * 0.9 + np.random.normal(0, 3, n), 0, 100)
    groundwater = 5 - 3 * np.sin(np.linspace(0, 4 * np.pi, n)) + np.random.normal(0, 0.3, n)

    flood_events = np.zeros(n)
    flood_conditions = (soil_saturation > 85) & (soil_moisture > 80) & (groundwater < 2)
    flood_events[flood_conditions] = 1

    _flood_df = pd.DataFrame({
        "date": dates,
        "soil_moisture_pct": soil_moisture,
        "soil_saturation_pct": soil_saturation,
        "groundwater_level_m": groundwater,
        "flood_occurred": flood_events,
        "region": "Larache",
    })
    return _flood_df.tail(days).reset_index(drop=True)


def get_sequence_for_tft(dam_name: str, seq_length: int = 30) -> np.ndarray:
    """
    Return a (seq_length, 5) numpy array for TFT inference.
    Features: water_level_m, inflow_m3s, outflow_m3s, precipitation_mm, temperature_c
    """
    from sklearn.preprocessing import MinMaxScaler
    df = get_dam_history(dam_name, days=seq_length + 10)
    features = ["water_level_m", "inflow_m3s", "outflow_m3s", "precipitation_mm", "temperature_c"]
    data = df[features].values.astype(np.float32)
    scaler = MinMaxScaler()
    scaled = scaler.fit_transform(data)
    return scaled[-seq_length:], scaler


def get_sequence_for_seq2seq(seq_length: int = 30):
    """
    Return a (seq_length, 3) numpy array for Seq2Seq inference.
    Features: soil_moisture_pct, soil_saturation_pct, groundwater_level_m
    """
    from sklearn.preprocessing import MinMaxScaler
    df = generate_soil_data(days=seq_length + 10)
    features = ["soil_moisture_pct", "soil_saturation_pct", "groundwater_level_m"]
    data = df[features].values.astype(np.float32)
    scaler = MinMaxScaler()
    scaled = scaler.fit_transform(data)
    return scaled[-seq_length:], scaler


# ── Synthetic fallback ─────────────────────────────────────────────────────────

def _generate_synthetic_dam_data() -> pd.DataFrame:
    """Generates synthetic dam data matching ML.py's DamDataCollector output."""
    dams = {
        "Oued El Makhazine": {"lat": 35.08, "lon": -5.92},
        "Al Wahda": {"lat": 34.75, "lon": -5.35},
        "Bin El Ouidane": {"lat": 32.08, "lon": -6.47},
    }
    end = datetime.now()
    start = end - timedelta(days=730)
    dates = pd.date_range(start=start, end=end, freq="D")
    n = len(dates)
    all_dfs = []
    for i, dam_name in enumerate(dams):
        np.random.seed(42 + i)
        seasonal = 30 + 10 * np.sin(np.linspace(0, 4 * np.pi, n))
        water_level = seasonal + np.random.normal(0, 0.5, n)
        inflow = np.maximum(np.gradient(water_level) * 100 + np.random.normal(0, 5, n), 0)
        outflow = np.maximum(inflow * 0.6 + np.random.normal(0, 3, n), 0)
        precip = np.maximum(5 + 15 * np.sin(np.linspace(0, 4 * np.pi, n)) + np.random.normal(0, 2, n), 0)
        temp = 20 + 10 * np.sin(np.linspace(0, 4 * np.pi, n))
        all_dfs.append(pd.DataFrame({
            "date": dates, "water_level_m": water_level,
            "inflow_m3s": inflow, "outflow_m3s": outflow,
            "precipitation_mm": precip, "temperature_c": temp,
            "dam_name": dam_name,
        }))
    return pd.concat(all_dfs, ignore_index=True)

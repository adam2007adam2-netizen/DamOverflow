import os
from pathlib import Path

# Base directory of the project
BASE_DIR = Path(__file__).resolve().parent.parent

# Dataset path — the CSV from the user's workspace
DATASET_PATH = Path(r"C:\Users\PC\Dams data\test\dam_dataset_clean.csv")

# ML model weights (if trained and saved)
TFT_MODEL_PATH = BASE_DIR / "models" / "tft_dam_model.pth"
SEQ2SEQ_MODEL_PATH = BASE_DIR / "models" / "seq2seq_flood_model.pth"

# WebSocket broadcast interval (seconds)
SENSOR_UPDATE_INTERVAL = 3

# Alert threshold: 70% of dam capacity
ALERT_CAPACITY_THRESHOLD = 0.70

# Dam total capacities (MCM)
DAM_CAPACITIES = {
    "Oued El Makhazine": 120.0,
    "Al Wahda": 3800.0,
    "Bin El Ouidane": 1384.0,
    "Three Gorges": 39300.0,
    "Aswan": 162000.0,
    "Hoover": 35200.0,
    "Itaipu": 29000.0,
}

# Primary dams for Larache/Morocco region
PRIMARY_DAMS = ["Oued El Makhazine", "Al Wahda", "Bin El Ouidane"]

# Alert configurable broadcast radius (km)
DEFAULT_ALERT_RADIUS_KM = 25.0

# CORS origins
CORS_ORIGINS = [
    "http://localhost:5173",
    "http://localhost:3000",
    "http://localhost:8080",
    "http://localhost:8000",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:8080",
    "http://127.0.0.1:8000",
]

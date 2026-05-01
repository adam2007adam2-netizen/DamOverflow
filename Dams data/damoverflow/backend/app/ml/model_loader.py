"""
ML Model Loader — loads TemporalFusionTransformer and Seq2SeqLSTM from ML.py.
If trained weights (.pth) are not found, runs in demo mode with random weights.
"""
import sys
import torch
import logging
from pathlib import Path

from app.config import TFT_MODEL_PATH, SEQ2SEQ_MODEL_PATH

logger = logging.getLogger(__name__)

# Add ML.py directory to path so we can import the model classes directly
ML_PY_DIR = Path(r"C:\Users\PC\Dams data")
if str(ML_PY_DIR) not in sys.path:
    sys.path.insert(0, str(ML_PY_DIR))

# ── Singletons ─────────────────────────────────────────────────────────────────
_tft_model = None
_seq2seq_model = None
_tft_mode = "demo"
_seq2seq_mode = "demo"

# Model hyperparams (must match ML.py training config)
TFT_CONFIG = {
    "input_dim": 5,       # water_level_m, inflow, outflow, precipitation, temperature
    "hidden_dim": 128,
    "num_heads": 8,
    "num_layers": 3,
    "dropout": 0.1,
    "pred_length": 7,
}

SEQ2SEQ_CONFIG = {
    "input_dim": 3,       # soil_moisture, soil_saturation, groundwater
    "hidden_dim": 64,
    "num_layers": 2,
    "dropout": 0.2,
    "pred_length": 7,
}


def _import_model_classes():
    """Dynamically import model classes from ML.py."""
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "ML", ML_PY_DIR / "ML.py"
        )
        ml_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ml_module)
        return ml_module.TemporalFusionTransformer, ml_module.Seq2SeqLSTM
    except Exception as e:
        logger.error(f"Failed to import ML.py: {e}")
        return None, None


def load_tft_model():
    """Load or initialise the TFT model."""
    global _tft_model, _tft_mode

    if _tft_model is not None:
        return _tft_model, _tft_mode

    TFT, _ = _import_model_classes()
    if TFT is None:
        logger.error("TFT class unavailable. Predictions will be synthetic.")
        _tft_mode = "synthetic"
        return None, "synthetic"

    model = TFT(**TFT_CONFIG)
    model.eval()

    if TFT_MODEL_PATH.exists():
        try:
            state = torch.load(TFT_MODEL_PATH, map_location="cpu")
            model.load_state_dict(state)
            _tft_mode = "trained"
            logger.info("TFT model loaded from weights.")
        except Exception as e:
            logger.warning(f"Could not load TFT weights: {e}. Using demo mode.")
            _tft_mode = "demo"
    else:
        _tft_mode = "demo"
        logger.info("No TFT weights found — running in demo mode (random weights).")

    _tft_model = model
    return _tft_model, _tft_mode


def load_seq2seq_model():
    """Load or initialise the Seq2Seq LSTM model."""
    global _seq2seq_model, _seq2seq_mode

    if _seq2seq_model is not None:
        return _seq2seq_model, _seq2seq_mode

    _, Seq2Seq = _import_model_classes()
    if Seq2Seq is None:
        logger.error("Seq2Seq class unavailable. Predictions will be synthetic.")
        _seq2seq_mode = "synthetic"
        return None, "synthetic"

    model = Seq2Seq(**SEQ2SEQ_CONFIG)
    model.eval()

    if SEQ2SEQ_MODEL_PATH.exists():
        try:
            state = torch.load(SEQ2SEQ_MODEL_PATH, map_location="cpu")
            model.load_state_dict(state)
            _seq2seq_mode = "trained"
            logger.info("Seq2Seq model loaded from weights.")
        except Exception as e:
            logger.warning(f"Could not load Seq2Seq weights: {e}. Using demo mode.")
            _seq2seq_mode = "demo"
    else:
        _seq2seq_mode = "demo"
        logger.info("No Seq2Seq weights found — running in demo mode (random weights).")

    _seq2seq_model = model
    return _seq2seq_model, _seq2seq_mode

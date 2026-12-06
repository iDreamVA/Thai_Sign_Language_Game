from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MODEL_DIR = PROJECT_ROOT / 'bundle' / 'tsl51_finger_geometry_bundle'
WINDOW_SECONDS = 2.0
PREDICT_EVERY = 0.3
GAP_RESET = 0.6

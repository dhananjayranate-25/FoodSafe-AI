from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = ROOT / "backend" / "model"
DATA_DIR = ROOT / "backend" / "data"
RUNTIME_DIR = ROOT / "runtime"
RUNTIME_DIR.mkdir(exist_ok=True)
DB_PATH = RUNTIME_DIR / "foodsafe.db"

MODEL_BUNDLE = MODEL_DIR / "final_noncompliance_model_bundle.joblib"
FEATURE_STORE = DATA_DIR / "prediction_features.csv"
CURRENT_RANKING = DATA_DIR / "current_establishment_ranking.csv"
TEST_RANKING = MODEL_DIR / "risk_ranking.csv"
METRICS = MODEL_DIR / "metrics.json"
TOPK = MODEL_DIR / "topk.json"
SHAP_GLOBAL = MODEL_DIR / "shap_global_feature_importance.csv"
MANIFEST = MODEL_DIR / "model_manifest.json"

PROJECT_NAME = "FoodSafe AI"
MODEL_VERSION = "RF-NC-v1.0"

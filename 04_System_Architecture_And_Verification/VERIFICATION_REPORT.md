# FoodSafe AI — Verification Report

Verification date: 2026-09-30

## Checks passed

- Python backend compiled successfully.
- Frontend JavaScript passed `node --check` syntax validation.
- FastAPI TestClient health endpoint passed.
- Static frontend root returned HTTP 200.
- Live Uvicorn server started successfully on localhost and served `/` and `/api/health`.
- Establishment search passed.
- Real model inference passed.
- Real Platt calibration passed.
- Real SHAP local explanation passed.
- Recommendation generation passed.
- Priority queue endpoint passed.
- Inspector capacity planner passed.
- Global SHAP endpoint returned all 25 raw features.
- Out-of-time evaluation endpoint passed.
- Inspector feedback persistence passed.
- Audit trail endpoint passed.
- Candidate retraining workflow passed with real hyperparameter search, candidate fitting, future holdout evaluation and candidate artifact creation.
- ZIP archive integrity test passed with `unzip -t`.

## Important model-artifact note

The original Notebook 04B `.joblib` file was not available as a directly materializable file in the supplied conversation/library artifacts. Therefore the included deployable bundle is a **reconstructed deployment bundle** generated from the supplied `ml_prediction_snapshots.csv`, using the documented 25-feature contract, locked Random Forest configuration, target definition and 0.49 operating threshold.

This package also preserves the authoritative 04B midsem benchmark values in the frontend:

- Precision: 49.18%
- Recall: 48.39%
- F1: 48.78%
- ROC-AUC: 0.6641
- PR-AUC/AP: 0.4791
- Brier: 0.2178

For exact 04B model parity, replace:

`backend/model/final_noncompliance_model_bundle.joblib`

with the exact bundle produced by Notebook 04B. The application automatically loads the replacement bundle on restart and recomputes the live establishment ranking from it.

## Candidate learning safety

Inspector feedback does not immediately mutate the active model. Candidate retraining creates a separate candidate artifact and evaluates it on a future holdout. Promotion is controlled separately and requires explicit quality gates.

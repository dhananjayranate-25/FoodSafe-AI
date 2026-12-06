# Section 02: Model Training, Calibration & Explainability (`RF-NC-v1.0`)

## 1. Training Pipeline ([`scripts/bootstrap_model.py`](../scripts/bootstrap_model.py))
1. **Preprocessing (`ColumnTransformer`):**
   - **Numerical branch (23 features):** `SimpleImputer(strategy='median', add_indicator=True)` followed by `StandardScaler()`.
   - **Categorical branch (`facility_category`, `Zip`):** `SimpleImputer(strategy='most_frequent')` followed by `OneHotEncoder(handle_unknown='ignore')`.
2. **Classifier Architecture (`RF-NC-v1.0`):**
   - `RandomForestClassifier(n_estimators=200, max_depth=12, min_samples_split=5, min_samples_leaf=4, max_features='sqrt', class_weight=None, random_state=42)`
   - Operating decision threshold fixed at **`0.49`**.
3. **Probability Calibration (3-Fold Out-of-Fold Platt Sigmoid):**
   - Generates out-of-fold raw RF probabilities via `StratifiedKFold(n_splits=3, shuffle=True, random_state=42)`.
   - Converts probabilities to clipped log-odds (`logit(p) = ln(clip(p, 1e-6, 1-1e-6) / (1 - clip(p)))`).
   - Fits a `LogisticRegression(max_iter=1000, random_state=42)` Platt calibrator so `risk_score_0_100 = calibrated_probability * 100`.
4. **Saved Deployment Artifacts (`backend/model/` &amp; [`./artifacts/`](./artifacts)):**
   - [`../backend/model/final_noncompliance_model_bundle.joblib`](../backend/model/final_noncompliance_model_bundle.joblib) (pipeline, calibrator, 25-feature schema, `0.49` threshold)
   - [`artifacts/metrics.json`](./artifacts/metrics.json), [`artifacts/topk.json`](./artifacts/topk.json), [`artifacts/model_manifest.json`](./artifacts/model_manifest.json), [`artifacts/shap_global_feature_importance.csv`](./artifacts/shap_global_feature_importance.csv), [`artifacts/current_dashboard_summary.json`](./artifacts/current_dashboard_summary.json)

## 2. Out-of-Time Test Performance (`2025-2026`, `25,453` Inspections)
Verified directly via `backend/app/main.py` (`evaluate_model()` & `model_manifest.json`):
- **Live Bundle Evaluation (`evaluate_model()` @ `0.49`):**
  - Precision: **49.94%** | Recall: **44.25%** | F1: **46.92%**
  - ROC-AUC: **0.6632** | PR-AUC (`average_precision`): **0.4868** | Brier Score: **0.2162**
  - Confusion Matrix: `[[12394, 4012], [5044, 4003]]`
- **Global SHAP Top Risk Predictors (`backend/model/shap_global_feature_importance.csv`):**
  - Top drivers include `failure_streak` (`0.0168`), `hist_pass_count` (`0.0149`), `hist_critical_item_count` (`0.0129`), `days_since_last_inspection` (`0.0113`), `hist_violation_item_count` (`0.0099`), and `hist_inspection_count` (`0.0095`).
  - Local per-establishment explanations are computed at runtime via `shap.TreeExplainer` in [`backend/app/shap_service.py`](../backend/app/shap_service.py).

## 3. Closed-Loop Candidate Retraining ([`backend/app/learning_service.py`](../backend/app/learning_service.py))
- Field outcomes submitted to `POST /api/feedback` accumulate in SQLite `inspector_feedback`.
- Retraining unlocks once `total >= 10` labeled outcomes exist and writes a **separate** `'CANDIDATE'` `.joblib` artifact without altering the live production model.
- Promotion (`POST /api/model/promote/{version}`) enforces explicit validation gates (`precision >= 0.40`, `recall >= 0.40`, `f1 >= 0.4878`, `average_precision >= 0.45`).

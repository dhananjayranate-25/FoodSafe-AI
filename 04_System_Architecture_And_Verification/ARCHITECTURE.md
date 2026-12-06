# FoodSafe AI — Implementation Architecture

## 1. Completed ML foundation

The application starts from the already prepared point-in-time Chicago Food Inspections ML package. The current operational branch is target_non_compliant = Fail OR Pass with Conditions, with a 25-feature contract, temporal evaluation, Random Forest, Platt calibration, risk scoring and SHAP.

## 2. Runtime architecture

React-style single-page frontend (zero-build HTML/JS for immediate local use)
→ FastAPI
→ saved Random Forest bundle
→ feature store
→ SHAP TreeExplainer
→ recommendation rules
→ SQLite audit/feedback store.

The frontend never executes notebooks.

## 3. Real-time analysis

`POST /api/analyze` creates a run ID and executes the actual inference pipeline in a background thread. `/api/analyze/{run_id}/events` exposes server-sent events for:

1. feature validation
2. Random Forest inference
3. probability calibration
4. risk scoring
5. priority ranking
6. SHAP local explanation
7. recommendation generation

The displayed duration for each stage is produced by the backend rather than a timer.

## 4. Decision support

The priority planner converts inspector capacity into a queue. The recommendation layer uses historical feature evidence and model explanations to suggest inspection focus areas. It does not declare a legal safe/unsafe status.

## 5. Human-in-the-loop learning

Inspector feedback is stored. A candidate retraining workflow becomes available after enough labelled feedback. Candidate training is evaluated on a future holdout and saved separately. The active model is never silently replaced.

## 6. Production evolution

SQLite/file store are the zero-friction local implementation. The service boundary is ready to move the persistence layer to MySQL and the UI to React/Node without changing the ML contract.

<div align="center">

<img src="assets/foodsafe_hero.gif" alt="FoodSafe AI — Explainable ML Food Safety Intelligence Platform" width="100%" />

<br/><br/>

![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.6.1-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white)
![SHAP](https://img.shields.io/badge/Explainability-TreeSHAP-06B6D4?style=for-the-badge)
![SQLite](https://img.shields.io/badge/Database-SQLite3%20(9%20Tables)-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![ROC-AUC](https://img.shields.io/badge/Out--of--Time%20ROC--AUC-0.6632-10B981?style=for-the-badge)

**An Explainable, Calibrated Machine Learning Decision-Support Platform for Risk-Based Food Safety Inspection Prioritization, Route Dispatch, and Statutory FSSAI RBIS Benchmarking.**

[Dataset & Features](./01_Dataset_And_Feature_Engineering/README.md) · [Model Training & SHAP](./02_Model_Training_And_Calibration/README.md) · [FSSAI Benchmark](./03_FSSAI_Baseline_And_Evaluation/README.md) · [Architecture & APIs](./04_System_Architecture_And_Verification/ARCHITECTURE.md)

</div>

---

## Why FoodSafe AI?

Food safety authorities oversee tens of thousands of restaurants, bakeries, and grocery facilities with strictly limited field inspectors. Traditional scheduling relies either on fixed calendar cycles or deterministic scoring rules such as India's **FSSAI Risk-Based Inspection System (RBIS)** ($N = R_i \times Pri \times V \times M$), which assigns uniform weights across broad facility classes.

On **`25,453` unseen out-of-time inspections (`2025–2026`, `35.54%` violation base rate)**, statutory FSSAI RBIS yields an **ROC-AUC of `0.5252`** and **`8,836` false positives**. **FoodSafe AI (`RF-NC-v1.0`)** learns longitudinal compliance patterns from **25 strictly leakage-free prior features**, raises **ROC-AUC to `0.6632`**, cuts false positives by more than half to **`4,012`**, reaches **`68.11%` precision in the Top-1% riskiest facilities (`1.92x` lift)**, and explains every risk score using **SHAP TreeExplainer**.

---

## Live Inference & Explainability Pipeline

<div align="center">
<img src="assets/foodsafe_pipeline.gif" alt="FoodSafe AI End-to-End Inference Pipeline" width="100%" />
</div>

---

## Repository Organization (Section-by-Section)

| Folder / Module | Purpose & Key Contents |
| :--- | :--- |
| **[`01_Dataset_And_Feature_Engineering/`](./01_Dataset_And_Feature_Engineering/README.md)** | Longitudinal dataset coverage (`129,151` snapshots, `26,304` establishments), leakage-free splits, 25-feature contract, and 50-row GitHub-viewable CSV samples (`dataset_sample_50rows.csv`, `targets_sample_50rows.csv`). |
| **[`02_Model_Training_And_Calibration/`](./02_Model_Training_And_Calibration/README.md)** | `ColumnTransformer` + `RandomForestClassifier` (`200` trees, depth `12`), 3-fold out-of-fold Platt calibration (`RF-NC-v1.0`), TreeSHAP importance, and closed-loop retraining safety gates. |
| **[`03_FSSAI_Baseline_And_Evaluation/`](./03_FSSAI_Baseline_And_Evaluation/README.md)** | Statutory FSSAI RBIS ($N = R_i \times Pri \times V \times M$) formulation, reference `baseline_fssai.py`, threshold comparisons, and 4 high-resolution benchmark PNG charts (`./charts/`). |
| **[`04_System_Architecture_And_Verification/`](./04_System_Architecture_And_Verification/ARCHITECTURE.md)** | System architecture, REST API docs, frontend feature catalog, deployment notes, and forensic verification reports. |
| **[`backend/`](./backend/app/main.py)** | FastAPI server (`40+` endpoints, SSE telemetry), ML inference (`model_service.py`), TreeSHAP (`shap_service.py`), recommendations (`recommendation_service.py`), FSSAI comparator (`fssai_baseline.py`), MLOps (`learning_service.py`), 9-table SQLite DB (`db.py`), model bundle (`.joblib`), and CSV stores. |
| **[`frontend/`](./frontend/app.js)** | Zero-build 17-view Vanilla HTML/CSS/ES6 JS Single-Page Application with interactive SHAP drawers, What-If Simulator, SVG GIS route maps, and FSSAI Threshold Lab. |
| **[`scripts/`](./scripts/bootstrap_model.py)** | Dataset & model builder (`bootstrap_model.py`), smoke check (`verify_system.py`), and forensic audit runners. |

---

## Benchmark Performance (`25,453` Out-of-Time Inspections, `2025–2026`)

| Strategy / Model | ROC-AUC | PR-AUC | Precision | Recall | F1 Score | False Positives |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Statutory FSSAI RBIS Baseline (`N >= 9.0`)** | `0.5252` | `0.3683` | `37.20%` | `57.86%` | `45.29%` | `8,836` |
| **FoodSafe AI Active (`RF-NC-v1.0 @ thr=0.49`)** | **`0.6632`** | **`0.4868`** | **`49.94%`** | `44.25%` | `46.92%` | **`4,012`** *(cut >50%)* |
| **FoodSafe AI Balanced-F1 (`thr=0.36`)** | `0.6632` | `0.4868` | `42.76%` | **`83.99%`** | **`56.67%`** | `10,172` |
| **FoodSafe AI High-Recall (`thr=0.32`)** | `0.6632` | `0.4868` | `40.91%` | **`89.72%`** | `56.20%` | — |
| **FoodSafe AI Precision Strike Tier (Top-10 / Top-25)** | — | — | **`90.00%` / `84.00%`** | — | — | High-Confidence Dispatch |

<div align="center">
<table>
<tr>
<td width="50%"><img src="03_FSSAI_Baseline_And_Evaluation/charts/chart1_metrics_benchmark.png" alt="Metrics Benchmark: FSSAI RBIS vs FoodSafe AI" width="100%"/></td>
<td width="50%"><img src="03_FSSAI_Baseline_And_Evaluation/charts/chart2_topk_precision.png" alt="Top-K Precision and Lift Curve" width="100%"/></td>
</tr>
</table>
</div>

---

## 4-Layer System Architecture

```mermaid
flowchart LR
    UI["17-View Zero-Build SPA<br/>frontend/app.js"] <-->|"REST JSON & 400ms Polling / SSE"| API["FastAPI Gateway & Pydantic DTOs<br/>backend/app/main.py"]
    API --> ML["ML & Analytics Core<br/>model_service.py + shap_service.py"]
    API --> OPS["Recommendations, FSSAI & MLOps<br/>recommendation_service + fssai_baseline + learning_service"]
    ML <--> ART["final_noncompliance_model_bundle.joblib<br/>prediction_features.csv (129,151 rows)"]
    API <--> DB[("SQLite3 Database (9 Tables)<br/>runtime/foodsafe.db")]
```

<details>
<summary><b>Explore Full Platform Capabilities & 17 Interactive UI Modules (Click to expand)</b></summary>

1. **Operations (6 Views):** Executive Command Dashboard (`26,304` scored establishments in `0.461s`), Priority Dispatch Queue 2.0, Inspector Workboard, Establishment 360 Decision View (with TreeSHAP drivers, peer context, and feature deltas), Multi-Day SVG GIS Route Planner, and Inspector Override Log.
2. **Intelligence (5 Views):** Live AI Pipeline Runner (`POST /api/analyze`), Non-Destructive What-If Scenario Simulator (`/api/scenario/simulate`), Risk Spike Detector, Violation Hotspot Analytics, and Statutory FSSAI RBIS vs. FoodSafe AI Interactive Threshold Lab (`0.30–0.76`).
3. **Governance & MLOps (6 Views):** Field Outcome & Photo/PDF Evidence Uploader (`runtime/evidence/`), Model Performance & Error Confusion Matrix Center, Data Lineage Tracker, Ground-Truth Feedback Capture (`>= 10` threshold), Candidate Retraining Console, and 4-Metric Promotion Gate (`precision >= 0.40`, `recall >= 0.40`, `f1 >= 0.4878`, `average_precision >= 0.45`) with Immutable Audit Logs.

</details>

---

## Quick Start (Local Setup & Verification)

### 1. Install & Run (Windows / Cross-Platform)

```powershell
# Clone repository
git clone https://github.com/dhananjayranate-25/FoodSafe-AI.git
cd FoodSafe-AI

# Create virtual environment (Python 3.11 recommended, scikit-learn==1.6.1)
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Launch FastAPI + Frontend SPA on Port 8000
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

- **Windows One-Click Launcher:** Double-click [`RUN_FOODSAFE_AI_WINDOWS.bat`](./RUN_FOODSAFE_AI_WINDOWS.bat) or [`start_windows.bat`](./start_windows.bat)
- **Docker Compose:** `docker compose up --build`
- **Access Endpoints:**
  - Web Dashboard SPA: `http://127.0.0.1:8000`
  - Interactive OpenAPI / Swagger Docs: `http://127.0.0.1:8000/docs` *(pre-filled with valid sample IDs such as `LIC_2522733`)*
  - Health JSON: `http://127.0.0.1:8000/api/health`

### 2. Re-Train & Verify System

```powershell
# Verify health, model inference, SHAP, FSSAI comparator, and routes
.\.venv\Scripts\python.exe scripts/verify_system.py

# Re-run full feature engineering + Random Forest + 3-fold Platt calibration (requires raw snapshot CSV)
.\.venv\Scripts\python.exe scripts/bootstrap_model.py
```

---

<div align="center">
<sub>Built with Python, FastAPI, scikit-learn, TreeSHAP, SQLite3 & Vanilla JavaScript · Authored by Dhananjay Ranate</sub>
</div>

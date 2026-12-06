<div align="center">

<img src="assets/foodsafe_hero.gif" alt="FoodSafe AI — Explainable ML Food Safety Intelligence Platform" width="100%" />

<br/><br/>

![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.6.1-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white)
![TreeSHAP](https://img.shields.io/badge/Explainability-TreeSHAP-06B6D4?style=for-the-badge)
![SQLite3](https://img.shields.io/badge/SQLite3-9%20Tables-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![ROC-AUC](https://img.shields.io/badge/Out--of--Time%20ROC--AUC-0.6632-10B981?style=for-the-badge)

<h3>Risk-Based Food Safety Inspection Prioritization, TreeSHAP Explainability, GIS Dispatch &amp; FSSAI RBIS Benchmarking</h3>

<p>
  <a href="#-live-explainability--what-if-showcase">Live SHAP Demo</a> &nbsp;&bull;&nbsp;
  <a href="#-statutory-fssai-rbis-vs-foodsafe-ai">FSSAI Benchmark</a> &nbsp;&bull;&nbsp;
  <a href="#-end-to-end-inference-pipeline">ML Pipeline</a> &nbsp;&bull;&nbsp;
  <a href="#-repository-blueprint">Folder Map</a> &nbsp;&bull;&nbsp;
  <a href="#-system-architecture--workflows">Architecture</a> &nbsp;&bull;&nbsp;
  <a href="#-quick-start">Quick Start</a>
</p>

</div>

---

> [!IMPORTANT]
> **Real-World Regulatory Impact on `25,453` Unseen Out-of-Time Inspections (`2025–2026`, `35.54%` Base Rate):**
> Static statutory rules (**FSSAI RBIS**) achieve only **`0.5252` ROC-AUC** and flood inspection teams with **`8,836` false positives**. **FoodSafe AI (`RF-NC-v1.0` + 3-Fold Platt Calibration)** raises **ROC-AUC to `0.6632`**, cuts wasted inspections by **more than 50% (`4,012` FP)**, delivers **`68.11%` precision in the Top-1% tier (`1.92x` lift)**, and reaches **`83.99%` recall** at balanced threshold `0.36`.

---

## Old Inspection Paradigm vs. FoodSafe AI

<table>
<tr>
<th width="50%">Legacy Statutory Matrix (FSSAI RBIS: N = Rᵢ × Pri × V × M)</th>
<th width="50%">FoodSafe AI Engine (RF-NC-v1.0 + Platt + TreeSHAP)</th>
</tr>
<tr>
<td>

- Assigns broad **identical category scores** to entire establishment classes
- Ignores **failure streaks**, **rolling 6/12/24-month violation velocity**, and **inspection gaps**
- `0.5252` ROC-AUC &mdash; barely above random chance on unseen inspections
- Generates **`8,836` false positives**, wasting scarce inspector field hours
- Black-box scores without facility-level remediation guidance

</td>
<td>

- Learns longitudinal patterns across **`129,151` snapshots** &amp; **`26,304` facilities**
- Strict **25 leakage-free prior features** (no current-visit leakage)
- **`0.6632` ROC-AUC** (`0.4868` PR-AUC) &amp; **`90.00%` Top-10 Strike Precision**
- Cuts false alerts down to **`4,012`**, freeing field capacity for dangerous kitchens
- Live **TreeSHAP Waterfall** + **What-If Remediation Simulator** + **SVG GIS Routes**

</td>
</tr>
</table>

---

## Live Explainability & What-If Showcase

Inspectors can run live analysis on any establishment (`POST /api/analyze`), review exact local **SHAP TreeExplainer** feature attributions, and run **non-destructive counterfactual simulations** (`POST /api/scenario/simulate`) to test how fixing recurring violations lowers risk probability in real time:

<div align="center">
<img src="assets/shap_waterfall_demo.gif" alt="Live Risk Gauge, SHAP TreeExplainer Attribution & What-If Remediation Simulation" width="100%" />
</div>

---

## End-to-End Inference Pipeline

<div align="center">
<img src="assets/foodsafe_pipeline.gif" alt="FoodSafe AI 5-Stage Leakage-Free Inference Pipeline" width="100%" />
</div>

---

## Statutory FSSAI RBIS vs. FoodSafe AI

### 1. Out-of-Time Evaluation Metrics (`25,453` Test Rows, `2025–2026`)

| Operating Mode / Baseline | Threshold | ROC-AUC | PR-AUC | Precision | Recall | F1 Score | False Positives |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Statutory FSSAI RBIS (`N >= 9.0`)** | Statutory | `0.5252` | `0.3683` | `37.20%` | `57.86%` | `45.29%` | `8,836` |
| **FoodSafe AI — Active Deployment** | `0.49` | **`0.6632`** | **`0.4868`** | **`49.94%`** | `44.25%` | `46.92%` | **`4,012`** |
| **FoodSafe AI — Balanced F1 Mode** | `0.36` | `0.6632` | `0.4868` | `42.76%` | **`83.99%`** | **`56.67%`** | `10,172` |
| **FoodSafe AI — High-Recall Safety** | `0.32` | `0.6632` | `0.4868` | `40.91%` | **`89.72%`** | `56.20%` | — |
| **FoodSafe AI — Precision Strike Tier** | Top-10 / `0.75+` | — | — | **`90.00%` / `83.33%`** | — | — | Ultra-Targeted |

### 2. Visual Benchmark Suite ([`03_FSSAI_Baseline_And_Evaluation/charts/`](./03_FSSAI_Baseline_And_Evaluation/charts))

<div align="center">
<table>
<tr>
<td width="50%" align="center">
  <b>Head-to-Head Metrics Benchmark</b><br/>
  <img src="03_FSSAI_Baseline_And_Evaluation/charts/chart1_metrics_benchmark.png" alt="Metrics Benchmark" width="100%" />
</td>
<td width="50%" align="center">
  <b>Top-K Priority Precision &amp; Lift Curve</b><br/>
  <img src="03_FSSAI_Baseline_And_Evaluation/charts/chart2_topk_precision.png" alt="Top-K Precision Lift" width="100%" />
</td>
</tr>
<tr>
<td width="50%" align="center">
  <b>Operating Threshold Optimization (`0.30–0.76`)</b><br/>
  <img src="03_FSSAI_Baseline_And_Evaluation/charts/chart3_threshold_optimization.png" alt="Threshold Optimization" width="100%" />
</td>
<td width="50%" align="center">
  <b>Confusion Matrices: FSSAI vs. FoodSafe AI</b><br/>
  <img src="03_FSSAI_Baseline_And_Evaluation/charts/chart4_confusion_matrices.png" alt="Confusion Matrices" width="100%" />
</td>
</tr>
</table>
</div>

---

## Repository Blueprint

Every core pillar of the project is cleanly separated into dedicated documentation folders and modular runtime code:

```text
FoodSafe-AI/
├── 01_Dataset_And_Feature_Engineering/   # Data dictionary, splits, & 50-row GitHub-viewable CSV previews
├── 02_Model_Training_And_Calibration/     # RF-NC-v1.0 pipeline, 3-fold Platt scaling, SHAP & JSON/CSV artifacts
├── 03_FSSAI_Baseline_And_Evaluation/      # FSSAI RBIS code (baseline_fssai.py), benchmarks & 4 PNG charts
├── 04_System_Architecture_And_Verification/# Architecture, API contract, deployment & forensic verification logs
├── 05_Implementation_And_Audit_Reports/   # Full technical implementation & 100-section engineering audit reports
├── assets/                                # Animated GIF banners & live workflow showcases
├── backend/
│   ├── app/                               # FastAPI routes, ML, TreeSHAP, FSSAI, recommendations & SQLite3 engine
│   ├── data/                              # Leakage-free feature store, metadata & current rankings
│   └── model/                             # Locked final_noncompliance_model_bundle.joblib + metrics manifests
├── frontend/                              # Zero-build 17-view Vanilla JS SPA + CSS theme + SVG GIS Maps
└── scripts/                               # bootstrap_model.py, verify_system.py & forensic test suites
```

| Section Folder | What You Will Find Inside |
| :--- | :--- |
| **[`01_Dataset_And_Feature_Engineering/`](./01_Dataset_And_Feature_Engineering/README.md)** | Temporal train/val/test methodology, 25 prior-only predictors, and instant browser previews: [`dataset_sample_50rows.csv`](./01_Dataset_And_Feature_Engineering/dataset_sample_50rows.csv) &amp; [`targets_sample_50rows.csv`](./01_Dataset_And_Feature_Engineering/targets_sample_50rows.csv). |
| **[`02_Model_Training_And_Calibration/`](./02_Model_Training_And_Calibration/README.md)** | Exact hyperparameters (`200` trees, depth `12`), log-odds Platt sigmoid calibration, top global SHAP drivers (`failure_streak`, `hist_pass_count`, `hist_critical_item_count`), and closed-loop candidate gate rules. |
| **[`03_FSSAI_Baseline_And_Evaluation/`](./03_FSSAI_Baseline_And_Evaluation/README.md)** | Full [`FSSAI vs. FoodSafe AI Comparison Report`](./03_FSSAI_Baseline_And_Evaluation/FSSAI_vs_FoodSafeAI_Comparison_Report.md), [`RBIS Math Derivation`](./03_FSSAI_Baseline_And_Evaluation/FSSAI_RBIS_Mathematical_Derivation.md), `baseline_fssai.py`, formatted Master Report, and 4 high-resolution benchmark plots. |
| **[`04_System_Architecture_And_Verification/`](./04_System_Architecture_And_Verification/ARCHITECTURE.md)** | Full 4-layer architecture notes, REST endpoint guide, deployment checklist, and forensic verification audit. |
| **[`05_Implementation_And_Audit_Reports/`](./05_Implementation_And_Audit_Reports/README.md)** | Consolidated 100-section technical implementation logs, hardened release checklists, and completion audits. |

---

## System Architecture & Workflows

### 4-Layer Runtime Topology

```mermaid
flowchart LR
    UI["Zero-Build 17-View SPA<br/>frontend/index.html + app.js"] <-->|"REST JSON + 400ms Polling / SSE"| API["FastAPI Gateway &amp; Pydantic DTOs<br/>backend/app/main.py (:8000)"]
    API --> ML["ML &amp; Analytics Engine<br/>model_service.py + shap_service.py"]
    API --> OPS["Rule Checklists, FSSAI &amp; MLOps<br/>recommendation_service + fssai_baseline + learning_service"]
    ML <--> ART["final_noncompliance_model_bundle.joblib<br/>prediction_features.csv (129,151 rows)"]
    API <--> DB[("SQLite3 Store (9 Tables)<br/>runtime/foodsafe.db")]
```

### Asynchronous Inference & Closed-Loop Retraining Flow

```mermaid
sequenceDiagram
    actor Inspector
    participant SPA as "Frontend SPA (app.js)"
    participant API as "FastAPI (main.py)"
    participant Worker as "Background Thread"
    participant DB as "SQLite3 (foodsafe.db)"

    Inspector->>SPA: Click "Run AI Risk Analysis"
    SPA->>API: POST /api/analyze {establishment_id}
    API->>DB: INSERT analysis_runs (RUNNING)
    API->>Worker: Spawn inference + TreeSHAP thread
    API-->>SPA: 200 OK {run_id}
    Worker->>DB: Log stage events -> RF + Platt + SHAP -> COMPLETED
    SPA->>API: Poll GET /api/analyze/{run_id}
    API-->>SPA: Risk Gauge + SHAP Drivers + Inspector Checklist
    Inspector->>API: Record Ground-Truth Outcome (POST /api/feedback)
    Note over API,DB: Once feedback >= 10, candidate retraining unlocks behind a 4-metric promotion gate
```

<details>
<summary><b>Click to View Core Tech Stack, 17 Interactive Modules &amp; API Surface</b></summary>

#### 17 Interactive Frontend Views (`frontend/app.js`)
- **Operations (6 Views):** Executive Command Center, Priority Queue 2.0, Inspector Workboard, Establishment 360 Decision Profile, Multi-Day SVG GIS Route Planner, Inspector Overrides.
- **Intelligence (5 Views):** Live AI Pipeline Runner, What-If Scenario Simulator, Risk Spikes Radar, Violation Hotspots, Statutory FSSAI RBIS Threshold Lab.
- **Governance &amp; MLOps (6 Views):** Inspection Recording &amp; Evidence Vault (`.png/.jpg/.jpeg/.pdf/.txt`, 10 MB cap), Error &amp; Confusion Matrix Center, Data Lineage, Inspector Feedback Capture, Candidate Retraining Console, Immutable Audit Trail.

#### Key REST API Endpoints (`backend/app/main.py`)
| Category | Endpoints |
| :--- | :--- |
| **Core &amp; Telemetry** | `GET /api/health`, `GET /api/dashboard/summary`, `GET /api/model`, `GET /api/metrics`, `GET /api/shap/global` |
| **Inference &amp; 360** | `GET /api/establishments`, `GET /api/establishments/{id}/360`, `POST /api/analyze`, `GET /api/analyze/{run_id}`, `GET /api/analyze/{run_id}/events` |
| **Planning &amp; Simulation** | `GET /api/priority-queue`, `POST /api/routes/plan`, `POST /api/scenario/simulate`, `POST /api/operational-overlay` |
| **FSSAI &amp; Intelligence** | `GET /api/fssai/comparison`, `GET /api/establishments/{id}/fssai-comparison`, `GET /api/intelligence/data`, `/spikes`, `/violations` |
| **Audit &amp; MLOps** | `POST /api/inspections/record`, `POST /api/inspections/evidence`, `POST /api/overrides`, `POST /api/feedback`, `POST /api/model/retrain`, `POST /api/model/promote/{version}` |

</details>

---

## Quick Start

### 1. Local Setup (Windows / Linux / macOS)

```powershell
# Clone repository
git clone https://github.com/dhananjayranate-25/FoodSafe-AI.git
cd FoodSafe-AI

# Create Python 3.11 environment & install pinned dependencies (scikit-learn==1.6.1)
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Launch FastAPI + 17-View Dashboard on Port 8000
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

- **One-Click Windows Launchers:** [`RUN_FOODSAFE_AI_WINDOWS.bat`](./RUN_FOODSAFE_AI_WINDOWS.bat) or [`start_windows.bat`](./start_windows.bat)
- **Containerized Deployment:** `docker compose up --build` ([`Dockerfile`](./Dockerfile) &amp; [`docker-compose.yml`](./docker-compose.yml))
- **Open in Browser:**
  - **Main Dashboard:** `http://127.0.0.1:8000`
  - **Swagger OpenAPI Docs:** `http://127.0.0.1:8000/docs` *(pre-populated with valid `LIC_2522733` examples)*
  - **System Health JSON:** `http://127.0.0.1:8000/api/health`

### 2. Re-Training & End-to-End Verification

```powershell
# Run automated backend, inference, SHAP, FSSAI & database checks
.\.venv\Scripts\python.exe scripts/verify_system.py

# Re-build 25 features, RF-NC-v1.0 & 3-fold Platt calibrator (requires raw snapshot CSV)
.\.venv\Scripts\python.exe scripts/bootstrap_model.py
```

---

## Contributors

<table>
  <tr>
    <td align="center">
      <a href="https://github.com/dhananjayranate-25">
        <img src="https://github.com/dhananjayranate-25.png?size=80" width="80px;" alt="Dhananjay Ranate"/><br />
        <sub><b>Dhananjay Ranate</b></sub>
      </a><br />
      <sub>ML Engineering, FastAPI &amp; Architecture</sub>
    </td>
    <td align="center">
      <a href="https://github.com/Sanket671">
        <img src="https://github.com/Sanket671.png?size=80" width="80px;" alt="Sanket Motewar"/><br />
        <sub><b>Sanket Motewar</b></sub>
      </a><br />
      <sub>Dataset, Modeling &amp; FSSAI Baseline</sub>
    </td>
  </tr>
</table>

---

<div align="center">

**Built by [Dhananjay Ranate](https://github.com/dhananjayranate-25) &amp; [Sanket Motewar](https://github.com/Sanket671)**  
*Python · FastAPI · scikit-learn · TreeSHAP · SQLite3 · Docker · Vanilla ES6 JS*

</div>

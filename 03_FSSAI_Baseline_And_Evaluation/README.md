# Section 03: FSSAI RBIS Statutory Baseline & Evaluation Benchmarks

## 1. Purpose of This Baseline Module
To evaluate FoodSafe AI objectively against statutory rule-based inspection scheduling, [`backend/app/fssai_baseline.py`](../backend/app/fssai_baseline.py) implements India's **FSSAI Risk-Based Inspection System (RBIS)** priority scoring formula ($N = R_i \times Pri \times V \times M$), alongside the initial reference prototype preserved in [`baseline_fssai.py`](./baseline_fssai.py).

## 2. FSSAI RBIS Formulation (`backend/app/fssai_baseline.py`)
- **Statutory Priority Grade:** $N = R_i \times Pri \times V \times M$
  - $R_i \in \{1.0, 4.0\}$ — Establishment risk profile
  - $Pri \in \{0.10, 0.25, 0.75\}$ — Prior violation & compliance severity tier
  - $V \in \{1.0, 2.0, 3.0\}$ — Recency / inspection gap factor
  - $M \in \{1.0, 2.0, 3.0\}$ — Repeat failure & management factor
- **Category Thresholds:** Category I ($N \le 2.25$), Category II ($3.0 \le N < 9.0$), Category III / High Priority ($N \ge 9.0$).

## 3. Out-of-Time Comparison (`25,453` Inspections, `2025-2026`, `35.54%` Base Rate)
Because statutory matrices assign broad weights across identical facility tiers, compliant facilities consume inspector capacity while repeat offenders score similarly. Comparing both approaches on unseen `2025-2026` inspections demonstrates:
- **FSSAI RBIS Baseline (`N >= 9.0`):** ROC-AUC **0.5252**, PR-AUC **0.3683**, Precision **37.20%**, Recall **57.86%**, F1 **45.29%**, producing **8,836 False Positives** (`[[7570, 8836], [3812, 5235]]`).
- **FoodSafe AI Active (`RF-NC-v1.0 @ 0.49`):** ROC-AUC **0.6632**, PR-AUC **0.4868**, Precision **49.94%**, Recall **44.25%**, F1 **46.92%**, cutting False Positives by more than half to **4,012** (`[[12394, 4012], [5044, 4003]]`), and achieving **68.11% Precision in Top-1%** (`1.92x` lift).
- **Operating Profiles Available in `GET /api/fssai/comparison`:**
  - `thr = 0.36` (Balanced F1): Recall **83.99%**, F1 **56.67%**
  - `thr = 0.32` (High-Recall Safety): Recall **89.72%**, F1 **56.20%**
  - Strike Tier: Top-10 precision **90.00%**, Top-25 **84.00%**, `thr >= 0.75` **83.33%**

## 4. Benchmark Evaluation Charts (`./charts/`)
- [`charts/chart1_metrics_benchmark.png`](./charts/chart1_metrics_benchmark.png) — Head-to-head ROC-AUC, PR-AUC, Precision, Recall & F1 comparison
- [`charts/chart2_topk_precision.png`](./charts/chart2_topk_precision.png) — Top-K precision & lift curve vs base rate
- [`charts/chart3_threshold_optimization.png`](./charts/chart3_threshold_optimization.png) — Operating threshold sweep (`0.30` to `0.76`)
- [`charts/chart4_confusion_matrices.png`](./charts/chart4_confusion_matrices.png) — Side-by-side Confusion Matrices (FSSAI RBIS vs FoodSafe AI)

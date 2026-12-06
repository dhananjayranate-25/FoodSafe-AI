# Section 03: FSSAI RBIS Statutory Baseline & Evaluation Benchmarks

## 1. Documentation & Reports in This Folder
| File | Description |
| :--- | :--- |
| **[`FSSAI_vs_FoodSafeAI_Comparison_Report.md`](./FSSAI_vs_FoodSafeAI_Comparison_Report.md)** | Full Markdown empirical comparison report: FSSAI RBIS (`N = Ri x Pri x V x M`) vs FoodSafe AI across `25,453` test inspections, confusion matrices, parameter sweeps, case studies & defense notes. |
| **[`FSSAI_RBIS_Mathematical_Derivation.md`](./FSSAI_RBIS_Mathematical_Derivation.md)** | Detailed statutory derivation of the FSSAI Risk-Based Inspection System (`Ri`, `Pri`, `V`, `M` factors, Category I-III tiers, and priority vs. checklist separation). |
| **[`FSSAI_vs_FoodSafeAI_Comprehensive_Report.docx`](./FSSAI_vs_FoodSafeAI_Comprehensive_Report.docx)** | Printable formatted Word edition of the Master Comparison Report with all 4 embedded benchmark graphics. |
| **[`baseline_fssai.py`](./baseline_fssai.py)** | Original statutory FSSAI baseline reference script (production vectorized evaluator lives in [`../backend/app/fssai_baseline.py`](../backend/app/fssai_baseline.py)). |

## 2. Benchmark Summary (`25,453` Out-of-Time Inspections, `2025-2026`, `35.54%` Base Rate)
- **FSSAI RBIS Baseline (`N >= 9.0`):** ROC-AUC **0.5252**, PR-AUC **0.3683**, Precision **37.20%**, Recall **57.86%**, F1 **45.29%**, producing **8,836 False Positives** (`[[7570, 8836], [3812, 5235]]`).
- **FoodSafe AI Active (`RF-NC-v1.0 @ 0.49`):** ROC-AUC **0.6632**, PR-AUC **0.4868**, Precision **49.94%**, Recall **44.25%**, F1 **46.92%**, cutting False Positives by more than half to **4,012** (`[[12394, 4012], [5044, 4003]]`), and achieving **68.11% Precision in Top-1%** (`1.92x` lift).
- **Operating Profiles Available in `GET /api/fssai/comparison`:**
  - `thr = 0.36` (Balanced F1): Recall **83.99%**, F1 **56.67%**
  - `thr = 0.32` (High-Recall Safety): Recall **89.72%**, F1 **56.20%**
  - Strike Tier: Top-10 precision **90.00%**, Top-25 **84.00%**, `thr >= 0.75` **83.33%**

## 3. Benchmark Evaluation Charts (`./charts/`)
- [`charts/chart1_metrics_benchmark.png`](./charts/chart1_metrics_benchmark.png) — Head-to-head ROC-AUC, PR-AUC, Precision, Recall & F1 comparison
- [`charts/chart2_topk_precision.png`](./charts/chart2_topk_precision.png) — Top-K precision & lift curve vs base rate
- [`charts/chart3_threshold_optimization.png`](./charts/chart3_threshold_optimization.png) — Operating threshold sweep (`0.30` to `0.76`)
- [`charts/chart4_confusion_matrices.png`](./charts/chart4_confusion_matrices.png) — Side-by-side Confusion Matrices (FSSAI RBIS vs FoodSafe AI)

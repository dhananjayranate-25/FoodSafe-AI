# Section 01: Dataset & Feature Engineering (`FoodSafe AI`)

## 1. Source Dataset & Longitudinal Coverage
- **Pipeline Script:** [`scripts/bootstrap_model.py`](../scripts/bootstrap_model.py)
- **Raw Snapshot Input:** `backend/data/raw_ml_prediction_snapshots.csv` *(129,151 point-in-time inspection snapshots; excluded from Git due to GitHub's 100 MB file limit)*
- **GitHub Preview Files (First 50 Rows — Directly Viewable in Browser):**
  - [`dataset_sample_50rows.csv`](./dataset_sample_50rows.csv) — Sample of the 25-feature matrix
  - [`targets_sample_50rows.csv`](./targets_sample_50rows.csv) — Sample ground-truth outcomes (`target_non_compliant`)
- **Full Runtime CSVs (`backend/data/`):**
  - [`backend/data/prediction_features.csv`](../backend/data/prediction_features.csv) — Locked 25-feature matrix across all `129,151` snapshots
  - [`backend/data/targets_and_metadata.csv`](../backend/data/targets_and_metadata.csv) — Inspection outcomes and metadata joined on `['establishment_id', 'Inspection Date', 'Inspection ID']`
  - [`backend/data/current_establishment_ranking.csv`](../backend/data/current_establishment_ranking.csv) — Latest snapshot per facility across `26,304` unique establishments
  - [`backend/data/priority_queue_top3000.csv`](../backend/data/priority_queue_top3000.csv) — Top-3,000 priority queue slice
- **Time Span:** `2019-04-22` to `2026-09-11`

## 2. Target Definition & Temporal Splits (Leakage-Free)
- **Target Column (`target_non_compliant`):** Binary indicator where `1` = `Fail` OR `Pass w/ Conditions` (Non-Compliant), and `0` = `Pass`.
- **Out-of-Time Temporal Partitioning** (strictly ordered by inspection year in `scripts/bootstrap_model.py`):
  - **Train (`<= 2023`):** Historical observations through 2023
  - **Validation (`2024`):** Out-of-time validation year (`2024`)
  - **Holdout Test (`>= 2025`):** `25,453` unseen inspections (`2025-2026`, positive non-compliance base rate: `35.54%`)

## 3. Locked 25-Feature Schema
Every feature is computed strictly **prior** to the target inspection date (`prior_dates < current_date`) inside `scripts/bootstrap_model.py` so zero current-visit findings or future inspection outcomes leak into training or live inference:

| # | Feature Name | Type | Description |
| :--- | :--- | :--- | :--- |
| 1 | `has_previous_inspection` | Numerical | `1` if establishment has at least one prior inspection, else `0` |
| 2 | `hist_inspection_count` | Numerical | Total count of prior inspections |
| 3 | `hist_fail_count` | Numerical | Cumulative count of prior `Fail` inspections |
| 4 | `hist_pass_count` | Numerical | Derived count of clean prior `Pass` inspections (`clip >= 0`) |
| 5 | `hist_condition_count` | Numerical | Cumulative count of prior `Pass w/ Conditions` inspections |
| 6 | `hist_inspections_with_violations` | Numerical | Prior inspections recording at least one violation |
| 7 | `hist_violation_item_count` | Numerical | Cumulative historical violation items logged |
| 8 | `hist_critical_item_count` | Numerical | Cumulative historical critical risk violation items |
| 9 | `hist_failure_rate` | Numerical | Ratio of historical failures to prior inspections |
| 10 | `days_since_last_inspection` | Numerical | Calendar days elapsed since immediately preceding visit |
| 11 | `violations_last_6_months` | Numerical | Rolling sum of violation items within trailing 182 days |
| 12 | `violations_last_12_months` | Numerical | Rolling sum of violation items within trailing 365 days |
| 13 | `violations_last_24_months` | Numerical | Rolling sum of violation items within trailing 730 days |
| 14 | `failures_last_12_months` | Numerical | Count of `Fail` outcomes within trailing 365 days |
| 15 | `days_since_last_failure` | Numerical | Days elapsed since most recent prior failure (`NaN` if none) |
| 16 | `has_previous_failure` | Numerical | Binary flag indicating any prior `Fail` history |
| 17 | `failure_streak` | Numerical | Consecutive trailing `Fail` outcomes immediately prior |
| 18 | `average_inspection_gap` | Numerical | Mean interval (days) between consecutive historical inspections |
| 19 | `maximum_inspection_gap` | Numerical | Maximum interval (days) between consecutive historical inspections |
| 20 | `inspection_frequency` | Numerical | Annualized historical visit frequency (`visits / years_observed`) |
| 21 | `risk_numeric` | Numerical | Encoded facility risk category score |
| 22 | `risk_missing` | Numerical | Missingness indicator for risk tier |
| 23 | `facility_category` | Categorical | Facility classification (`Restaurant`, `Grocery Store`, `Bakery`, etc.) |
| 24 | `Zip` | Categorical | 5-digit zero-padded postal ZIP code |
| 25 | `geo_imputed` | Numerical | Flag indicating imputed geographic coordinates |

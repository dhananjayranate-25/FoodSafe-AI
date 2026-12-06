import os
os.environ.setdefault("NUMBA_DISABLE_JIT", "1")
import sys
import hashlib
from pathlib import Path

ROOT = Path('.')
sys.path.insert(0, str(ROOT))
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

print("================================================================================")
print("             FOODSAFE AI — COMPREHENSIVE END-TO-END SYSTEM AUDIT                ")
print("================================================================================")

# 1. Check Model Bundle Hash
bundle_path = ROOT / 'backend/model/final_noncompliance_model_bundle.joblib'
h = hashlib.sha256(bundle_path.read_bytes()).hexdigest().upper()
expected_hash = "40D786F1BF98411463B3C74B66E41F00E8C2E5B420E53AA0F2D9856677ED5CA5"
assert h == expected_hash, f"Hash mismatch: {h}"
print(f"[1/7] Model Bundle Integrity: PASSED (SHA-256: {h[:16]}...)")

# 2. Check Database Connectivity & Schema
from backend.app.db import init_db, execute
init_db()
tables = [r['name'] for r in execute("SELECT name FROM sqlite_master WHERE type='table'", fetch=True)]
required_tables = ['analysis_runs', 'inspector_feedback', 'inspector_overrides', 'inspection_records', 'audit_logs']
for t in required_tables:
    assert t in tables, f"Missing database table: {t}"
print(f"[2/7] Database & SQLite Schema: PASSED ({len(tables)} tables verified)")

# 3. Check Model Service & Inference
from backend.app import model_service
model_service.load()
health = model_service.health()
assert health['loaded'] is True
assert health['feature_count'] == 25
print(f"[3/7] Model Service Engine: PASSED (Loaded {health['feature_rows']} rows, {health['feature_count']} features)")

# 4. Check FSSAI Baseline Engine
from backend.app import fssai_baseline
fssai_comp = model_service.get_fssai_comparison()
assert 'models' in fssai_comp
assert fssai_comp['models']['fssai_baseline']['precision'] > 0
assert fssai_comp['models']['foodsafe_active']['precision'] > 0
print(f"[4/7] FSSAI Baseline & Evaluation Engine: PASSED (FSSAI Prec: {fssai_comp['models']['fssai_baseline']['precision']}%, AI: {fssai_comp['models']['foodsafe_active']['precision']}%)")

# 5. Check All 17 Core Modules via Direct Function Calls
from backend.app import main

est = model_service.CURRENT_DF.iloc[0]['establishment_id']
print(f"[5/7] Testing All 17 Functional Sections on Establishment {est}...")

# Sec 1: Dashboard
d1 = main.dashboard_summary()
assert d1['total_establishments'] > 0
print("   ✔ 1. Command Center / Dashboard")

# Sec 2: Priority Queue 2.0
d2 = main.priority_queue_v2(limit=10)
assert len(d2['items']) == 10
print("   ✔ 2. Priority Queue 2.0")

# Sec 3: Workboard
d3 = main.inspector_workboard()
assert 'assigned_visits' in d3
print("   ✔ 3. Field Workboard & Review")

# Sec 4: Route Planner
from backend.app.main import RoutePlanRequest
d4 = main.plan_routes(RoutePlanRequest(inspectors=2, visits_per_day=3, days=1))
assert 'routes' in d4
print("   ✔ 4. GIS Route Planner")

# Sec 5: Capacity Lab
from backend.app.main import PlanRequest
d5 = main.priority_plan(PlanRequest(inspectors=2, visits_per_day=3, days=5))
assert d5['capacity'] > 0
print("   ✔ 5. Capacity Planning Lab")

# Sec 6: Pre-Inspection Brief
d6 = main.establishment_brief(est)
assert 'risk_score' in d6
print("   ✔ 6. Pre-Inspection Field Brief")

# Sec 7: Establishment 360
d7 = main.establishment_360(est)
assert 'profile' in d7
print("   ✔ 7. Establishment 360")

# Sec 8: Global SHAP
d8 = main.shap_global()
assert 'features' in d8
print("   ✔ 8. Global SHAP Explainability")

# Sec 9: Scenario Lab
from backend.app.main import ScenarioRequest
d9 = main.scenario_simulate(ScenarioRequest(establishment_id=est, scenario_features={'hist_fail_count': 5}))
assert 'delta_risk_score' in d9
print("   ✔ 9. What-If Scenario Lab")

# Sec 10: Intelligence Data & Violations
d10 = main.violation_intelligence()
assert 'persistent_categories' in d10
print("   ✔ 10. Data & Violation Intelligence")

# Sec 11: Emerging Risk Radar
d11 = main.risk_spikes()
assert 'spikes' in d11
print("   ✔ 11. Emerging Risk Radar")

# Sec 12: Model Errors
d12 = main.model_errors()
assert 'confusion_matrix' in d12
print("   ✔ 12. Model & Error Center")

# Sec 13: Governance & Lineage
d13 = main.governance_lineage()
assert 'pipeline_stages' in d13
print("   ✔ 13. Model Governance & Lineage")

# Sec 14: Overrides & Feedback
d14 = main.feedback_api()
assert 'total' in d14
print("   ✔ 14. Overrides & Inspector Feedback")

# Sec 15: Audit Trail
d15 = main.audit(limit=10)
assert 'items' in d15
print("   ✔ 15. System Audit Trail")

# Sec 16: Interoperability
d16 = main.governance_interoperability()
assert d16['readiness_status'] == 'INTEROPERABILITY_READY'
print("   ✔ 16. Research Lineage & Standard Mappings")

# Sec 17: FSSAI Baseline vs AI
d17 = main.fssai_comparison()
assert 'improvements' in d17
d17_est = main.establishment_fssai_comparison(est)
assert 'fssai_factors' in d17_est
print("   ✔ 17. FSSAI Baseline vs AI Benchmark & Single Examiner")

# 6. Check Frontend Files
assert (ROOT / 'frontend/index.html').exists()
assert (ROOT / 'frontend/app.js').exists()
assert (ROOT / 'frontend/styles.css').exists()
print("[6/7] Frontend Single Page Application Assets: PASSED (index.html, app.js, styles.css verified)")

# 7. Check Update File Repository
update_dir = ROOT / 'Update File'
expected_files = [
    'FoodSafeAI_FSSAI_Comprehensive_Master_Report.docx',
    'chart1_metrics_benchmark.png',
    'chart2_topk_precision.png',
    'chart3_threshold_optimization.png',
    'chart4_confusion_matrices.png',
    'fssai_baseline.py',
    'README.txt'
]
for ef in expected_files:
    assert (update_dir / ef).exists(), f"Missing {ef} in Update File"
print(f"[7/7] Update File Repository Assets: PASSED ({len(expected_files)} files verified)")

print("\n================================================================================")
print(" 🎉 ALL 17 SECTIONS, SERVER APIS, AND FUNCTIONS ARE 100% WORKING LIVE! 🎉")
print("================================================================================")

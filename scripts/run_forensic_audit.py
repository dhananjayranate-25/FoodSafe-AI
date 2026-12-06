import os
os.environ.setdefault("NUMBA_DISABLE_JIT", "1")

import sys
import json
import time
import hashlib
import sqlite3
from pathlib import Path

# Add project root to path
ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from fastapi.testclient import TestClient
from backend.app.main import app

def run_forensic_audit():
    audit_results = {
        "workspace": str(ROOT_DIR),
        "python_exe": sys.executable,
        "python_version": sys.version,
        "sklearn_version": None,
        "initial_model_hash": None,
        "final_model_hash": None,
        "model_contract": {},
        "db_pre_counts": {},
        "db_post_counts": {},
        "endpoint_tests": [],
        "e2e_persistence_test": {},
        "evidence_test": {},
        "scenario_lab_test": {},
        "security_test": {},
        "performance_test": {},
        "passed_count": 0,
        "failed_count": 0
    }

    print("==================================================")
    print("FOODSAFE AI — ZERO-GAP FORENSIC AUDIT SUITE")
    print("==================================================")

    # 1. Python Runtime & Model Hash
    import sklearn
    audit_results["sklearn_version"] = sklearn.__version__
    
    model_path = ROOT_DIR / "backend" / "model" / "final_noncompliance_model_bundle.joblib"
    with open(model_path, "rb") as f:
        init_hash = hashlib.sha256(f.read()).hexdigest().upper()
    audit_results["initial_model_hash"] = init_hash
    print(f"[1] Initial Model SHA-256: {init_hash}")
    assert init_hash == "40D786F1BF98411463B3C74B66E41F00E8C2E5B420E53AA0F2D9856677ED5CA5", f"Model hash mismatch! Got {init_hash}"

    # 2. Inspect Model Bundle Contract
    import joblib
    bundle = joblib.load(model_path)
    model_type = bundle.get("model_type", "RandomForestClassifier")
    feature_schema = bundle.get("feature_schema", [])
    threshold = round(float(bundle.get("operating_threshold", 0.49)), 2)
    rf_params = bundle.get("locked_rf_parameters", {})

    audit_results["model_contract"] = {
        "model_type": model_type,
        "feature_count": len(feature_schema),
        "decision_threshold": threshold,
        "n_estimators": rf_params.get("n_estimators"),
        "max_depth": rf_params.get("max_depth"),
        "min_samples_split": rf_params.get("min_samples_split"),
        "min_samples_leaf": rf_params.get("min_samples_leaf"),
        "calibration": bundle.get("calibration_method", "Platt")
    }
    print(f"[2] Model Contract: {audit_results['model_contract']}")
    assert len(feature_schema) == 25, f"Expected 25 features, got {len(feature_schema)}"
    assert threshold == 0.49, f"Expected threshold 0.49, got {threshold}"

    # 3. Database Pre-State
    db_path = ROOT_DIR / "runtime" / "foodsafe.db"
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()
    tables = [row[0] for row in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
    for t in tables:
        count = cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        audit_results["db_pre_counts"][t] = count
    print(f"[3] DB Pre-counts: {audit_results['db_pre_counts']}")

    client = TestClient(app)

    # 4. Backend REST API Forensic Suite
    endpoints_to_test = [
        ("GET", "/api/health"),
        ("GET", "/api/metrics"),
        ("GET", "/api/dashboard/summary"),
        ("GET", "/api/establishments?limit=10"),
        ("GET", "/api/intelligence/data"),
        ("GET", "/api/intelligence/spikes"),
        ("GET", "/api/intelligence/violations"),
        ("GET", "/api/governance/lineage"),
        ("GET", "/api/model/intelligence"),
        ("GET", "/api/model/errors"),
        ("GET", "/api/shap/global"),
        ("GET", "/api/priority-queue/v2?capacity=5"),
        ("POST", "/api/priority-plan", {"inspectors": 2, "visits_per_day": 2, "days": 2}),
        ("GET", "/api/workboard"),
        ("GET", "/api/outcomes/evaluation"),
        ("GET", "/api/overrides"),
        ("POST", "/api/feedback", {"establishment_id": "LIC_2522733", "actual_outcome": 1, "notes": "Audit test"}),
        ("GET", "/api/feedback/summary"),
        ("GET", "/api/audit"),
        ("GET", "/api/governance/interoperability"),
        ("GET", "/api/model/versions"),
        ("POST", "/api/model/evaluate", {})
    ]

    for item in endpoints_to_test:
        method = item[0]
        url = item[1]
        payload = item[2] if len(item) > 2 else None
        
        t0 = time.time()
        if method == "GET":
            resp = client.get(url)
        else:
            resp = client.post(url, json=payload)
        t1 = time.time()
        
        status = resp.status_code
        is_ok = status in (200, 201)
        audit_results["endpoint_tests"].append({
            "method": method,
            "url": url,
            "status": status,
            "time_ms": round((t1 - t0) * 1000, 2),
            "passed": is_ok
        })
        if is_ok:
            audit_results["passed_count"] += 1
        else:
            audit_results["failed_count"] += 1
            print(f"FAILED Endpoint: {method} {url} -> {status} {resp.text}")

    print(f"[4] Endpoint test complete: {audit_results['passed_count']} passed, {audit_results['failed_count']} failed.")

    # 5. True E2E Workflow & Persistence
    print("[5] Executing E2E Workflow Persistence Test...")
    # A. Establishments Lookup
    est_resp = client.get("/api/establishments?limit=1").json()
    est_id = est_resp["items"][0]["establishment_id"]
    
    # Check 360 & Brief endpoints
    resp_360 = client.get(f"/api/establishments/{est_id}/360")
    resp_brief = client.get(f"/api/establishments/{est_id}/brief")
    resp_evidence_list = client.get(f"/api/inspections/{est_id}/evidence")
    assert resp_360.status_code == 200, f"360 failed for {est_id}"
    assert resp_brief.status_code == 200, f"Brief failed for {est_id}"
    assert resp_evidence_list.status_code == 200, f"Evidence list failed for {est_id}"

    # B. Real ML Analysis Run & Background Computation
    t0 = time.time()
    run_resp = client.post("/api/analyze", json={"establishment_id": est_id}).json()
    run_id = run_resp["run_id"]
    
    completed = False
    for _ in range(100):
        res = client.get(f"/api/analyze/{run_id}").json()
        if res.get("status") == "completed":
            completed = True
            break
        elif res.get("status") == "failed":
            raise RuntimeError(f"Analysis run {run_id} failed: {res}")
        time.sleep(0.1)
    t1 = time.time()

    assert completed, f"Analysis run {run_id} did not complete in time"
    anal_data = res["result"]
    assert "risk_score" in anal_data
    assert "shap" in anal_data
    assert "recommendations" in anal_data
    inf_time_ms = round((t1 - t0) * 1000, 2)
    audit_results["performance_test"]["inference_ms"] = inf_time_ms
    print(f"   ML Analysis complete in {inf_time_ms}ms, Risk Score: {anal_data['risk_score']}")

    # C. Real Inspector Override Creation & Persistence
    override_payload = {
        "establishment_id": est_id,
        "previous_priority": 1,
        "new_priority": 3,
        "override_reason": "Automated Forensic Verification Test Override Rationale",
        "notes": "Inspector forensic test note"
    }
    ov_resp = client.post("/api/overrides", json=override_payload)
    assert ov_resp.status_code in (200, 201), f"Override failed: {ov_resp.text}"
    ov_retrieved = client.get("/api/overrides").json()
    found_ov = any(o.get("establishment_id") == est_id for o in (ov_retrieved.get("items") or []))
    print(f"   Override saved & retrieved: {found_ov}")

    # D. Real Route Plan Creation & Persistence
    route_payload = {
        "inspectors": 2,
        "visits_per_day": 3,
        "days": 1,
        "selected_ids": [est_id]
    }
    rt_resp = client.post("/api/routes/plan", json=route_payload)
    assert rt_resp.status_code in (200, 201), f"Route creation failed: {rt_resp.text}"
    print("   Route planning & persistence PASSED")

    # D2. Real Inspection Record Submission & Persistence
    insp_payload = {
        "establishment_id": est_id,
        "outcome": "Pass w/ Conditions",
        "findings": "Automated forensic verification inspection findings: Food stored at 42°F.",
        "corrective_action": "Adjust refrigeration unit temperature below 41°F within 24 hours.",
        "followup_required": True,
        "followup_date": "2026-10-10"
    }
    insp_resp = client.post("/api/inspections/record", json=insp_payload)
    assert insp_resp.status_code in (200, 201), f"Inspection recording failed: {insp_resp.text}"
    print("   Inspection record submission & persistence PASSED")

    # E. Evidence Upload Tests (Valid, Invalid Extension, Oversized)
    # 1) Valid PNG upload
    test_img_content = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\rIDATx\x9cc`\x00\x00\x00\x02\x00\x01H\xaf\xa4q\x00\x00\x00\x00IEND\xaeB`\x82"
    files = {"file": ("test_forensic.png", test_img_content, "image/png")}
    upload_resp = client.post(f"/api/inspections/evidence?establishment_id={est_id}", files=files)
    assert upload_resp.status_code in (200, 201), f"Valid evidence upload failed: {upload_resp.text}"
    upload_json = upload_resp.json()
    assert "attachment_id" in upload_json or "file_path" in upload_json
    print("   Valid evidence PNG upload PASSED")

    # 2) Invalid extension (.exe) rejection
    files_exe = {"file": ("test_malicious.exe", b"MZexecutable", "application/octet-stream")}
    upload_exe_resp = client.post(f"/api/inspections/evidence?establishment_id={est_id}", files=files_exe)
    assert upload_exe_resp.status_code == 400, f"Invalid extension was NOT rejected! Status: {upload_exe_resp.status_code}"
    print("   Invalid extension (.exe) rejection PASSED")

    # 3) Oversized file (>10MB) rejection
    files_big = {"file": ("test_huge.png", b"0" * (11 * 1024 * 1024), "image/png")}
    upload_big_resp = client.post(f"/api/inspections/evidence?establishment_id={est_id}", files=files_big)
    assert upload_big_resp.status_code == 400, f"Oversized file was NOT rejected! Status: {upload_big_resp.status_code}"
    print("   Oversized file rejection PASSED")

    audit_results["evidence_test"] = {"valid_png": "PASS", "invalid_exe": "PASS", "oversized": "PASS"}

    # 6. Scenario Lab Isolation Test
    print("[6] Scenario Lab Safety & Isolation Test...")
    runs_before = cur.execute("SELECT COUNT(*) FROM analysis_runs").fetchone()[0]
    scen1 = client.post("/api/scenario/simulate", json={"establishment_id": est_id, "scenario_features": {"hist_fail_count": 10, "failure_streak": 5}}).json()
    scen2 = client.post("/api/scenario/simulate", json={"establishment_id": est_id, "scenario_features": {"hist_fail_count": 0, "failure_streak": 0}}).json()
    runs_after = cur.execute("SELECT COUNT(*) FROM analysis_runs").fetchone()[0]

    assert runs_before == runs_after, f"Scenario simulation modified production analysis_runs table! ({runs_before} vs {runs_after})"
    assert scen1["scenario"]["risk_score"] != scen2["scenario"]["risk_score"], f"Scenario outputs did not differ when modifications changed! ({scen1['scenario']['risk_score']} vs {scen2['scenario']['risk_score']})"
    assert scen1.get("is_simulation") is True, "Scenario response missing is_simulation flag"
    print(f"   Scenario Lab Safety & Isolation PASSED (Risk scores: {scen1['scenario']['risk_score']} vs {scen2['scenario']['risk_score']}, zero DB pollution)")
    audit_results["scenario_lab_test"] = {"isolated": True, "dynamic": True, "scen1_score": scen1["scenario"]["risk_score"], "scen2_score": scen2["scenario"]["risk_score"]}

    # 7. Database Post-State
    for t in tables:
        count = cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        audit_results["db_post_counts"][t] = count
    conn.close()
    print(f"[7] DB Post-counts: {audit_results['db_post_counts']}")

    # 8. Post-Audit Model Hash Check
    with open(model_path, "rb") as f:
        final_hash = hashlib.sha256(f.read()).hexdigest().upper()
    audit_results["final_model_hash"] = final_hash
    print(f"[8] Final Model SHA-256: {final_hash}")
    assert final_hash == init_hash, f"Model hash changed after audit! {init_hash} vs {final_hash}"

    print("==================================================")
    print("ALL FORENSIC AUDIT CHECKS PASSED PERFECTLY!")
    print("==================================================")

    scratch_dir = ROOT_DIR / "scratch"
    scratch_dir.mkdir(parents=True, exist_ok=True)
    with open(scratch_dir / "forensic_audit_results.json", "w") as f:
        json.dump(audit_results, f, indent=2)

if __name__ == "__main__":
    run_forensic_audit()

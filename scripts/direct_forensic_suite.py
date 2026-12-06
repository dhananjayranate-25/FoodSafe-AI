import os
os.environ.setdefault("NUMBA_DISABLE_JIT", "1")

import sys
import json
import time
import hashlib
import sqlite3
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from fastapi.testclient import TestClient
from backend.app.main import app

def run_direct_forensic_suite():
    results = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "workspace_actual": str(ROOT_DIR),
        "python_exe": sys.executable,
        "python_ver": sys.version,
        "initial_hash": None,
        "final_hash": None,
        "scenario_test": {},
        "route_test": {},
        "api_results": [],
        "db_pre": {},
        "db_post": {},
        "security_test": {},
        "timings": {}
    }

    print("==================================================")
    print("FOODSAFE AI — DIRECT FORENSIC EVIDENCE SUITE")
    print("==================================================")

    # 1. Model Hash Baseline
    model_path = ROOT_DIR / "backend" / "model" / "final_noncompliance_model_bundle.joblib"
    init_h = hashlib.sha256(open(model_path, "rb").read()).hexdigest().upper()
    results["initial_hash"] = init_h
    print(f"[1] Baseline Model Hash: {init_h}")
    assert init_h == "40D786F1BF98411463B3C74B66E41F00E8C2E5B420E53AA0F2D9856677ED5CA5"

    # 2. DB Pre-Counts
    db_path = ROOT_DIR / "runtime" / "foodsafe.db"
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()
    tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
    for t in tables:
        results["db_pre"][t] = cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"[2] DB Pre-counts: {results['db_pre']}")

    client = TestClient(app)

    # 3. Direct Scenario Lab Test
    print("[3] Testing POST /api/scenario/simulate directly...")
    est_resp = client.get("/api/establishments?limit=1").json()
    est_id = est_resp["items"][0]["establishment_id"]

    scen1_req = {"establishment_id": est_id, "scenario_features": {"hist_fail_count": 10, "failure_streak": 5}}
    scen2_req = {"establishment_id": est_id, "scenario_features": {"hist_fail_count": 0, "failure_streak": 0}}
    
    t0 = time.time()
    res1 = client.post("/api/scenario/simulate", json=scen1_req).json()
    t1 = time.time()
    res2 = client.post("/api/scenario/simulate", json=scen2_req).json()

    results["scenario_test"] = {
        "est_id": est_id,
        "scen1_risk": res1["scenario"]["risk_score"],
        "scen1_base_risk": res1["baseline"]["risk_score"],
        "scen1_delta": res1["delta_risk_score"],
        "scen2_risk": res2["scenario"]["risk_score"],
        "scen2_base_risk": res2["baseline"]["risk_score"],
        "scen2_delta": res2["delta_risk_score"],
        "is_simulation_flag": res1.get("is_simulation", False),
        "latency_ms": round((t1 - t0) * 1000, 2),
        "passed": res1["scenario"]["risk_score"] != res2["scenario"]["risk_score"]
    }
    print(f"   Scenario Test Result: Base {res1['baseline']['risk_score']} -> Scen1 {res1['scenario']['risk_score']} vs Scen2 {res2['scenario']['risk_score']}")
    assert results["scenario_test"]["passed"]

    # 4. Direct Route Planner Test
    print("[4] Testing POST /api/routes/plan directly...")
    rt_req = {"inspectors": 2, "visits_per_day": 3, "days": 1, "selected_ids": [est_id]}
    t0 = time.time()
    rt_resp = client.post("/api/routes/plan", json=rt_req)
    t1 = time.time()
    assert rt_resp.status_code in (200, 201), f"Route plan failed: {rt_resp.text}"
    rt_data = rt_resp.json()

    results["route_test"] = {
        "plan_id": rt_data.get("plan_id"),
        "total_planned": rt_data.get("total_planned"),
        "capacity": rt_data.get("capacity"),
        "routes_count": len(rt_data.get("routes", [])),
        "latency_ms": round((t1 - t0) * 1000, 2),
        "passed": rt_data.get("total_planned", 0) > 0
    }
    print(f"   Route Test Result: Plan ID {rt_data.get('plan_id')}, Planned {rt_data.get('total_planned')} visits across {rt_data.get('capacity')} capacity.")
    assert results["route_test"]["passed"]

    # 5. Comprehensive API Verification & Latency Benchmark
    endpoints = [
        ("GET", "/api/health"),
        ("GET", "/api/metrics"),
        ("GET", "/api/dashboard/summary"),
        ("GET", "/api/establishments?limit=5"),
        (f"GET", f"/api/establishments/{est_id}/360"),
        (f"GET", f"/api/establishments/{est_id}/brief"),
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
        ("POST", "/api/overrides", {"establishment_id": est_id, "previous_priority": 1, "new_priority": 3, "override_reason": "Audit Test", "notes": ""}),
        ("POST", "/api/feedback", {"establishment_id": est_id, "actual_outcome": 1, "notes": "Feedback audit test"}),
        ("GET", "/api/feedback/summary"),
        ("GET", "/api/audit"),
        ("GET", "/api/governance/interoperability"),
        ("GET", "/api/model/versions"),
        ("POST", "/api/model/evaluate", {})
    ]

    print("[5] Executing full API endpoint latency benchmark...")
    for item in endpoints:
        method, url = item[0], item[1]
        payload = item[2] if len(item) > 2 else None
        
        t0 = time.time()
        res = client.get(url) if method == "GET" else client.post(url, json=payload)
        t1 = time.time()
        
        lat = round((t1 - t0) * 1000, 2)
        status = res.status_code
        ok = status in (200, 201)
        results["api_results"].append({"method": method, "url": url, "status": status, "latency_ms": lat, "passed": ok})
        print(f"   {method} {url} -> {status} ({lat}ms)")
        assert ok, f"API {method} {url} failed: {res.text}"

    # 6. Evidence Upload Security Tests
    print("[6] Testing Evidence Upload Security...")
    # PNG Valid
    png_content = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\rIDATx\x9cc`\x00\x00\x00\x02\x00\x01H\xaf\xa4q\x00\x00\x00\x00IEND\xaeB`\x82"
    up_png = client.post(f"/api/inspections/evidence?establishment_id={est_id}", files={"file": ("valid.png", png_content, "image/png")})
    assert up_png.status_code == 200, f"Valid PNG failed: {up_png.text}"

    # EXE Invalid
    up_exe = client.post(f"/api/inspections/evidence?establishment_id={est_id}", files={"file": ("malicious.exe", b"MZtest", "application/octet-stream")})
    assert up_exe.status_code == 400, "EXE file was not rejected!"

    # Oversized >10MB
    up_big = client.post(f"/api/inspections/evidence?establishment_id={est_id}", files={"file": ("big.png", b"0" * (11*1024*1024), "image/png")})
    assert up_big.status_code == 400, "Oversized file was not rejected!"
    print("   Evidence Upload Security PASSED (PNG accepted, EXE rejected, >10MB rejected)")
    results["security_test"] = {"png_valid": "PASS", "exe_rejected": "PASS", "oversized_rejected": "PASS"}

    # 7. DB Post Counts
    for t in tables:
        results["db_post"][t] = cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    conn.close()
    print(f"[7] DB Post-counts: {results['db_post']}")

    # 8. Model Final Hash
    final_h = hashlib.sha256(open(model_path, "rb").read()).hexdigest().upper()
    results["final_hash"] = final_h
    print(f"[8] Final Model Hash: {final_h}")
    assert final_h == init_h, "Model hash changed after audit!"

    scratch_dir = ROOT_DIR / "scratch"
    scratch_dir.mkdir(parents=True, exist_ok=True)
    with open(scratch_dir / "direct_forensic_evidence.json", "w") as f:
        json.dump(results, f, indent=2)

    print("==================================================")
    print("DIRECT FORENSIC SUITE EXECUTED & PASSED PERFECTLY!")
    print("==================================================")

if __name__ == "__main__":
    run_direct_forensic_suite()

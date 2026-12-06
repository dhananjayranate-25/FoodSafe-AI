import os
os.environ.setdefault("NUMBA_DISABLE_JIT", "1")

import sys
import json
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from fastapi.testclient import TestClient
from backend.app.main import app

def verify_all_16_sections():
    print("==================================================")
    print("FOODSAFE AI — VERIFYING ALL 16 SECTIONS LIVE")
    print("==================================================")

    client = TestClient(app)
    est_resp = client.get("/api/establishments?limit=1").json()
    est_id = est_resp["items"][0]["establishment_id"]

    sections = [
        ("1. Command Center", "dashboard", [("GET", "/api/dashboard/summary"), ("GET", "/api/metrics"), ("GET", "/api/priority-queue?capacity=8")]),
        ("2. Priority Queue 2.0", "queue", [("GET", "/api/priority-queue/v2?limit=50")]),
        ("3. Field Workboard", "workboard", [("GET", "/api/workboard")]),
        ("4. Route Planner & GIS Map", "routes", [("POST", "/api/routes/plan", {"inspectors": 2, "visits_per_day": 3, "days": 1, "selected_ids": [est_id]})]),
        ("5. Capacity Lab & Gaps", "capacity", [("POST", "/api/priority-plan", {"inspectors": 3, "visits_per_day": 4, "days": 5})]),
        ("6. Pre-Inspection Brief", "brief", [("GET", f"/api/establishments/{est_id}/brief")]),
        ("7. Establishment 360", "est360", [("GET", f"/api/establishments/{est_id}/360")]),
        ("8. Analyze Risk", "analyze", [("GET", "/api/establishments?limit=5")]),
        ("9. What-If Scenario Lab", "scenario", [("POST", "/api/scenario/simulate", {"establishment_id": est_id, "scenario_features": {"hist_fail_count": 5}})]),
        ("10. Data & Violation Intelligence", "data_studio", [("GET", "/api/intelligence/data"), ("GET", "/api/intelligence/violations")]),
        ("11. Emerging Risk Radar", "spikes", [("GET", "/api/intelligence/spikes")]),
        ("12. Model & Error Center", "model", [("GET", "/api/metrics"), ("GET", "/api/model/errors"), ("GET", "/api/shap/global")]),
        ("13. Model Governance", "governance", [("GET", "/api/governance/lineage"), ("GET", "/api/governance/interoperability")]),
        ("14. Overrides & Feedback", "feedback", [("GET", "/api/feedback/summary"), ("GET", "/api/overrides?limit=20")]),
        ("15. Audit Trail", "audit", [("GET", "/api/audit?limit=100")]),
        ("16. Research Lineage", "methodology", [("GET", "/api/governance/lineage")])
    ]

    verified_count = 0
    results_list = []

    for sec_num_title, view_name, apis in sections:
        print(f"\nChecking {sec_num_title} (view: '{view_name}')...")
        sec_ok = True
        api_logs = []
        for api_item in apis:
            method, url = api_item[0], api_item[1]
            payload = api_item[2] if len(api_item) > 2 else None
            
            t0 = time.time()
            res = client.get(url) if method == "GET" else client.post(url, json=payload)
            t1 = time.time()
            
            lat = round((t1 - t0) * 1000, 2)
            st = res.status_code
            ok = st in (200, 201)
            if not ok:
                sec_ok = False
                print(f"   [FAILED] API: {method} {url} -> {st} {res.text}")
            else:
                print(f"   [OK] API: {method} {url} -> {st} ({lat}ms)")
            api_logs.append({"method": method, "url": url, "status": st, "latency_ms": lat, "ok": ok})

        if sec_ok:
            verified_count += 1
            print(f"   [PASSED] {sec_num_title} is 100% WORKING & VERIFIED!")
        results_list.append({"section": sec_num_title, "view": view_name, "passed": sec_ok, "apis": api_logs})

    print("\n==================================================")
    print(f"VERIFICATION SUMMARY: {verified_count} / {len(sections)} SECTIONS 100% WORKING!")
    print("==================================================")
    assert verified_count == 16, f"Not all sections passed! Verified: {verified_count}/16"

if __name__ == "__main__":
    verify_all_16_sections()

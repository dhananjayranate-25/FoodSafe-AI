import os
os.environ.setdefault("NUMBA_DISABLE_JIT", "1")

import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
import time
from backend.app.main import app

with TestClient(app) as client:
    assert client.get('/api/health').status_code == 200
    assert client.get('/api/metrics').status_code == 200
    results = client.get('/api/establishments?limit=5').json()['items']
    assert results
    est = results[0]['establishment_id']

    run = client.post('/api/analyze', json={'establishment_id': est}).json()['run_id']
    for _ in range(300):
        data = client.get(f'/api/analyze/{run}').json()
        if data['status'] in ('completed','failed'):
            break
        time.sleep(0.1)
    assert data['status'] == 'completed', data
    result=data['result']
    assert result['risk_score'] >= 0
    assert result['risk_score'] <= 100
    assert 'shap' in result and result['shap']['top_positive']
    assert 'recommendations' in result and result['recommendations']

    assert client.get('/api/priority-queue?capacity=5').status_code == 200
    assert client.post('/api/priority-plan', json={'inspectors':2,'visits_per_day':2,'days':2}).status_code == 200
    assert client.get('/api/shap/global').status_code == 200
    assert client.get('/api/model/versions').status_code == 200
    assert client.post('/api/model/evaluate').status_code == 200
    assert client.get('/').status_code == 200

print('FoodSafe AI verification PASSED')

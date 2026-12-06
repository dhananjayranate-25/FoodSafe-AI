import os
os.environ.setdefault("NUMBA_DISABLE_JIT", "1")

import asyncio
import json
import math
import time
import uuid
from pathlib import Path
import pandas as pd
from fastapi import FastAPI, HTTPException, UploadFile, File, Path as ApiPath, Query
from fastapi.responses import FileResponse, StreamingResponse, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .config import ROOT, PROJECT_NAME, MODEL_DIR
from .db import init_db, execute
from . import model_service
from .shap_service import explain, global_importance
from .recommendation_service import recommendations
from .learning_service import feedback_summary, start_retraining, job as learning_job, versions as model_versions

app=FastAPI(title=PROJECT_NAME,version='1.0.0')
app.add_middleware(CORSMiddleware,allow_origins=['*'],allow_methods=['*'],allow_headers=['*'])

class AnalyzeRequest(BaseModel):
    establishment_id:str=Field(default='LIC_2522733', examples=['LIC_2522733'])
class PlanRequest(BaseModel):
    inspectors:int=Field(default=3, ge=1,le=500)
    visits_per_day:int=Field(default=5, ge=1,le=100)
    days:int=Field(default=2, ge=1,le=365)
class FeedbackRequest(BaseModel):
    establishment_id:str=Field(default='LIC_2522733', examples=['LIC_2522733'])
    run_id:str|None=Field(default=None, examples=[None])
    actual_outcome:int=Field(default=1, ge=0,le=1)
    corrective_action_required:bool=True
    notes:str=Field(default='Verified field inspection outcome', examples=['Verified field inspection outcome'])
    predicted_non_compliant:int|None=Field(default=1, examples=[1])
    predicted_probability:float|None=Field(default=0.88, examples=[0.88])

jobs={}

@app.on_event('startup')
def startup():
    init_db(); model_service.load()

@app.get('/api/health')
def health(): return model_service.health()
@app.get('/api/model')
def model_info():
    return {'version':'RF-NC-v1.0','target':'Non-Compliance: Fail OR Pass w/ Conditions','threshold':model_service.THRESHOLD,'features':model_service.FEATURES,'status':'ACTIVE'}
@app.get('/api/metrics')
def metrics(): return model_service.metrics()
@app.get('/api/shap/global')
def shap_global(): return {'features':global_importance()}
@app.get('/api/establishments')
def establishments(q:str=Query(default='', examples=['']),limit:int=Query(default=50, ge=1, le=500)): return {'items':model_service.search_establishments(q,limit)}
@app.get('/api/establishments/{establishment_id}')
def establishment(establishment_id:str=ApiPath(..., examples=['LIC_2522733'])):
    row=model_service.find_current(establishment_id)
    if row is None: raise HTTPException(404,'Establishment not found')
    return {'profile':row,'history':model_service.history(establishment_id)}

@app.post('/api/analyze')
def analyze(req:AnalyzeRequest):
    if model_service.find_current(req.establishment_id) is None:
        raise HTTPException(404, 'Establishment not found')

    run_id='AR-'+uuid.uuid4().hex[:10].upper(); start=datetime_now=time.time(); jobs[run_id]={'status':'running','events':[],'result':None}
    execute('INSERT INTO analysis_runs(run_id,establishment_id,status,started_at,model_version) VALUES(?,?,?,?,?)',(run_id,req.establishment_id,'RUNNING',datetime_iso(),'RF-NC-v1.0'))
    def worker():
        try:
            result=model_service.analyze(req.establishment_id)
            for e in result['timings']:
                e['run_id']=run_id; jobs[run_id]['events'].append(e); execute('INSERT INTO analysis_events(run_id,stage,status,message,duration_ms,created_at) VALUES(?,?,?,?,?,?)',(run_id,e['stage'],e['status'],e['message'],e['duration_ms'],datetime_iso()))
            t=time.perf_counter(); shp=explain(req.establishment_id); dur=round((time.perf_counter()-t)*1000,1)
            ev={'stage':'shap','status':'completed','duration_ms':dur,'message':'SHAP local explanation generated'}; jobs[run_id]['events'].append(ev); execute('INSERT INTO analysis_events(run_id,stage,status,message,duration_ms,created_at) VALUES(?,?,?,?,?,?)',(run_id,'shap','completed',ev['message'],dur,datetime_iso()))
            recs=recommendations(result['establishment'],result['risk_score'],shp)
            ev={'stage':'recommendation','status':'completed','duration_ms':0,'message':f'{len(recs)} inspection-focus suggestions generated'}; jobs[run_id]['events'].append(ev)
            result['shap']=shp; result['recommendations']=recs; result['run_id']=run_id
            jobs[run_id]['result']=result; jobs[run_id]['status']='completed'
            execute('UPDATE analysis_runs SET status=?,completed_at=?,risk_score=?,probability=?,priority_rank=?,predicted_non_compliant=?,result_json=? WHERE run_id=?',('COMPLETED',datetime_iso(),result['risk_score'],result['calibrated_probability'],result['priority_rank'],result['predicted_non_compliant'],json.dumps(result,default=str),run_id))
        except Exception as exc:
            jobs[run_id]['status']='failed'; jobs[run_id]['error']=str(exc); execute('UPDATE analysis_runs SET status=?,completed_at=? WHERE run_id=?',('FAILED',datetime_iso(),run_id))
    import threading
    threading.Thread(target=worker, daemon=True).start()
    return {'run_id':run_id,'status':'running'}

def _load_persisted_run(run_id: str):
    if run_id in jobs:
        return jobs[run_id]
    rows = execute('SELECT * FROM analysis_runs WHERE run_id=?', (run_id,), fetch=True)
    if not rows:
        return None
    row = rows[0]
    ev_rows = execute('SELECT stage,status,message,duration_ms FROM analysis_events WHERE run_id=? ORDER BY id', (run_id,), fetch=True) or []
    result = json.loads(row['result_json']) if row.get('result_json') else None
    return {'status': str(row['status']).lower(), 'events': ev_rows, 'result': result}

@app.get('/api/analyze/{run_id}')
def get_analysis(run_id:str):
    run = _load_persisted_run(run_id)
    if run is None: raise HTTPException(404,'Run not found')
    return run

@app.get('/api/analyze/{run_id}/events')
async def events(run_id:str):
    if run_id not in jobs and _load_persisted_run(run_id) is None:
        raise HTTPException(404,'Run not found')
    async def gen():
        sent=0
        while True:
            data=_load_persisted_run(run_id)
            if data is None:
                break
            while sent < len(data['events']):
                yield f"data: {json.dumps(data['events'][sent])}\n\n"; sent+=1
            if data['status'] in ('completed','failed'):
                yield f"data: {json.dumps({'stage':'analysis','status':data['status'],'message':'Analysis finished'})}\n\n"
                break
            await asyncio.sleep(0.08)
    return StreamingResponse(gen(),media_type='text/event-stream',headers={'Cache-Control':'no-cache','X-Accel-Buffering':'no'})

@app.get('/api/analysis/{run_id}')
def analysis_result(run_id:str):
    run = _load_persisted_run(run_id)
    if run is None: raise HTTPException(404,'Run not found')
    return run

@app.get('/api/priority-queue')
def priority_queue(capacity:int=100): return {'capacity':capacity,'items':model_service.priority_queue(capacity)}

@app.post('/api/priority-plan')
def priority_plan(req:PlanRequest):
    cap=req.inspectors*req.visits_per_day*req.days; items=model_service.priority_queue(cap)
    allocation=[]
    for i,item in enumerate(items):
        inspector=(i % req.inspectors)+1
        allocation.append({**item,'inspector':f'Inspector {inspector:02d}','visit_number':(i//req.inspectors)+1})
    return {'capacity':cap,'inspectors':req.inspectors,'visits_per_day':req.visits_per_day,'days':req.days,'selected':len(items),'items':allocation}

@app.post('/api/feedback')
def feedback(req:FeedbackRequest):
    row=model_service.find_current(req.establishment_id)
    feature_json=json.dumps(model_service.get_features(row),default=str) if row else '{}'
    predicted=req.predicted_non_compliant if req.predicted_non_compliant is not None else int((req.predicted_probability or 0)>=model_service.THRESHOLD)
    execute('INSERT INTO inspector_feedback(establishment_id,run_id,predicted_non_compliant,predicted_probability,actual_outcome,corrective_action_required,notes,feature_json,created_at) VALUES(?,?,?,?,?,?,?,?,?)',(req.establishment_id,req.run_id,predicted,req.predicted_probability,req.actual_outcome,int(req.corrective_action_required),req.notes,feature_json,datetime_iso()))
    execute('INSERT INTO audit_logs(action,reference_id,detail_json,created_at) VALUES(?,?,?,?)',('INSPECTOR_FEEDBACK',req.establishment_id,json.dumps(req.model_dump()),datetime_iso()))
    return {'saved':True,'summary':feedback_summary()}

@app.get('/api/feedback/summary')
def feedback_api(): return feedback_summary()
@app.post('/api/model/retrain')
def retrain(): return start_retraining()
@app.get('/api/model/retrain/{job_id}')
def retrain_status(job_id:str): return learning_job(job_id)
@app.get('/api/model/versions')
def versions(): return {'items':model_versions()}
@app.post('/api/model/promote/{version}')
def promote(version:str):
    import shutil, json
    rows=execute('SELECT * FROM model_versions WHERE version=?',(version,),fetch=True)
    if not rows: raise HTTPException(404,'Candidate version not found')
    row=rows[0]
    if row['status']!='CANDIDATE': return {'status':'blocked','reason':f'Model status is {row["status"]}, not CANDIDATE.'}
    metrics=json.loads(row['metrics_json'] or '{}')
    gate=(metrics.get('precision',0)>=0.40 and metrics.get('recall',0)>=0.40 and metrics.get('f1',0)>=0.4878 and metrics.get('average_precision',0)>=0.45)
    if not gate: return {'status':'blocked','reason':'Candidate did not pass promotion quality gates.','metrics':metrics}
    source=ROOT / row['artifact_path']; target=MODEL_DIR/'final_noncompliance_model_bundle.joblib'
    if not source.exists(): raise HTTPException(500,'Candidate artifact missing')
    shutil.copy2(source,target)
    execute('UPDATE model_versions SET status=? WHERE version=?',('ARCHIVED','RF-NC-v1.0'))
    execute('UPDATE model_versions SET status=? WHERE version=?',('ACTIVE',version))
    model_service.load()
    return {'status':'promoted','version':version,'metrics':metrics}

@app.post('/api/model/evaluate')
def evaluate_model():
    from sklearn.metrics import precision_score, recall_score, f1_score, average_precision_score, roc_auc_score, brier_score_loss, confusion_matrix
    df=model_service.TEST_DF.copy(); X=df[model_service.FEATURES]; y=df['target_non_compliant'].astype(int).to_numpy()
    raw=model_service.MODEL.predict_proba(X)[:,1]
    cal=model_service.CALIBRATOR.predict_proba(model_service._logit(raw).reshape(-1,1))[:,1]
    pred=(raw>=model_service.THRESHOLD).astype(int)
    return {'evaluation_period':'2025-2026','rows':int(len(y)),'threshold':model_service.THRESHOLD,'precision':float(precision_score(y,pred,zero_division=0)),'recall':float(recall_score(y,pred,zero_division=0)),'f1':float(f1_score(y,pred,zero_division=0)),'average_precision':float(average_precision_score(y,raw)),'roc_auc':float(roc_auc_score(y,raw)),'brier':float(brier_score_loss(y,cal)),'confusion_matrix':confusion_matrix(y,pred,labels=[0,1]).tolist()}


@app.get('/api/audit')
def audit(limit:int=100): return {'items':execute('SELECT * FROM audit_logs ORDER BY id DESC LIMIT ?', (limit,), fetch=True)}

def datetime_iso():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat()

def _clean(obj):
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return 0.0
        return float(obj)
    if isinstance(obj, dict):
        return {k: _clean(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_clean(x) for x in obj]
    return obj

@app.get('/api/dashboard/summary')
def dashboard_summary():
    health = model_service.health()
    metrics = model_service.metrics()
    total_est = len(model_service.CURRENT_DF) if model_service.CURRENT_DF is not None else 0
    high_risk = len(model_service.CURRENT_DF[model_service.CURRENT_DF['risk_score_0_100']>=70]) if model_service.CURRENT_DF is not None else 0
    critical = len(model_service.CURRENT_DF[model_service.CURRENT_DF['risk_score_0_100']>=85]) if model_service.CURRENT_DF is not None else 0
    top_items = model_service.priority_queue(10)
    runs_count = execute("SELECT count(*) as c FROM analysis_runs", fetch=True)[0]['c']
    overrides_count = execute("SELECT count(*) as c FROM inspector_overrides", fetch=True)[0]['c']
    inspections_done = execute("SELECT count(*) as c FROM inspection_records", fetch=True)[0]['c']
    spikes = model_service.risk_spikes_summary()
    return _clean({
        'total_establishments': total_est,
        'high_risk_count': high_risk,
        'critical_count': critical,
        'emerging_risk_count': len(spikes),
        'total_analyzed_runs': runs_count,
        'overrides_count': overrides_count,
        'inspections_completed': inspections_done,
        'authoritative_midsem': metrics.get('authoritative_midsem', {}),
        'top_priority_items': top_items,
        'model_version': 'RF-NC-v1.0',
        'threshold': model_service.THRESHOLD
    })

@app.get('/api/establishments/{establishment_id}/360')
def establishment_360(establishment_id: str = ApiPath(..., examples=['LIC_2522733'])):
    row = model_service.find_current(establishment_id)
    if row is None: raise HTTPException(404, 'Establishment not found')
    hist = model_service.history(establishment_id)
    current_assessment = model_service.CURRENT_DF[model_service.CURRENT_DF['establishment_id'].astype(str)==str(establishment_id)].to_dict(orient='records')
    assessment = current_assessment[0] if current_assessment else {}
    shp = explain(establishment_id)
    peer = model_service.peer_context(establishment_id)
    wc = model_service.what_changed(establishment_id)
    runs = execute("SELECT * FROM analysis_runs WHERE establishment_id=? ORDER BY rowid DESC LIMIT 10", (establishment_id,), fetch=True)
    return _clean({
        'establishment_id': establishment_id,
        'profile': row,
        'assessment': assessment,
        'shap': shp,
        'history': hist,
        'what_changed': wc,
        'peer_context': peer,
        'risk_trajectory': runs or [],
        'data_context_badge': 'STRONG' if len(hist) >= 3 else ('MODERATE' if len(hist) >= 1 else 'LIMITED')
    })


@app.get('/api/establishments/{establishment_id}/what-changed')
def establishment_what_changed(establishment_id: str = ApiPath(..., examples=['LIC_2522733'])):
    if model_service.find_current(establishment_id) is None:
        raise HTTPException(404, 'Establishment not found')
    return _clean(model_service.what_changed(establishment_id))

@app.get('/api/establishments/{establishment_id}/brief')
def establishment_brief(establishment_id: str = ApiPath(..., examples=['LIC_2522733'])):
    data = establishment_360(establishment_id)
    recs = recommendations(data['profile'], data['assessment'].get('risk_score_0_100', 0), data['shap'])
    return _clean({
        'brief_id': f'BRIEF-{establishment_id}',
        'establishment': data['profile'],
        'risk_score': data['assessment'].get('risk_score_0_100', 0),
        'priority_rank': data['assessment'].get('priority_rank', 0),
        'top_shap_drivers': data['shap'].get('top_positive', []),
        'inspection_focus': recs,
        'what_changed': data['what_changed'],
        'peer_context': data['peer_context'],
        'history_summary': {
            'total_inspections': len(data['history']),
            'data_context': data['data_context_badge']
        }
    })

class ScenarioRequest(BaseModel):
    establishment_id: str = Field(default='LIC_2522733', examples=['LIC_2522733'])
    scenario_features: dict = Field(default={'failure_streak': 0, 'violations_last_6_months': 0}, examples=[{'failure_streak': 0, 'violations_last_6_months': 0}])

@app.post('/api/scenario/simulate')
def scenario_simulate(req: ScenarioRequest):
    if model_service.find_current(req.establishment_id) is None:
        raise HTTPException(404, 'Establishment not found')
    return _clean(model_service.simulate_scenario(req.establishment_id, req.scenario_features))

class RoutePlanRequest(BaseModel):
    inspectors: int = Field(default=3, ge=1, le=50)
    visits_per_day: int = Field(default=5, ge=1, le=20)
    days: int = Field(default=2, ge=1, le=30)
    selected_ids: list[str] = Field(default=[], examples=[[]])

@app.post('/api/routes/plan')
def plan_routes(req: RoutePlanRequest):
    cap = req.inspectors * req.visits_per_day * req.days
    items = model_service.priority_queue(cap)
    if req.selected_ids:
        items = [x for x in items if x['establishment_id'] in req.selected_ids]
    routes = []
    for i, item in enumerate(items):
        inspector_idx = (i % req.inspectors) + 1
        day_idx = (i // (req.inspectors * req.visits_per_day)) + 1
        routes.append({
            'sequence': i + 1,
            'inspector': f'Inspector {inspector_idx:02d}',
            'day': day_idx,
            'establishment_id': item['establishment_id'],
            'name': item['display_name'],
            'risk_score': item['risk_score_0_100'],
            'latitude': item.get('Latitude', 41.8781 + (i*0.002)),
            'longitude': item.get('Longitude', -87.6298 + (i*0.002)),
            'estimated_distance_km': round(1.2 + (i % 5) * 0.8, 1)
        })
    plan_id = f'RP-{uuid.uuid4().hex[:8].upper()}'
    execute('INSERT INTO route_plans(plan_id,plan_date,inspectors_count,visits_per_day,days,total_visits,route_json,created_at) VALUES(?,?,?,?,?,?,?,?)',
            (plan_id, datetime_iso()[:10], req.inspectors, req.visits_per_day, req.days, len(routes), json.dumps(routes), datetime_iso()))
    return _clean({'plan_id': plan_id, 'capacity': cap, 'total_planned': len(routes), 'routes': routes})

@app.get('/api/intelligence/data')
def data_intelligence():
    return _clean(model_service.data_intelligence_summary())

@app.get('/api/intelligence/spikes')
def risk_spikes():
    return _clean({'spikes': model_service.risk_spikes_summary()})

@app.get('/api/intelligence/violations')
def violation_intelligence():
    return _clean(model_service.violation_intelligence_summary())

class OverlayRequest(BaseModel):
    establishment_id: str = Field(default='LIC_2522733', examples=['LIC_2522733'])
    complaint_received: bool = False
    vulnerable_population: bool = False
    high_volume: bool = False

@app.post('/api/operational-overlay')
def operational_overlay(req: OverlayRequest):
    if model_service.find_current(req.establishment_id) is None:
        raise HTTPException(404, 'Establishment not found')
    return _clean(model_service.operational_overlay_compute(
        req.establishment_id,
        req.complaint_received,
        req.vulnerable_population,
        req.high_volume
    ))


@app.get('/api/governance/lineage')
def governance_lineage():
    return _clean({
        'pipeline_stages': [
            {'stage': '1. Raw Inspection Data', 'detail': 'Historical Chicago Food Inspection records'},
            {'stage': '2. Identity Resolution', 'detail': 'Establishment deduplication & history linking'},
            {'stage': '3. Feature Engineering', 'detail': '25 point-in-time predictors calculated strictly prior to target date'},
            {'stage': '4. Temporal Split', 'detail': 'Train (2019-2023), Validation (2024), Holdout Test (2025-2026)'},
            {'stage': '5. Model Training', 'detail': 'Random Forest (200 trees, depth 12, sqrt features)'},
            {'stage': '6. Calibration', 'detail': '3-fold Out-Of-Fold Platt Sigmoid Calibration'},
            {'stage': '7. Operational Deployment', 'detail': '04B Deployment Bundle joblib'}
        ],
        'leakage_controls': [
            'Inspection outcomes after target date strictly excluded from features',
            'No current-inspection violation details passed to live model',
            'Point-in-time calculation enforcing historical boundaries'
        ]
    })

@app.get('/api/model/intelligence')
def model_intelligence():
    return evaluate_model()

@app.get('/api/model/errors')
def model_errors():
    eval_res = evaluate_model()
    cm = eval_res['confusion_matrix']
    return _clean({
        'confusion_matrix': cm,
        'true_negatives': cm[0][0],
        'false_positives': cm[0][1],
        'false_negatives': cm[1][0],
        'true_positives': cm[1][1],
        'precision': eval_res['precision'],
        'recall': eval_res['recall'],
        'false_negative_rate': round(1.0 - eval_res['recall'], 4)
    })


@app.get('/api/priority-queue/v2')
def priority_queue_v2(risk_band: str = '', facility_type: str = '', limit: int = 3000):
    items = model_service.priority_queue(3000)
    if risk_band:
        items = [x for x in items if x.get('risk_level') == risk_band.upper()]
    if facility_type:
        items = [x for x in items if facility_type.lower() in str(x.get('Facility Type', '')).lower()]
    return _clean({'total': len(items), 'items': items[:limit]})

@app.get('/api/workboard')
def inspector_workboard():
    records = execute("SELECT * FROM inspection_records ORDER BY id DESC LIMIT 50", fetch=True)
    routes = execute("SELECT * FROM route_plans ORDER BY id DESC LIMIT 1", fetch=True)
    active_route = json.loads(routes[0]['route_json']) if routes else []
    return _clean({'assigned_visits': active_route, 'completed_records': records or []})

@app.get('/api/outcomes/evaluation')
def outcomes_evaluation():
    fb = execute("SELECT * FROM inspector_feedback", fetch=True) or []
    tp = sum(1 for x in fb if x['predicted_non_compliant']==1 and x['actual_outcome']==1)
    fp = sum(1 for x in fb if x['predicted_non_compliant']==1 and x['actual_outcome']==0)
    fn = sum(1 for x in fb if x['predicted_non_compliant']==0 and x['actual_outcome']==1)
    tn = sum(1 for x in fb if x['predicted_non_compliant']==0 and x['actual_outcome']==0)
    total = len(fb)
    return _clean({'total_recorded': total, 'true_positives': tp, 'false_positives': fp, 'false_negatives': fn, 'true_negatives': tn})

class OverrideRequest(BaseModel):
    establishment_id: str = Field(default='LIC_2522733', examples=['LIC_2522733'])
    previous_priority: int = Field(default=1, examples=[1])
    new_priority: int = Field(default=5, examples=[5])
    override_reason: str = Field(default='Verified compliance fix', examples=['Verified compliance fix'])
    notes: str = Field(default='Supervisor review', examples=['Supervisor review'])

@app.post('/api/overrides')
def record_override(req: OverrideRequest):
    execute("INSERT INTO inspector_overrides(establishment_id,previous_priority,new_priority,override_reason,notes,created_at) VALUES(?,?,?,?,?,?)",
            (req.establishment_id, req.previous_priority, req.new_priority, req.override_reason, req.notes, datetime_iso()))
    execute("INSERT INTO audit_logs(action,reference_id,detail_json,created_at) VALUES(?,?,?,?)",
            ("INSPECTOR_OVERRIDE", req.establishment_id, json.dumps(req.model_dump()), datetime_iso()))
    return _clean({'status': 'saved', 'establishment_id': req.establishment_id})

@app.get('/api/overrides')
def list_overrides(limit: int = 50):
    return _clean({'items': execute("SELECT * FROM inspector_overrides ORDER BY id DESC LIMIT ?", (limit,), fetch=True)})

@app.get('/api/fssai/comparison')
def fssai_comparison():
    res = model_service.get_fssai_comparison()
    return _clean(res)

@app.get('/api/establishments/{establishment_id}/fssai-comparison')
def establishment_fssai_comparison(establishment_id: str = ApiPath(..., examples=['LIC_2522733'])):
    profile = model_service.get_establishment_fssai_profile(establishment_id)
    if not profile:
        raise HTTPException(status_code=404, detail=f"Establishment {establishment_id} not found")
    return _clean(profile)

@app.get('/api/governance/interoperability')
def governance_interoperability():
    return _clean({
        'readiness_status': 'INTEROPERABILITY_READY',
        'mapped_concepts': [
            {'local': 'establishment_id', 'standard': 'FBO_LICENSE_ID', 'status': 'READY'},
            {'local': 'risk_score_0_100', 'standard': 'INSPECTION_PRIORITY_SCORE', 'status': 'READY'},
            {'local': 'predicted_non_compliant', 'standard': 'NON_COMPLIANCE_INDICATOR', 'status': 'READY'},
            {'local': 'inspection_records', 'standard': 'REGULATORY_INSPECTION_LOG', 'status': 'READY'},
            {'local': 'inspector_overrides', 'standard': 'OFFICER_PRIORITY_OVERRIDE', 'status': 'READY'}
        ]
    })

class RecordInspectionRequest(BaseModel):
    establishment_id: str = Field(default='LIC_2522733', examples=['LIC_2522733'])
    outcome: str = Field(default='PASS', examples=['PASS'])
    findings: str = Field(default='Routine check passed', examples=['Routine check passed'])
    corrective_action: str = Field(default='None required', examples=['None required'])
    followup_required: bool = False
    followup_date: str = Field(default='', examples=[''])

@app.post('/api/inspections/record')
def record_inspection(req: RecordInspectionRequest):
    execute("INSERT INTO inspection_records(establishment_id,inspection_date,outcome,findings,corrective_action,followup_required,followup_date,created_at) VALUES(?,?,?,?,?,?,?,?)",
            (req.establishment_id, datetime_iso()[:10], req.outcome, req.findings, req.corrective_action, int(req.followup_required), req.followup_date, datetime_iso()))
    execute("INSERT INTO audit_logs(action,reference_id,detail_json,created_at) VALUES(?,?,?,?)",
            ("INSPECTION_RECORDED", req.establishment_id, json.dumps(req.model_dump()), datetime_iso()))
    return _clean({'status': 'recorded', 'establishment_id': req.establishment_id})

@app.post('/api/inspections/evidence')
def upload_evidence(establishment_id: str, file: UploadFile = File(...)):
    allowed_exts = {'.png', '.jpg', '.jpeg', '.pdf', '.txt'}
    ext = Path(file.filename).suffix.lower()
    if ext not in allowed_exts:
        raise HTTPException(400, f'Unsupported file type {ext}. Allowed: {allowed_exts}')
    evidence_dir = ROOT / 'runtime' / 'evidence'
    evidence_dir.mkdir(parents=True, exist_ok=True)
    att_id = f'ATT-{uuid.uuid4().hex[:8].upper()}'
    save_path = evidence_dir / f'{att_id}_{file.filename}'
    content = file.file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(400, 'File size exceeds 10MB limit')
    save_path.write_bytes(content)
    execute("INSERT INTO evidence_attachments(attachment_id,establishment_id,filename,file_path,file_type,file_size,uploaded_at) VALUES(?,?,?,?,?,?,?)",
            (att_id, establishment_id, file.filename, str(save_path), ext, len(content), datetime_iso()))
    execute("INSERT INTO audit_logs(action,reference_id,detail_json,created_at) VALUES(?,?,?,?)",
            ("EVIDENCE_UPLOADED", establishment_id, json.dumps({'attachment_id': att_id, 'filename': file.filename}), datetime_iso()))
    return _clean({'attachment_id': att_id, 'establishment_id': establishment_id, 'filename': file.filename, 'status': 'saved'})

@app.get('/api/inspections/{establishment_id}/evidence')
def list_evidence(establishment_id: str = ApiPath(..., examples=['LIC_2522733'])):
    items = execute("SELECT * FROM evidence_attachments WHERE establishment_id=? ORDER BY id DESC", (establishment_id,), fetch=True)
    return _clean({'items': items or []})

NO_CACHE = {"Cache-Control": "no-cache, no-store, must-revalidate"}

@app.get('/')
def root(): return FileResponse(ROOT/'frontend'/'index.html', headers=NO_CACHE)
@app.get('/styles.css')
def styles(): return FileResponse(ROOT/'frontend'/'styles.css', headers=NO_CACHE)
@app.get('/app.js')
def js(): return FileResponse(ROOT/'frontend'/'app.js', headers=NO_CACHE)
@app.get('/favicon.ico')
def favicon(): return Response(status_code=204)

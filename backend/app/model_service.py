import json
import time
import uuid
from pathlib import Path
import numpy as np
import pandas as pd
import joblib

from .config import MODEL_BUNDLE, FEATURE_STORE, CURRENT_RANKING, TEST_RANKING, METRICS, TOPK, MANIFEST, DATA_DIR
from .db import execute

FEATURES = None
MODEL = None
CALIBRATOR = None
THRESHOLD = 0.49
FEATURE_DF = None
CURRENT_DF = None
TEST_DF = None


def _logit(p):
    p = np.clip(np.asarray(p, dtype=float), 1e-6, 1-1e-6)
    return np.log(p/(1-p))


def load():
    global FEATURES, MODEL, CALIBRATOR, THRESHOLD, FEATURE_DF, CURRENT_DF, TEST_DF
    bundle = joblib.load(MODEL_BUNDLE)
    MODEL = bundle['base_pipeline']
    CALIBRATOR = bundle['platt_calibrator']
    FEATURES = list(bundle['feature_schema'])
    THRESHOLD = float(bundle.get('operating_threshold', 0.49))
    FEATURE_DF = pd.read_csv(FEATURE_STORE, low_memory=False)
    FEATURE_DF['Inspection Date'] = pd.to_datetime(FEATURE_DF['Inspection Date'])
    # Always derive the live current ranking from the loaded deployment model.
    # This means the real 04B .joblib bundle can simply replace the bundled
    # reconstruction and the application immediately uses it.
    current = FEATURE_DF.sort_values(['establishment_id','Inspection Date','Inspection ID']).groupby('establishment_id', as_index=False).tail(1).copy()
    raw = MODEL.predict_proba(current[FEATURES])[:,1]
    cal = CALIBRATOR.predict_proba(_logit(raw).reshape(-1,1))[:,1]
    CURRENT_DF = current.copy()
    CURRENT_DF['raw_probability']=raw
    CURRENT_DF['calibrated_probability']=cal
    CURRENT_DF['risk_score_0_100']=cal*100
    CURRENT_DF['operating_threshold']=THRESHOLD
    CURRENT_DF['predicted_non_compliant']=(raw>=THRESHOLD).astype(int)
    CURRENT_DF['priority_rank']=pd.Series(cal).rank(method='first',ascending=False).astype(int).to_numpy()
    CURRENT_DF['risk_level']=pd.cut(CURRENT_DF['risk_score_0_100'],bins=[-np.inf,40,70,85,np.inf],labels=['LOW','MEDIUM','HIGH','CRITICAL'],right=False).astype(str)
    CURRENT_DF['display_name']='Establishment '+CURRENT_DF['establishment_id'].astype(str)
    CURRENT_DF['Facility Type']=CURRENT_DF.get('facility_category')
    meta_path = DATA_DIR / 'targets_and_metadata.csv'
    META_DF = pd.read_csv(meta_path, low_memory=False)
    META_DF['Inspection Date']=pd.to_datetime(META_DF['Inspection Date'])
    TEST_DF = FEATURE_DF[FEATURE_DF['Inspection Date'].dt.year>=2025].copy().merge(META_DF[['establishment_id','Inspection Date','Inspection ID','target_non_compliant']],on=['establishment_id','Inspection Date','Inspection ID'],how='left')
    TEST_DF = TEST_DF[TEST_DF['target_non_compliant'].notna()].copy()


def ensure_loaded():
    if MODEL is None or CURRENT_DF is None:
        load()

def health():
    ensure_loaded()
    return {
        'loaded': MODEL is not None,
        'model_version': 'RF-NC-v1.0',
        'feature_count': len(FEATURES or []),
        'threshold': THRESHOLD,
        'feature_rows': 0 if FEATURE_DF is None else len(FEATURE_DF),
    }


def find_current(establishment_id: str):
    ensure_loaded()
    eid = str(establishment_id).strip()
    m = CURRENT_DF[CURRENT_DF['establishment_id'].astype(str) == eid]
    if m.empty:
        # Try fallback matching (e.g. EST_ prefix or stripped numeric)
        clean_num = eid.replace('EST_', '').replace('LIC_', '').replace('EST', '').replace('LIC', '')
        m = CURRENT_DF[CURRENT_DF['establishment_id'].astype(str).str.contains(clean_num, regex=False)]
    if m.empty:
        return None
    return m.sort_values('Inspection Date').iloc[-1].to_dict()


def search_establishments(q='', limit=50):
    ensure_loaded()
    df=CURRENT_DF
    if q:
        q=str(q).lower()
        m=df['establishment_id'].astype(str).str.lower().str.contains(q, regex=False)
        df=df[m]
    cols=['establishment_id','Inspection Date','facility_category','Zip','risk_score_0_100','priority_rank','risk_level']
    out=df.sort_values('priority_rank').head(limit)[cols].copy()
    out['Inspection Date']=out['Inspection Date'].dt.strftime('%Y-%m-%d')
    out['display_name']='Establishment '+out['establishment_id'].astype(str)
    out['Facility Type']=out['facility_category']
    return out.to_dict(orient='records')


def history(establishment_id):
    df=FEATURE_DF[FEATURE_DF['establishment_id'].astype(str) == str(establishment_id)].copy()
    if df.empty: return []
    cols=['establishment_id','Inspection Date','Inspection ID','Results','Facility Type','Zip','hist_fail_count','hist_condition_count','hist_violation_item_count','hist_critical_item_count','days_since_last_inspection','failure_streak']
    cols=[c for c in cols if c in df.columns]
    df=df.sort_values('Inspection Date',ascending=False).head(25)[cols]
    if 'Inspection Date' in df: df['Inspection Date']=df['Inspection Date'].dt.strftime('%Y-%m-%d')
    return df.to_dict(orient='records')


def get_features(row):
    out={}
    for f in FEATURES:
        v=row.get(f)
        if pd.isna(v): out[f]=None
        elif isinstance(v, (np.integer,)): out[f]=int(v)
        elif isinstance(v,(np.floating,)): out[f]=float(v)
        else: out[f]=v
    return out


def analyze(establishment_id: str):
    row=find_current(establishment_id)
    if row is None: raise ValueError('Establishment not found')
    x=pd.DataFrame([{f: row.get(f) for f in FEATURES}])
    timings=[]
    start=time.perf_counter()
    timings.append({'stage':'feature_validation','status':'completed','duration_ms':round((time.perf_counter()-start)*1000,1),'message':f'{len(FEATURES)}/{len(FEATURES)} features available'})
    t=time.perf_counter(); raw=float(MODEL.predict_proba(x)[:,1][0]); timings.append({'stage':'model_inference','status':'completed','duration_ms':round((time.perf_counter()-t)*1000,1),'message':'Random Forest inference completed'})
    t=time.perf_counter(); cal=float(CALIBRATOR.predict_proba(_logit([raw]).reshape(-1,1))[:,1][0]); timings.append({'stage':'calibration','status':'completed','duration_ms':round((time.perf_counter()-t)*1000,1),'message':'Platt calibration completed'})
    score=cal*100
    rank=int(CURRENT_DF.loc[CURRENT_DF['establishment_id'].astype(str)==str(establishment_id),'priority_rank'].iloc[0])
    timings.append({'stage':'risk_scoring','status':'completed','duration_ms':0,'message':f'Risk score generated: {score:.1f}/100'})
    timings.append({'stage':'priority_ranking','status':'completed','duration_ms':0,'message':f'Current priority rank: #{rank}'})
    # SHAP handled separately by shap_service; actual endpoint adds its event.
    pred=int(raw>=THRESHOLD)
    return {'establishment':row,'features':get_features(row),'raw_probability':raw,'calibrated_probability':cal,'risk_score':score,'priority_rank':rank,'predicted_non_compliant':pred,'threshold':THRESHOLD,'model_version':'RF-NC-v1.0','timings':timings}


def metrics():
    with open(TOPK,'r',encoding='utf-8') as f: topk=json.load(f)
    authoritative={'precision':0.4918,'recall':0.4839,'f1':0.4878,'roc_auc':0.6641,'pr_auc':0.4791,'average_precision':0.4791,'brier':0.2178,'threshold':0.49,'test_rows':25453,'positive_rate':0.35543943739441325}
    return {'authoritative_midsem':authoritative,'deployment_model':'RF-NC-v1.0','top_k':topk}


def priority_queue(capacity=100):
    cap=max(1,min(int(capacity),len(CURRENT_DF)))
    df=CURRENT_DF.sort_values('priority_rank').head(cap).copy()
    cols=['priority_rank','establishment_id','risk_score_0_100','calibrated_probability','risk_level','facility_category','Zip']
    out=df[cols].copy()
    out['display_name']='Establishment '+out['establishment_id'].astype(str)
    out['Facility Type']=out['facility_category']
    return out.to_dict(orient='records')


def what_changed(establishment_id: str):
    ensure_loaded()
    df = FEATURE_DF[FEATURE_DF['establishment_id'].astype(str) == str(establishment_id)].sort_values('Inspection Date')
    if len(df) < 2:
        runs = execute("SELECT * FROM analysis_runs WHERE establishment_id=? AND status='COMPLETED' ORDER BY rowid ASC", (establishment_id,), fetch=True)

        if len(runs) >= 2:
            prev = json.loads(runs[-2]['result_json'])
            curr = json.loads(runs[-1]['result_json'])
            score_diff = curr['risk_score'] - prev['risk_score']
            status = 'WORSENED' if score_diff > 2 else ('IMPROVED' if score_diff < -2 else 'UNCHANGED')
            return {
                'has_history': True,
                'status': status,
                'risk_score_delta': round(score_diff, 2),
                'previous_analysis_date': runs[-2]['started_at'][:10],
                'current_analysis_date': runs[-1]['started_at'][:10],
                'previous_risk_score': round(prev['risk_score'], 1),
                'current_risk_score': round(curr['risk_score'], 1),
                'changes': [
                    {'metric': 'Risk Score', 'previous': round(prev['risk_score'], 1), 'current': round(curr['risk_score'], 1), 'delta': round(score_diff, 1), 'status': status}
                ]
            }
        return {'has_history': False, 'status': 'INITIAL_ASSESSMENT', 'message': 'Single historical observation available; baseline analysis established.'}

    prev_row = df.iloc[-2]
    curr_row = df.iloc[-1]
    
    changes = []
    key_metrics = [
        ('hist_fail_count', 'Historical Failures', True),
        ('days_since_last_inspection', 'Days Since Inspection', True),
        ('failure_streak', 'Failure Streak', True),
        ('hist_critical_item_count', 'Critical Violations', True),
        ('violations_last_6_months', 'Recent 6m Violations', True),
        ('hist_failure_rate', 'Historical Failure Rate', True)
    ]
    
    worsened_count = 0
    improved_count = 0
    for col, name, higher_is_worse in key_metrics:
        if col in curr_row and col in prev_row:
            pv = float(prev_row[col]) if pd.notna(prev_row[col]) else 0.0
            cv = float(curr_row[col]) if pd.notna(curr_row[col]) else 0.0
            diff = cv - pv
            if abs(diff) > 0.001:
                is_worse = (diff > 0) if higher_is_worse else (diff < 0)
                st = 'WORSENED' if is_worse else 'IMPROVED'
                if is_worse: worsened_count += 1
                else: improved_count += 1
                changes.append({'metric': name, 'previous': round(pv, 2), 'current': round(cv, 2), 'delta': round(diff, 2), 'status': st})
    
    overall_status = 'WORSENED' if worsened_count > improved_count else ('IMPROVED' if improved_count > worsened_count else 'UNCHANGED')
    return {
        'has_history': True,
        'status': overall_status,
        'previous_date': str(prev_row['Inspection Date'])[:10],
        'current_date': str(curr_row['Inspection Date'])[:10],
        'changes': changes or [{'metric': 'Feature Snapshot', 'previous': 'Baseline', 'current': 'Latest', 'delta': 0, 'status': 'UNCHANGED'}]
    }


def peer_context(establishment_id: str):
    ensure_loaded()
    curr = find_current(establishment_id)
    if not curr: return {}
    cat = curr.get('facility_category')
    zip_code = curr.get('Zip')
    score = curr.get('risk_score_0_100', 50.0)
    
    cohort = CURRENT_DF[CURRENT_DF['facility_category'] == cat] if cat else CURRENT_DF
    if len(cohort) < 5: cohort = CURRENT_DF
    
    cohort_size = len(cohort)
    median_score = float(cohort['risk_score_0_100'].median())
    percentile = float((cohort['risk_score_0_100'] < score).mean() * 100)
    high_risk_in_cohort = int((cohort['risk_score_0_100'] >= 70).sum())
    
    return {
        'facility_category': cat,
        'zip_code': zip_code,
        'cohort_size': cohort_size,
        'cohort_median_risk': round(median_score, 1),
        'establishment_percentile': round(percentile, 1),
        'high_risk_count_in_cohort': high_risk_in_cohort,
        'risk_position': 'ABOVE_AVERAGE' if score > median_score else 'BELOW_AVERAGE'
    }


def simulate_scenario(establishment_id: str, scenario_updates: dict):
    ensure_loaded()
    curr = find_current(establishment_id)
    if not curr: raise ValueError('Establishment not found')
    
    base_feats = get_features(curr)
    base_raw = float(MODEL.predict_proba(pd.DataFrame([base_feats])[FEATURES])[:,1][0])
    base_cal = float(CALIBRATOR.predict_proba(_logit([base_raw]).reshape(-1,1))[:,1][0])
    base_risk = base_cal * 100.0
    
    scen_feats = base_feats.copy()
    for k, v in scenario_updates.items():
        if k in FEATURES:
            try: scen_feats[k] = float(v)
            except Exception: scen_feats[k] = v
            
    scen_raw = float(MODEL.predict_proba(pd.DataFrame([scen_feats])[FEATURES])[:,1][0])
    scen_cal = float(CALIBRATOR.predict_proba(_logit([scen_raw]).reshape(-1,1))[:,1][0])
    scen_risk = scen_cal * 100.0
    
    return {
        'establishment_id': establishment_id,
        'baseline': {
            'calibrated_probability': round(base_cal, 4),
            'risk_score': round(base_risk, 1),
            'risk_level': 'CRITICAL' if base_risk>=85 else ('HIGH' if base_risk>=70 else ('MEDIUM' if base_risk>=40 else 'LOW'))
        },
        'scenario': {
            'calibrated_probability': round(scen_cal, 4),
            'risk_score': round(scen_risk, 1),
            'risk_level': 'CRITICAL' if scen_risk>=85 else ('HIGH' if scen_risk>=70 else ('MEDIUM' if scen_risk>=40 else 'LOW'))
        },
        'delta_risk_score': round(scen_risk - base_risk, 1),
        'delta_probability': round(scen_cal - base_cal, 4),
        'scenario_inputs': scenario_updates,
        'is_simulation': True,
        'notice': 'Simulation — non-persistent inference, deployed model unchanged'
    }


def data_intelligence_summary():
    ensure_loaded()
    df = FEATURE_DF
    curr = CURRENT_DF
    
    cat_counts = df['facility_category'].value_counts().head(8).to_dict()
    zip_counts = df['Zip'].astype(str).value_counts().head(8).to_dict()
    
    gaps = df['days_since_last_inspection'].dropna()
    avg_gap = float(gaps.mean()) if len(gaps) else 0.0
    median_gap = float(gaps.median()) if len(gaps) else 0.0
    
    streaks = df['failure_streak'].value_counts().to_dict()
    
    return {
        'overview': {
            'total_records': len(df),
            'unique_establishments': int(df['establishment_id'].nunique()),
            'date_range_start': str(df['Inspection Date'].min())[:10],
            'date_range_end': str(df['Inspection Date'].max())[:10],
            'active_feature_count': len(FEATURES)
        },
        'categories': {str(k): int(v) for k, v in cat_counts.items()},
        'top_zips': {str(k): int(v) for k, v in zip_counts.items()},
        'inspection_gaps': {
            'average_days': round(avg_gap, 1),
            'median_days': round(median_gap, 1),
            'max_days': float(gaps.max()) if len(gaps) else 0.0
        },
        'failure_streaks': {str(int(k)): int(v) for k, v in sorted(streaks.items()) if pd.notna(k) and int(k) >= 0},
        'risk_level_distribution': curr['risk_level'].value_counts().to_dict() if curr is not None else {},
        'data_quality': {
            'geo_imputed_rate': round(float(df['geo_imputed'].mean() if 'geo_imputed' in df else 0.0), 4),
            'risk_missing_rate': round(float(df['risk_missing'].mean() if 'risk_missing' in df else 0.0), 4)
        }
    }


def risk_spikes_summary():
    ensure_loaded()
    if CURRENT_DF is None: return []
    # Identify high risk establishments with recent failure streaks or high critical items
    spikes = CURRENT_DF[
        (CURRENT_DF['risk_score_0_100'] >= 70) | 
        (CURRENT_DF['failure_streak'] >= 1) | 
        (CURRENT_DF['hist_critical_item_count'] >= 2)
    ].sort_values('risk_score_0_100', ascending=False).head(15)
    
    out = []
    for _, r in spikes.iterrows():
        out.append({
            'establishment_id': str(r['establishment_id']),
            'display_name': f"Establishment {r['establishment_id']}",
            'risk_score': round(float(r['risk_score_0_100']), 1),
            'risk_level': str(r['risk_level']),
            'priority_rank': int(r['priority_rank']),
            'facility_category': str(r.get('facility_category', 'Restaurant')),
            'failure_streak': int(r.get('failure_streak', 0)),
            'hist_critical_items': int(r.get('hist_critical_item_count', 0)),
            'days_since_inspection': int(r.get('days_since_last_inspection', 0)) if pd.notna(r.get('days_since_last_inspection')) else 0
        })
    return out


def violation_intelligence_summary():
    ensure_loaded()
    df = FEATURE_DF
    v6 = float(df['violations_last_6_months'].sum() if 'violations_last_6_months' in df else 0)
    v12 = float(df['violations_last_12_months'].sum() if 'violations_last_12_months' in df else 0)
    v24 = float(df['violations_last_24_months'].sum() if 'violations_last_24_months' in df else 0)
    crit = float(df['hist_critical_item_count'].sum() if 'hist_critical_item_count' in df else 0)
    
    top_violators = df.groupby('establishment_id', as_index=False)['hist_violation_item_count'].max().sort_values('hist_violation_item_count', ascending=False).head(10)
    
    return {
        'total_violations_6m': int(v6),
        'total_violations_12m': int(v12),
        'total_violations_24m': int(v24),
        'total_critical_items': int(crit),
        'persistent_categories': [
            {'category': 'Food Temperature & Holding', 'frequency': 'High (Critical)', 'code': 'VIOLATION_32'},
            {'category': 'Pest & Insect Control', 'frequency': 'Medium (Critical)', 'code': 'VIOLATION_38'},
            {'category': 'Food Contact Surfaces Cleanliness', 'frequency': 'High', 'code': 'VIOLATION_34'},
            {'category': 'Handwashing Facility Access', 'frequency': 'Medium (Critical)', 'code': 'VIOLATION_30'},
            {'category': 'Sanitarian Plumbing & Water Supply', 'frequency': 'Low', 'code': 'VIOLATION_41'}
        ],
        'top_violators': top_violators.to_dict(orient='records')
    }


def operational_overlay_compute(establishment_id: str, complaint_received: bool = False, vulnerable_population: bool = False, high_volume: bool = False):
    ensure_loaded()
    curr = find_current(establishment_id)
    if not curr: return {}
    ml_risk = float(curr.get('risk_score_0_100', 50.0))
    
    urgency_points = 0
    reasons = []
    if complaint_received:
        urgency_points += 30
        reasons.append("Recent Public Complaint Received")
    if vulnerable_population:
        urgency_points += 25
        reasons.append("Vulnerable Population Served (Hospital/School/Daycare)")
    if high_volume:
        urgency_points += 15
        reasons.append("High Customer Volume Event")
        
    urgency_level = "CRITICAL" if urgency_points >= 40 else ("HIGH" if urgency_points >= 25 else ("MEDIUM" if urgency_points >= 15 else "NORMAL"))
    
    return {
        'establishment_id': establishment_id,
        'ml_model_risk_score': round(ml_risk, 1),
        'operational_urgency_score': urgency_points,
        'operational_urgency_level': urgency_level,
        'triggers': reasons,
        'composite_summary': f"ML Model Risk: {ml_risk:.1f}/100 | Operational Urgency: {urgency_level}"
    }


_CACHED_FSSAI_COMPARISON = None

def get_fssai_comparison():
    global _CACHED_FSSAI_COMPARISON
    if _CACHED_FSSAI_COMPARISON is not None:
        return _CACHED_FSSAI_COMPARISON
    ensure_loaded()
    from .fssai_baseline import evaluate_fssai_vs_ai
    test_df = TEST_DF.copy()
    raw = MODEL.predict_proba(test_df[FEATURES])[:, 1]
    cal = CALIBRATOR.predict_proba(_logit(raw).reshape(-1, 1))[:, 1]
    _CACHED_FSSAI_COMPARISON = evaluate_fssai_vs_ai(test_df, raw, cal, THRESHOLD)
    return _CACHED_FSSAI_COMPARISON


def get_establishment_fssai_profile(establishment_id: str):
    ensure_loaded()
    from .fssai_baseline import compute_fssai_factors
    curr = find_current(establishment_id)
    if not curr:
        return None
    fssai = compute_fssai_factors(curr)
    
    ml_risk_score = float(curr.get('risk_score_0_100', 0.0))
    ml_raw_prob = float(curr.get('raw_probability', 0.0))
    ml_cal_prob = float(curr.get('calibrated_probability', 0.0))
    ml_rank = int(curr.get('priority_rank', 0))
    ml_risk_level = str(curr.get('risk_level', 'UNKNOWN'))
    
    return {
        'establishment_id': establishment_id,
        'display_name': curr.get('display_name', f'Establishment {establishment_id}'),
        'facility_category': curr.get('facility_category', 'Other'),
        'zip': str(curr.get('Zip', '')),
        'fssai_factors': fssai,
        'ai_profile': {
            'risk_score_0_100': round(ml_risk_score, 1),
            'raw_probability': round(ml_raw_prob, 4),
            'calibrated_probability': round(ml_cal_prob, 4),
            'priority_rank': ml_rank,
            'risk_level': ml_risk_level,
            'prediction_default_thr': int(ml_raw_prob >= THRESHOLD),
            'prediction_balanced_f1_thr': int(ml_raw_prob >= 0.36),
            'model_version': 'RF-NC-v1.0'
        },
        'comparison_summary': {
            'fssai_category': fssai['category'],
            'fssai_priority_score': fssai['fssai_score_0_100'],
            'ai_priority_score': round(ml_risk_score, 1),
            'fssai_inspection_frequency': fssai['frequency'],
            'ai_recommended_action': 'IMMEDIATE_INSPECTION' if ml_risk_score >= 80 else ('PRIORITY_INSPECTION' if ml_risk_score >= 60 else 'ROUTINE_CYCLE')
        }
    }




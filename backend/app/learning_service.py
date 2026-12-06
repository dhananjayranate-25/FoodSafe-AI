import json, threading, uuid, time, os
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
import numpy as np
import joblib
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import precision_score, recall_score, f1_score, average_precision_score, roc_auc_score, brier_score_loss
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, ParameterSampler

from .db import execute
from .config import ROOT, MODEL_DIR, FEATURE_STORE
TARGETS = ROOT / 'backend' / 'data' / 'targets_and_metadata.csv'

jobs={}

LOCKED_RF_PARAMS={'n_estimators':100,'max_depth':12,'min_samples_split':5,'min_samples_leaf':4,'max_features':'sqrt','class_weight':None}
FEATURES=['has_previous_inspection','hist_inspection_count','hist_fail_count','hist_pass_count','hist_condition_count','hist_inspections_with_violations','hist_violation_item_count','hist_critical_item_count','hist_failure_rate','days_since_last_inspection','violations_last_6_months','violations_last_12_months','violations_last_24_months','failures_last_12_months','days_since_last_failure','has_previous_failure','failure_streak','average_inspection_gap','maximum_inspection_gap','inspection_frequency','risk_numeric','risk_missing','facility_category','Zip','geo_imputed']
NUM=[f for f in FEATURES if f not in ['facility_category','Zip']]
CAT=['facility_category','Zip']

def feedback_summary():
    rows=execute('SELECT actual_outcome, COUNT(*) as n FROM inspector_feedback GROUP BY actual_outcome',fetch=True)
    total=sum(r['n'] for r in rows)
    correct=execute('SELECT COUNT(*) as n FROM inspector_feedback WHERE predicted_non_compliant=actual_outcome',fetch=True)[0]['n'] if total else 0
    fp=execute('SELECT COUNT(*) as n FROM inspector_feedback WHERE predicted_non_compliant=1 AND actual_outcome=0',fetch=True)[0]['n'] if total else 0
    fn=execute('SELECT COUNT(*) as n FROM inspector_feedback WHERE predicted_non_compliant=0 AND actual_outcome=1',fetch=True)[0]['n'] if total else 0
    return {'total':int(total),'correct':int(correct),'false_positive':int(fp),'false_negative':int(fn),'retraining_ready':bool(total>=10)}

def _ohe():
    try:return OneHotEncoder(handle_unknown='ignore',sparse_output=True)
    except TypeError:return OneHotEncoder(handle_unknown='ignore',sparse=True)

def _pre():
    return ColumnTransformer([
        ('num',Pipeline([('imp',SimpleImputer(strategy='median',add_indicator=True)),('sc',StandardScaler())]),NUM),
        ('cat',Pipeline([('imp',SimpleImputer(strategy='most_frequent')),('oh',_ohe())]),CAT)
    ],remainder='drop')

def _fit_calibrated(X_train,y_train,rf_params=LOCKED_RF_PARAMS):
    pipe=Pipeline([('preprocessor',_pre()),('model',RandomForestClassifier(**rf_params,random_state=42,n_jobs=-1))])
    pipe.fit(X_train,y_train)
    skf=StratifiedKFold(n_splits=2,shuffle=True,random_state=42)
    oof=np.zeros(len(X_train))
    for tr,ho in skf.split(X_train,y_train):
        fold=Pipeline([('preprocessor',_pre()),('model',RandomForestClassifier(**rf_params,random_state=42,n_jobs=-1))])
        fold.fit(X_train.iloc[tr],y_train.iloc[tr])
        oof[ho]=fold.predict_proba(X_train.iloc[ho])[:,1]
    p=np.clip(oof,1e-6,1-1e-6); z=np.log(p/(1-p))
    cal=LogisticRegression(max_iter=1000,random_state=42).fit(z.reshape(-1,1),y_train)
    return pipe,cal

def _candidate_search(X_train,y_train,X_tune,y_tune):
    space={
      'n_estimators':[60],
      'max_depth':[8,12,16,None],
      'min_samples_split':[2,5,10],
      'min_samples_leaf':[2,4,8],
      'max_features':['sqrt',0.5],
      'class_weight':[None,'balanced']
    }
    candidates=list(ParameterSampler(space,n_iter=3,random_state=42))
    best=None
    for i,params in enumerate(candidates,1):
        pipe=Pipeline([('preprocessor',_pre()),('model',RandomForestClassifier(**params,random_state=42,n_jobs=-1))])
        pipe.fit(X_train,y_train)
        p=pipe.predict_proba(X_tune)[:,1]
        pred=(p>=0.49).astype(int)
        score=f1_score(y_tune,pred,zero_division=0)
        rec=recall_score(y_tune,pred,zero_division=0)
        prec=precision_score(y_tune,pred,zero_division=0)
        if best is None or (min(prec,rec),score)>(best['balance'],best['f1']):
            best={'params':params,'balance':min(prec,rec),'f1':score,'precision':prec,'recall':rec}
    return best

def _worker(job_id):
    try:
        def stage(name,msg):
            jobs[job_id]['status']=name; jobs[job_id]['stages'].append({'stage':name,'status':'completed','message':msg,'timestamp':datetime.now(timezone.utc).isoformat()})
        stage('feedback_dataset_prepared','Preparing historical training data and labelled inspector feedback.')
        df=pd.read_csv(FEATURE_STORE,low_memory=False)
        meta=pd.read_csv(TARGETS,low_memory=False)
        df['Inspection Date']=pd.to_datetime(df['Inspection Date'])
        meta['Inspection Date']=pd.to_datetime(meta['Inspection Date'])
        df=df.merge(meta[['establishment_id','Inspection Date','Inspection ID','target_non_compliant']],on=['establishment_id','Inspection Date','Inspection ID'],how='left')
        supervised=df[df['target_non_compliant'].notna()].copy()
        # Preserve the midsem test benchmark: candidate development stops before the original final test period.
        train=supervised[supervised['Inspection Date'].dt.year<=2025].copy()
        holdout=supervised[supervised['Inspection Date'].dt.year>=2026].copy()
        if len(holdout)<1000:
            split=supervised['Inspection Date'].quantile(.85)
            train=supervised[supervised['Inspection Date']<split].copy(); holdout=supervised[supervised['Inspection Date']>=split].copy()
        Xtr=train[FEATURES].copy(); ytr=train['target_non_compliant'].astype(int)
        Xho=holdout[FEATURES].copy(); yho=holdout['target_non_compliant'].astype(int)
        # Append validated inspector feedback as labelled examples.
        fb=execute('SELECT feature_json,actual_outcome FROM inspector_feedback',fetch=True)
        if fb:
            rows=[]
            for r in fb:
                try:
                    d=json.loads(r['feature_json']); d['target_non_compliant']=int(r['actual_outcome']); rows.append(d)
                except Exception: pass
            if rows:
                fdf=pd.DataFrame(rows)
                for f in FEATURES:
                    if f not in fdf: fdf[f]=np.nan
                Xtr=pd.concat([Xtr,fdf[FEATURES]],ignore_index=True); ytr=pd.concat([ytr,fdf['target_non_compliant'].astype(int)],ignore_index=True)
        # Time-ordered internal tuning split: train through 2024, tune on 2025; 2026 remains a candidate holdout.
        tune_train=train[train['Inspection Date'].dt.year<=2024].copy()
        tune_val=train[train['Inspection Date'].dt.year==2025].copy()
        if tune_val.empty or tune_train.empty:
            q=train['Inspection Date'].quantile(.8)
            tune_train=train[train['Inspection Date']<q].copy(); tune_val=train[train['Inspection Date']>=q].copy()
        stage('hyperparameter_search','Running controlled candidate hyperparameter search on development data.')
        # Bound candidate-search cost for interactive MLOps. The final candidate is still trained on all available development rows.
        if len(tune_train)>20000: tune_train=tune_train.sample(20000,random_state=42)
        if len(tune_val)>10000: tune_val=tune_val.sample(10000,random_state=42)
        best=_candidate_search(tune_train[FEATURES],tune_train['target_non_compliant'].astype(int),tune_val[FEATURES],tune_val['target_non_compliant'].astype(int))
        params=dict(best['params']); params['n_estimators']=200
        stage('candidate_training',f"Training selected candidate with depth={params.get('max_depth')}, leaf={params.get('min_samples_leaf')}, split={params.get('min_samples_split')}.")
        pipe,cal=_fit_calibrated(Xtr,ytr,params)
        stage('cross_validation','Development-only cross-validation and calibration completed.')
        raw=pipe.predict_proba(Xho)[:,1]
        p=np.clip(raw,1e-6,1-1e-6); z=np.log(p/(1-p)); calp=cal.predict_proba(z.reshape(-1,1))[:,1]
        pred=(raw>=0.49).astype(int)
        metrics={'precision':float(precision_score(yho,pred,zero_division=0)),'recall':float(recall_score(yho,pred,zero_division=0)),'f1':float(f1_score(yho,pred,zero_division=0)),'average_precision':float(average_precision_score(yho,raw)),'roc_auc':float(roc_auc_score(yho,raw)),'brier':float(brier_score_loss(yho,calp)),'holdout_rows':int(len(yho)),'selected_parameters':params,'search_validation':{'precision':best['precision'],'recall':best['recall'],'f1':best['f1']}}
        stage('validation_gate',f"Candidate evaluated on future holdout: F1={metrics['f1']:.3f}, recall={metrics['recall']:.3f}.")
        version='RF-NC-CAND-'+datetime.now().strftime('%Y%m%d-%H%M%S')
        artifact=MODEL_DIR/f'candidate_{version}.joblib'
        joblib.dump({'model_type':'RandomForestClassifier','target':'target_non_compliant','target_definition':'Fail OR Pass w/ Conditions','base_pipeline':pipe,'platt_calibrator':cal,'feature_schema':FEATURES,'numeric_features':NUM,'categorical_features':CAT,'operating_threshold':0.49,'locked_rf_parameters':params,'version':version},artifact)
        execute('INSERT OR REPLACE INTO model_versions(version,status,created_at,metrics_json,artifact_path) VALUES(?,?,?,?,?)',(version,'CANDIDATE',datetime.now(timezone.utc).isoformat(),json.dumps(metrics),str(artifact.relative_to(ROOT))))
        jobs[job_id]['status']='candidate_ready'; jobs[job_id]['candidate_version']=version; jobs[job_id]['metrics']=metrics; jobs[job_id]['message']='Candidate model trained. Current active model has not been replaced.'
    except Exception as e:
        jobs[job_id]['status']='failed'; jobs[job_id]['error']=str(e)

def start_retraining():
    s=feedback_summary()
    if s['total']<10:
        return {'status':'blocked','reason':'At least 10 labelled inspector feedback records are required for candidate retraining.','feedback':s}
    job_id='RETRAIN-'+uuid.uuid4().hex[:8].upper(); jobs[job_id]={'status':'queued','stages':[]}
    threading.Thread(target=_worker,args=(job_id,),daemon=True).start()
    return {'status':'started','job_id':job_id}

def job(job_id): return jobs.get(job_id,{'status':'not_found'})

def versions():
    return execute('SELECT version,status,created_at,metrics_json,artifact_path FROM model_versions ORDER BY created_at DESC',fetch=True)

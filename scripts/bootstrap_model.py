import pandas as pd, numpy as np, os, json, time, joblib
from pathlib import Path
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedKFold
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_score, recall_score, f1_score, average_precision_score, roc_auc_score, brier_score_loss, precision_recall_curve, auc, confusion_matrix

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'backend/data/raw_ml_prediction_snapshots.csv'
OUT=ROOT/'backend/data'
MODEL_OUT=ROOT/'backend/model'
OUT.mkdir(parents=True,exist_ok=True); MODEL_OUT.mkdir(parents=True,exist_ok=True)
print('Loading snapshot...')
df=pd.read_csv(RAW, low_memory=False)
df['Inspection Date']=pd.to_datetime(df['Inspection Date'])
df=df.sort_values(['establishment_id','Inspection Date','Inspection ID']).reset_index(drop=True)

# Base 25 features already present or directly mapped
feat_cols=[
'has_previous_inspection','hist_inspection_count','hist_fail_count','hist_pass_count','hist_condition_count',
'hist_inspections_with_violations','hist_violation_item_count','hist_critical_item_count','hist_failure_rate',
'days_since_last_inspection','violations_last_6_months','violations_last_12_months','violations_last_24_months',
'failures_last_12_months','days_since_last_failure','has_previous_failure','failure_streak','average_inspection_gap',
'maximum_inspection_gap','inspection_frequency','risk_numeric','risk_missing','facility_category','Zip','geo_imputed'
]

# Normalize direct mappings
work=df[['establishment_id','Inspection Date','Inspection ID','target_non_compliant','Results','curr_violation_item_count','curr_critical_item_count'] + [c for c in df.columns if c in ['has_previous_inspection','hist_inspection_count','hist_fail_count','hist_pass_count','hist_condition_count','hist_inspections_with_violations','hist_violation_item_count','hist_critical_item_count','hist_failure_rate','days_since_last_inspection','risk_numeric','risk_missing','geo_imputed']]].copy()
work['facility_category']=df['Facility Type'].astype(object)
zip_vals=pd.to_numeric(df['Zip'],errors='coerce')
work['Zip']=zip_vals.apply(lambda z: np.nan if pd.isna(z) else str(int(z)).zfill(5)).astype(object)

# Derived 9 missing features using strict date < target date
# Process per establishment; average group size is small.
arrays={c:np.full(len(work), np.nan, dtype=float) for c in ['violations_last_6_months','violations_last_12_months','violations_last_24_months','failures_last_12_months','days_since_last_failure','has_previous_failure','failure_streak','average_inspection_gap','maximum_inspection_gap','inspection_frequency']}
# We'll compute rowwise indices for each group efficiently.
start=time.time()
for est, g in work.groupby('establishment_id', sort=False):
    idx=g.index.to_numpy()
    dates=g['Inspection Date'].values.astype('datetime64[D]').astype('int64')
    fails=(g['Results'].values=='Fail')
    viol=np.nan_to_num(pd.to_numeric(g['curr_violation_item_count'],errors='coerce').values, nan=0.0)
    n=len(idx)
    for j in range(n):
        t=dates[j]
        if j==0:
            continue
        prior_dates=dates[:j]
        gap=t-prior_dates[-1]
        arrays['average_inspection_gap'][idx[j]]=float(np.mean(np.diff(prior_dates))) if j>=2 else np.nan
        arrays['maximum_inspection_gap'][idx[j]]=float(np.max(np.diff(prior_dates))) if j>=2 else np.nan
        span_days=t-prior_dates[0]
        arrays['inspection_frequency'][idx[j]]=float(j/(span_days/365.25)) if span_days>0 else float(j)
        prior_fail=fails[:j]
        arrays['has_previous_failure'][idx[j]]=1.0 if prior_fail.any() else 0.0
        if prior_fail.any():
            last_fail_pos=np.where(prior_fail)[0][-1]
            arrays['days_since_last_failure'][idx[j]]=float(t-dates[last_fail_pos])
            streak=0
            k=j-1
            while k>=0 and fails[k]:
                streak+=1; k-=1
            arrays['failure_streak'][idx[j]]=float(streak)
        else:
            arrays['days_since_last_failure'][idx[j]]=np.nan
            arrays['failure_streak'][idx[j]]=0.0
        for col,window in [('violations_last_6_months',182),('violations_last_12_months',365),('violations_last_24_months',730)]:
            mask=prior_dates >= (t-window)
            arrays[col][idx[j]]=float(viol[:j][mask].sum())
        arrays['failures_last_12_months'][idx[j]]=float((fails[:j] & (prior_dates >= (t-365))).sum())

for c,a in arrays.items(): work[c]=a

# For first inspection, defaults aligned to documented semantics
work['has_previous_failure']=work['has_previous_failure'].fillna(0).astype(int)
work['failure_streak']=work['failure_streak'].fillna(0.0)
# leave recency/gaps NaN when no prior history

# Preserve 25 features + metadata
meta_cols=['establishment_id','Inspection Date','Inspection ID','Results','target_non_compliant','Facility Type','Zip']
# Derive historical pass count from total prior inspections minus prior fails/conditions.
work['hist_pass_count'] = (
    pd.to_numeric(work['hist_inspection_count'], errors='coerce').fillna(0)
    - pd.to_numeric(work['hist_fail_count'], errors='coerce').fillna(0)
    - pd.to_numeric(work['hist_condition_count'], errors='coerce').fillna(0)
).clip(lower=0)
full=work[['establishment_id','Inspection Date','Inspection ID']+feat_cols+['Results','target_non_compliant']].copy()

# Drop operational target rows for supervised model, but keep them in feature store with target NA
# Train/val/test temporal masks
full['year']=full['Inspection Date'].dt.year
supervised=full[full['target_non_compliant'].notna()].copy()
train=supervised[supervised.year<=2023].copy()
val=supervised[supervised.year==2024].copy()
test=supervised[supervised.year>=2025].copy()
print('splits',len(train),len(val),len(test))

# Save feature store as parquet if possible, CSV compressed otherwise
feature_store=full.drop(columns=['Results','target_non_compliant','year'])
feature_store.to_csv(OUT/'prediction_features.csv', index=False)
full[['establishment_id','Inspection Date','Inspection ID','target_non_compliant','Results']].to_csv(OUT/'targets_and_metadata.csv', index=False)

# Save sample for UI
sample=test.sample(min(1500,len(test)), random_state=42)
sample.to_csv(OUT/'test_feature_sample.csv', index=False)

X_train=train[feat_cols].copy(); y_train=train['target_non_compliant'].astype(int)
X_val=val[feat_cols].copy(); y_val=val['target_non_compliant'].astype(int)
X_test=test[feat_cols].copy(); y_test=test['target_non_compliant'].astype(int)

num=[c for c in feat_cols if c not in ['facility_category','Zip']]
cat=['facility_category','Zip']

def ohe():
    try: return OneHotEncoder(handle_unknown='ignore',sparse_output=True)
    except TypeError: return OneHotEncoder(handle_unknown='ignore',sparse=True)
pre=ColumnTransformer([
 ('num',Pipeline([('imp',SimpleImputer(strategy='median',add_indicator=True)),('sc',StandardScaler())]),num),
 ('cat',Pipeline([('imp',SimpleImputer(strategy='most_frequent')),('oh',ohe())]),cat)
],remainder='drop')
rf=RandomForestClassifier(n_estimators=200,max_depth=12,min_samples_split=5,min_samples_leaf=4,max_features='sqrt',class_weight=None,random_state=42,n_jobs=-1)
pipe=Pipeline([('preprocessor',pre),('model',rf)])
print('Fit validation-stage model...')
pipe.fit(X_train,y_train)
val_raw=pipe.predict_proba(X_val)[:,1]
# fixed documented threshold 0.49
thr=0.49
pred=(val_raw>=thr).astype(int)
print('val',precision_score(y_val,pred),recall_score(y_val,pred),f1_score(y_val,pred))
# final dev model
X_dev=pd.concat([X_train,X_val],ignore_index=True); y_dev=pd.concat([y_train,y_val],ignore_index=True)
final_pre=ColumnTransformer([
 ('num',Pipeline([('imp',SimpleImputer(strategy='median',add_indicator=True)),('sc',StandardScaler())]),num),
 ('cat',Pipeline([('imp',SimpleImputer(strategy='most_frequent')),('oh',ohe())]),cat)
],remainder='drop')
final_pipe=Pipeline([('preprocessor',final_pre),('model',RandomForestClassifier(n_estimators=200,max_depth=12,min_samples_split=5,min_samples_leaf=4,max_features='sqrt',class_weight=None,random_state=42,n_jobs=-1))])
print('Fit final model...')
final_pipe.fit(X_dev,y_dev)
# development OOF calibration
skf=StratifiedKFold(n_splits=3,shuffle=True,random_state=42)
oof=np.zeros(len(X_dev))
for fold,(tr,ho) in enumerate(skf.split(X_dev,y_dev),1):
    fp=Pipeline([('preprocessor',ColumnTransformer([
        ('num',Pipeline([('imp',SimpleImputer(strategy='median',add_indicator=True)),('sc',StandardScaler())]),num),
        ('cat',Pipeline([('imp',SimpleImputer(strategy='most_frequent')),('oh',ohe())]),cat)
    ],remainder='drop')),('model',RandomForestClassifier(n_estimators=200,max_depth=12,min_samples_split=5,min_samples_leaf=4,max_features='sqrt',class_weight=None,random_state=42,n_jobs=-1))])
    fp.fit(X_dev.iloc[tr], y_dev.iloc[tr]); oof[ho]=fp.predict_proba(X_dev.iloc[ho])[:,1]
logit=lambda p: np.log(np.clip(p,1e-6,1-1e-6)/(1-np.clip(p,1e-6,1-1e-6)))
cal=LogisticRegression(max_iter=1000,random_state=42)
cal.fit(logit(oof).reshape(-1,1),y_dev)
test_raw=final_pipe.predict_proba(X_test)[:,1]
test_cal=cal.predict_proba(logit(test_raw).reshape(-1,1))[:,1]
pt=(test_raw>=thr).astype(int)
metrics={
 'target':'target_non_compliant','operating_threshold':thr,'precision':float(precision_score(y_test,pt)),'recall':float(recall_score(y_test,pt)),'f1':float(f1_score(y_test,pt)),
 'average_precision':float(average_precision_score(y_test,test_raw)),'roc_auc':float(roc_auc_score(y_test,test_raw)),'brier':float(brier_score_loss(y_test,test_cal)),
 'test_rows':int(len(y_test)),'positive_rate':float(y_test.mean()),'confusion_matrix':confusion_matrix(y_test,pt).tolist()
}
print('TEST METRICS',metrics)
# top-k
order=np.argsort(test_cal)[::-1]; rows=[]; prev=float(y_test.mean())
for frac in [0.01,0.05,0.10,0.20]:
 k=max(1,int(np.ceil(len(test)*frac))); tp=int(y_test.to_numpy()[order[:k]].sum()); pk=tp/k; rk=tp/int(y_test.sum()); rows.append({'fraction':frac,'k':k,'precision_at_k':pk,'recall_at_k':rk,'lift_at_k':pk/prev})
print('TOPK',rows)
# ranking output
ranking=test[['establishment_id','Inspection Date','Inspection ID']].reset_index(drop=True).copy(); ranking['target_non_compliant']=y_test.to_numpy(); ranking['raw_rf_probability']=test_raw; ranking['calibrated_probability']=test_cal; ranking['risk_score_0_100']=test_cal*100; ranking['operating_threshold']=thr; ranking['predicted_non_compliant']=pt; ranking['priority_rank']=pd.Series(test_cal).rank(method='first',ascending=False).astype(int).to_numpy(); ranking.to_csv(OUT/'risk_ranking.csv',index=False)
# bundle
bundle={'model_type':'RandomForestClassifier','target':'target_non_compliant','target_definition':'Fail OR Pass w/ Conditions','base_pipeline':final_pipe,'platt_calibrator':cal,'feature_schema':feat_cols,'numeric_features':num,'categorical_features':cat,'random_state':42,'operating_threshold':thr,'operating_probability':'raw RF probability','risk_score_probability':'calibrated probability','calibration_method':'Platt sigmoid calibration','calibration_cv_splits':3,'locked_rf_parameters':{'n_estimators':200,'max_depth':12,'min_samples_split':5,'min_samples_leaf':4,'max_features':'sqrt','class_weight':None}}
joblib.dump(bundle,MODEL_OUT/'final_noncompliance_model_bundle.joblib')
(MODEL_OUT/'metrics.json').write_text(json.dumps(metrics,indent=2))
(MODEL_OUT/'topk.json').write_text(json.dumps(rows,indent=2))
(MODEL_OUT/'model_manifest.json').write_text(json.dumps({'version':'RF-NC-v1.0','target':'target_non_compliant','threshold':thr,'feature_count':25,'train_period':'2019-2023','validation_period':'2024','test_period':'2025-2026','metrics':metrics},indent=2))
print('DONE',time.time()-start)

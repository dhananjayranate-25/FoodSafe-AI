import numpy as np
import pandas as pd
import shap
from . import model_service

_CACHE={}

def _mapping(pre):
    names=pre.get_feature_names_out(); out=[]
    for n in names:
        base=n.split('__',1)[1] if '__' in n else n
        if base.startswith('missingindicator_'): base=base[len('missingindicator_'):]
        if base.startswith('facility_category_'): base='facility_category'
        elif base.startswith('Zip_'): base='Zip'
        out.append(base)
    return np.array(out)

def explain(establishment_id, top_n=8):
    if establishment_id in _CACHE:
        return _CACHE[establishment_id]
    row=model_service.find_current(establishment_id)
    if row is None: raise ValueError('Establishment not found')
    x=pd.DataFrame([{f:row.get(f) for f in model_service.FEATURES}])
    pre=model_service.MODEL.named_steps['preprocessor']; tree=model_service.MODEL.named_steps['model']
    xt=pre.transform(x); xt=xt.toarray() if hasattr(xt,'toarray') else xt
    explainer=shap.TreeExplainer(tree)
    vals=explainer.shap_values(xt)
    arr=np.asarray(vals)
    sv=arr[:,:,1][0] if arr.ndim==3 else (arr[1][0] if isinstance(vals,list) else arr[0])
    mp=_mapping(pre)
    rows=[]
    for feature in model_service.FEATURES:
        idx=np.where(mp==feature)[0]
        if len(idx):
            contribution=float(sv[idx].sum())
            rows.append({'feature':feature,'contribution':contribution,'abs_contribution':abs(contribution)})
    rows=sorted(rows,key=lambda r:r['abs_contribution'],reverse=True)
    positive=sorted([r for r in rows if r['contribution']>0],key=lambda r:r['contribution'],reverse=True)[:top_n]
    negative=sorted([r for r in rows if r['contribution']<0],key=lambda r:abs(r['contribution']),reverse=True)[:top_n]
    out={'establishment_id':establishment_id,'top_positive':positive,'top_negative':negative,'base_value':float(np.asarray(explainer.expected_value)[1] if np.asarray(explainer.expected_value).ndim else explainer.expected_value),'method':'SHAP TreeExplainer'}
    _CACHE[establishment_id]=out
    return out

def global_importance():
    path='backend/model/shap_global_feature_importance.csv'
    try: return pd.read_csv(path).to_dict(orient='records')
    except Exception:
        tree=model_service.MODEL.named_steps['model']; imp=tree.feature_importances_
        pre=model_service.MODEL.named_steps['preprocessor']; mp=_mapping(pre); out=[]
        for f in model_service.FEATURES:
            idx=np.where(mp==f)[0]; out.append({'feature':f,'mean_abs_shap':float(imp[idx].sum()) if len(idx) else 0.0,'mean_signed_shap':0.0})
        return sorted(out,key=lambda r:r['mean_abs_shap'],reverse=True)

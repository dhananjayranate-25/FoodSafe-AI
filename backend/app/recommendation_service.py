def recommendations(row, risk_score, shap):
    rec=[]
    def n(k):
        try: return float(row.get(k) or 0)
        except Exception: return 0.0
    if n('hist_critical_item_count')>0:
        rec.append({'priority':'HIGH','title':'Review critical compliance areas','reason':f"{int(n('hist_critical_item_count'))} critical historical violation item(s) are recorded."})
    if n('failure_streak')>=2:
        rec.append({'priority':'HIGH','title':'Verify repeated corrective actions','reason':f"Historical failure streak is {int(n('failure_streak'))}."})
    if n('violations_last_6_months')>0:
        rec.append({'priority':'MEDIUM','title':'Review recent violation recurrence','reason':f"{int(n('violations_last_6_months'))} historical violation item(s) fall in the recent 6-month window."})
    if n('days_since_last_failure') and n('days_since_last_failure')<180:
        rec.append({'priority':'HIGH','title':'Check previous corrective actions','reason':f"Last recorded failure was {int(n('days_since_last_failure'))} days before the prediction snapshot."})
    if n('hist_failure_rate')>=0.4:
        rec.append({'priority':'MEDIUM','title':'Review recurring compliance pattern','reason':f"Historical failure rate is {n('hist_failure_rate'):.0%}."})
    if risk_score>=85:
        rec.append({'priority':'HIGH','title':'Place in priority-inspection review','reason':f"Risk score is {risk_score:.1f}/100."})
    elif risk_score>=70:
        rec.append({'priority':'MEDIUM','title':'Review for priority scheduling','reason':f"Risk score is {risk_score:.1f}/100."})
    if not rec:
        rec.append({'priority':'INFO','title':'Routine inspection review','reason':'No strong historical trigger was identified by the rule layer.'})
    return rec

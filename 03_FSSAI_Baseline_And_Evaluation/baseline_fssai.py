import numpy as np
import pandas as pd

def compute_fssai_baseline_score(df):
    """
    Simulates the traditional FSSAI / Rule-Based Risk Inspection System (RBIS).
    Uses predefined static weights based on:
    - Facility Risk Level (Risk 1 High = 50 pts, Risk 2 Med = 30 pts, Risk 3 Low = 10 pts)
    - Facility Type (Restaurant = 30 pts, Grocery/Bakery = 20 pts, Others = 10 pts)
    - License Status (Valid = 10 pts, Missing = 0 pts)
    
    Returns static FSSAI risk score (0-100) and risk category.
    """
    scores = []
    categories = []

    for _, row in df.iterrows():
        score = 0
        risk_num = row.get('risk_numeric', 2)
        if risk_num == 3:
            score += 50
        elif risk_num == 2:
            score += 30
        else:
            score += 15

        fac = str(row.get('facility_category', 'Other'))
        if fac == 'Restaurant':
            score += 30
        elif fac in ['Grocery Store', 'Bakery']:
            score += 20
        else:
            score += 10

        lic = str(row.get('License #', ''))
        if lic and lic != 'nan' and lic != '0':
            score += 10

        score = min(100, score)
        scores.append(score)

        if score >= 80:
            categories.append('Very High')
        elif score >= 60:
            categories.append('High')
        elif score >= 35:
            categories.append('Medium')
        else:
            categories.append('Low')

    df_copy = df.copy()
    df_copy['fssai_baseline_score'] = scores
    df_copy['fssai_risk_category'] = categories
    return df_copy

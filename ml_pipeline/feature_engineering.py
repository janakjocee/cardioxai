"""
Feature Engineering and Modality Separation Module.

Directly addresses the supervisory architectural design constraints:
1. Pure Clinical Modality (Group C + Demographics D): strictly excludes all
   lifestyle variables and cross-modal interaction terms so that f_C remains
   genuinely clinical and degrades cleanly when lifestyle data are sparse/unreliable.
2. Lifestyle Modality (Group L + Demographics D + Lifestyle Missingness Indicators):
   self-reported behavioural variables and retained missingness flags.
3. Declared Cross-Modal Interactions (Group I): mean-centred on training-fold
   means prior to multiplication to control collinearity (VIF) and fed only to a
   reliability-gated interaction module (B4) or concatenated comparator.
4. Per-record Lifestyle Reliability Score r in [0, 1]: driven by behavioural item
   completeness, logical consistency, and plausibility.
"""

import numpy as np
import pandas as pd
from typing import Tuple, List, Dict, Optional

# Pure Clinical + Demographics (Kaggle primary schema)
CLINICAL_COLS = [
    'age_years', 'gender', 'height', 'weight', 'bmi',
    'ap_hi', 'ap_lo', 'pulse_pressure', 'map', 'cholesterol', 'gluc'
]

# Lifestyle + Demographics (Kaggle schema)
LIFESTYLE_COLS = ['age_years', 'gender', 'smoke', 'alco', 'active', 'diet_quality']
KAGGLE_MISSING_IND_COLS = [
    'is_missing_ap_hi', 'is_missing_ap_lo', 'is_missing_height',
    'is_missing_weight', 'is_missing_smoke', 'is_missing_alco', 'is_missing_active'
]

# Declared Interaction Names (mean-centred)
INTERACTION_COLS = ['bmi_x_active', 'ap_hi_x_smoke', 'alco_x_gluc', 'age_x_ap_hi']

ALL_FEATURE_COLS = CLINICAL_COLS + ['smoke', 'alco', 'active', 'diet_quality'] + INTERACTION_COLS

# NHANES full schema columns
NHANES_CLINICAL_COLS = [
    'age_years', 'gender_binary', 'height', 'weight', 'bmi',
    'ap_hi', 'ap_lo', 'pulse_pressure', 'map', 'resting_hr',
    'total_chol', 'hdl_chol', 'hba1c', 'bp_meds'
]
NHANES_LIFESTYLE_COLS = [
    'age_years', 'gender_binary', 'smoke', 'alco_heavy', 'active',
    'sedentary_min', 'sleep_hours', 'gen_health', 'sodium_mg'
]
NHANES_MISSING_IND_COLS = [
    'is_missing_ap_hi', 'is_missing_bmi', 'is_missing_total_chol',
    'is_missing_hba1c', 'is_missing_smoke', 'is_missing_alco_drinks',
    'is_missing_active', 'is_missing_sleep_hours', 'is_missing_gen_health',
    'is_missing_sodium_mg'
]
NHANES_INTERACTION_COLS = [
    'ap_hi_x_smoke', 'bmi_x_inactivity', 'sodium_x_sbp',
    'alco_x_hba1c', 'gen_health_x_age'
]


def add_missingness_indicators(df: pd.DataFrame, cols: List[str]) -> pd.DataFrame:
    out = df.copy()
    for c in cols:
        flag_col = f'is_missing_{c}'
        if c in out.columns:
            if flag_col not in out.columns:
                out[flag_col] = out[c].isna().astype(int)
            else:
                out[flag_col] = np.maximum(out[flag_col].to_numpy(), out[c].isna().astype(int))
        elif flag_col not in out.columns:
            out[flag_col] = 0
    return out


def derive_clinical_ratios(df: pd.DataFrame) -> pd.DataFrame:
    """Computes BMI, pulse pressure, MAP, diet_quality proxy where missing."""
    out = df.copy()
    if 'height' in out.columns and 'weight' in out.columns:
        h_m = np.clip(out['height'].astype(float) / 100.0, 1.0, 2.5)
        out['bmi'] = np.round(out['weight'].astype(float) / (h_m ** 2), 2)
    if 'ap_hi' in out.columns and 'ap_lo' in out.columns:
        out['pulse_pressure'] = out['ap_hi'] - out['ap_lo']
        out['map'] = np.round(out['ap_lo'] + (out['pulse_pressure'] / 3.0), 2)
    if 'diet_quality' not in out.columns and {'active', 'smoke', 'alco', 'bmi'}.issubset(out.columns):
        normal_bmi = ((out['bmi'] >= 18.5) & (out['bmi'] <= 25.0)).astype(float)
        diet_score = 2.0 + out['active'] - out['smoke'] - 0.5 * out['alco'] + normal_bmi
        out['diet_quality'] = np.clip(np.round(diet_score), 1, 5).astype(float)
    return out


def compute_reliability_score(df: pd.DataFrame, lifestyle_vars: Optional[List[str]] = None) -> np.ndarray:
    """
    Computes per-record behavioural reliability score r in [0.10, 1.0] from:
      1. Completeness: fraction of Group L fields genuinely observed (using is_missing_*).
      2. Logical consistency: cross-field contradictions.
      3. Physiological plausibility flags.
    On Kaggle primary CVD (almost no missingness), r stays near 1.0 for valid rows
    and drops when plausibility rules triggered; on NHANES, r reflects natural item non-response.
    """
    n = len(df)
    vars_check = lifestyle_vars or ['smoke', 'alco', 'active']
    obs_frac = np.ones(n, dtype=float)
    ind_cols = [f'is_missing_{c}' for c in vars_check if f'is_missing_{c}' in df.columns]
    if ind_cols:
        miss_mat = df[ind_cols].to_numpy(dtype=float)
        obs_frac = 1.0 - np.mean(miss_mat, axis=1)
    else:
        avail = [c for c in vars_check if c in df.columns]
        if avail:
            obs_frac = 1.0 - np.mean(df[avail].isna().to_numpy(dtype=float), axis=1)

    r = obs_frac.copy()

    # Consistency penalties
    if {'smoke', 'alco', 'diet_quality'}.issubset(df.columns):
        contradict = ((df['smoke'] == 1) & (df['alco'] == 1) & (df['diet_quality'] == 5)).astype(float) * 0.10
        r -= contradict
    if {'bmi', 'ap_hi', 'active'}.issubset(df.columns):
        implaus = ((df['bmi'] > 42.0) & (df['ap_hi'] > 180.0) & (df['active'] == 1)).astype(float) * 0.08
        r -= implaus

    return np.clip(np.round(r, 4), 0.10, 1.0)


def fit_transform_interactions_kaggle(
    df_train: pd.DataFrame,
    df_other: Optional[pd.DataFrame] = None,
) -> Tuple[pd.DataFrame, Optional[pd.DataFrame], Dict[str, float]]:
    """
    Computes mean-centred clinical x lifestyle interactions for Kaggle CVD using
    training-fold means ONLY (no test leakage, controls VIF).
    """
    tr = df_train.copy()
    means = {
        'age': float(tr['age_years'].mean()),
        'ap_hi': float(tr['ap_hi'].mean()),
        'bmi': float(tr['bmi'].mean()),
        'gluc': float(tr['gluc'].mean()),
        'smoke': float(tr['smoke'].mean()),
        'alco': float(tr['alco'].mean()),
        'inact': float((1.0 - tr['active']).mean()),
    }

    def _apply(d: pd.DataFrame) -> pd.DataFrame:
        out = d.copy()
        out['ap_hi_x_smoke'] = np.round((out['ap_hi'] - means['ap_hi']) * (out['smoke'] - means['smoke']), 4)
        out['bmi_x_active'] = np.round((out['bmi'] - means['bmi']) * ((1.0 - out['active']) - means['inact']), 4)
        out['alco_x_gluc'] = np.round((out['alco'] - means['alco']) * (out['gluc'] - means['gluc']), 4)
        out['age_x_ap_hi'] = np.round(((out['age_years'] - means['age']) / 10.0) * ((out['ap_hi'] - means['ap_hi']) / 20.0), 4)
        return out

    tr_out = _apply(tr)
    oth_out = _apply(df_other) if df_other is not None else None
    return tr_out, oth_out, means


def fit_transform_interactions_nhanes(
    df_train: pd.DataFrame,
    df_other: Optional[pd.DataFrame] = None,
) -> Tuple[pd.DataFrame, Optional[pd.DataFrame], Dict[str, float]]:
    """
    Computes all five declared Table 3.2 interactions on NHANES using training-fold means.
    """
    tr = df_train.copy()
    means = {
        'ap_hi': float(tr['ap_hi'].mean()),
        'smoke': float(tr['smoke'].mean()),
        'bmi': float(tr['bmi'].mean()),
        'inact': float((1.0 - tr['active']).mean()),
        'sodium': float(tr['sodium_mg'].mean()),
        'alco': float(tr['alco_heavy'].mean()),
        'hba1c': float(tr['hba1c'].mean()),
        'gen_health': float(tr['gen_health'].mean()),
        'age': float(tr['age_years'].mean()),
    }

    def _apply(d: pd.DataFrame) -> pd.DataFrame:
        out = d.copy()
        out['ap_hi_x_smoke'] = (out['ap_hi'] - means['ap_hi']) / 20.0 * (out['smoke'] - means['smoke'])
        out['bmi_x_inactivity'] = (out['bmi'] - means['bmi']) / 5.0 * ((1.0 - out['active']) - means['inact'])
        out['sodium_x_sbp'] = ((out['sodium_mg'] - means['sodium']) / 1000.0) * ((out['ap_hi'] - means['ap_hi']) / 20.0)
        out['alco_x_hba1c'] = (out['alco_heavy'] - means['alco']) * (out['hba1c'] - means['hba1c'])
        out['gen_health_x_age'] = (out['gen_health'] - means['gen_health']) * ((out['age_years'] - means['age']) / 15.0)
        return out

    tr_out = _apply(tr)
    oth_out = _apply(df_other) if df_other is not None else None
    return tr_out, oth_out, means


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Backward-compatible wrapper for dataset feature derivation & raw interactions."""
    out = derive_clinical_ratios(df)
    if 'lifestyle_reliability' not in out.columns:
        out['lifestyle_reliability'] = compute_reliability_score(out)
    if {'age_years', 'ap_hi', 'bmi', 'gluc', 'smoke', 'alco', 'active'}.issubset(out.columns):
        out, _, _ = fit_transform_interactions_kaggle(out)
    return out


def split_modalities(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, np.ndarray, np.ndarray]:
    """
    Cleanly separates modalities WITHOUT cross-modal interaction leakage into X_clinical:
      - X_clinical: Pure Group C + Group D ONLY
      - X_lifestyle: Group L + Group D + missingness flags (if any non-zero variance)
      - X_early_fusion: Concatenation of C + D + L (without duplicating D)
      - r: Reliability scores
      - y: Target 'cardio'
    """
    y = df['cardio'].to_numpy()
    r = df['lifestyle_reliability'].to_numpy()

    c_cols = [c for c in CLINICAL_COLS if c in df.columns]
    l_cols = [c for c in LIFESTYLE_COLS if c in df.columns]
    early_cols = c_cols + [c for c in ['smoke', 'alco', 'active', 'diet_quality'] if c in df.columns]

    return df[c_cols].copy(), df[l_cols].copy(), df[early_cols].copy(), r, y

"""
Data Loader and Real-World Cohort Preprocessing Module.

Loads and preprocesses all five authentic secondary datasets specified in
Chapter 3 (Table 3.1):
1. Primary CVD Cohort: Kaggle Cardiovascular Disease Dataset (70,000 records,
   Ulianova, 2019 — uploader provenance undocumented; interpreted cautiously).
2. Real-World Missingness & Exact Framingham Cohort: CDC NHANES 2015–2016 (_I)
   and 2017–2018 (_J) continuous cycles (adults aged >=20 years).
3. Secondary T2D Transferability Cohort: CDC BRFSS 2015 Diabetes Health
   Indicators (70,692 records, 50/50 balanced subsample).
4. Clinical Reference Cross-Check: UCI Heart Disease Cleveland Subset
   (303 records; Detrano et al., 1989).
5. Symptomatic Case-Identification Contrast: UCI Early Stage Diabetes Risk
   Prediction Dataset (520 records; Islam et al., 2020) — explicitly symptom-based.
"""

import os
import numpy as np
import pandas as pd
from typing import Tuple, Dict, Any, Optional

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
PRIMARY_CVD_PATH = os.path.join(DATA_DIR, 'cardio_train.csv')
BRFSS_DIABETES_PATH = os.path.join(DATA_DIR, 'diabetes_brfss.csv')
UCI_HEART_PATH = os.path.join(DATA_DIR, 'heart_uci.csv')
UCI_EARLY_DIABETES_PATH = os.path.join(DATA_DIR, 'diabetes_data_upload.csv')
NHANES_DIR = os.path.join(DATA_DIR, 'nhanes')


def clean_cardiovascular_data(df: pd.DataFrame) -> pd.DataFrame:
    """Filters physiologically implausible rows and logs cleaning audit metadata."""
    cleaned = df.copy()
    valid_mask = (
        (cleaned['ap_hi'] >= 60) & (cleaned['ap_hi'] <= 250) &
        (cleaned['ap_lo'] >= 30) & (cleaned['ap_lo'] <= 160) &
        (cleaned['ap_hi'] > cleaned['ap_lo']) &
        (cleaned['height'] >= 120) & (cleaned['height'] <= 220) &
        (cleaned['weight'] >= 30) & (cleaned['weight'] <= 200)
    )
    n_before = len(cleaned)
    cleaned = cleaned[valid_mask].reset_index(drop=True)
    n_after = len(cleaned)
    cleaned.attrs['cleaning_audit'] = {
        'total_raw_records': n_before,
        'valid_records_retained': n_after,
        'outliers_filtered': n_before - n_after,
        'retention_percentage': round(n_after / max(1, n_before) * 100.0, 2),
    }
    return cleaned


def load_cardiovascular_dataset(
    filepath: Optional[str] = None,
    max_records: Optional[int] = None,
    clean: bool = True,
    recode_implausible_as_nan: bool = True,
) -> pd.DataFrame:
    """
    Loads the Kaggle Cardiovascular Disease dataset (70,000 raw records).
    Applies duplicate removal and Section 3.4.1 physiological plausibility rules.

    When recode_implausible_as_nan=True (matching Section 3.4.1), implausible
    values are recoded to NaN with binary missingness indicators created rather
    than dropping entire rows silently. Exact counts per rule are recorded in
    df.attrs['cleaning_audit'].
    """
    path = filepath or PRIMARY_CVD_PATH
    if not os.path.exists(path):
        raise FileNotFoundError(f"Primary CVD dataset not found at {path}.")

    df = pd.read_csv(path, sep=';' if ';' in open(path).readline() else ',')
    n_raw = len(df)

    # Deduplicate ignoring 'id' column
    feature_cols_dup = [c for c in df.columns if c != 'id']
    n_dups = int(df.duplicated(subset=feature_cols_dup).sum())
    df = df.drop_duplicates(subset=feature_cols_dup).reset_index(drop=True)

    # Convert age from days to years
    df['age_days'] = df['age']
    df['age_years'] = np.round(df['age'] / 365.25, 2)

    # Gender: raw 1=Female, 2=Male -> sex_male 0=Female, 1=Male
    df['gender_binary'] = (df['gender'] == 2).astype(int)

    # Track plausibility recoding rules (Section 3.4.1)
    h_m = df['height'] / 100.0
    raw_bmi = df['weight'] / (h_m ** 2)

    rule_counts = {
        'raw_records': n_raw,
        'exact_duplicates_removed': n_dups,
        'after_dedup': len(df),
    }

    if clean:
        bad_sbp = (df['ap_hi'] < 60) | (df['ap_hi'] > 250)
        bad_dbp = (df['ap_lo'] < 30) | (df['ap_lo'] > 160)
        bad_inv = df['ap_lo'] >= df['ap_hi']
        bad_ht = (df['height'] < 120) | (df['height'] > 220)
        bad_wt = (df['weight'] < 30) | (df['weight'] > 200)
        bad_bmi = (raw_bmi < 12.0) | (raw_bmi > 70.0)

        any_bad = bad_sbp | bad_dbp | bad_inv | bad_ht | bad_wt | bad_bmi
        rule_counts.update({
            'ap_hi_out_of_range': int(bad_sbp.sum()),
            'ap_lo_out_of_range': int(bad_dbp.sum()),
            'diastolic_ge_systolic': int(bad_inv.sum()),
            'height_out_of_range': int(bad_ht.sum()),
            'weight_out_of_range': int(bad_wt.sum()),
            'bmi_out_of_range': int(bad_bmi.sum()),
            'records_with_any_implausible_value': int(any_bad.sum()),
            'implausible_rate_pct': round(float(any_bad.mean() * 100.0), 2),
        })

        # Create explicit missingness indicators (Group C anthropometrics / BP plausibility)
        df['is_missing_ap_hi'] = (bad_sbp | bad_inv).astype(int)
        df['is_missing_ap_lo'] = (bad_dbp | bad_inv).astype(int)
        df['is_missing_height'] = bad_ht.astype(int)
        df['is_missing_weight'] = bad_wt.astype(int)
        df['is_missing_smoke'] = 0
        df['is_missing_alco'] = 0
        df['is_missing_active'] = 0

        if recode_implausible_as_nan:
            df.loc[bad_sbp | bad_inv, 'ap_hi'] = np.nan
            df.loc[bad_dbp | bad_inv, 'ap_lo'] = np.nan
            df.loc[bad_ht, 'height'] = np.nan
            df.loc[bad_wt, 'weight'] = np.nan
            rule_counts['valid_records_retained'] = len(df)
            rule_counts['retention_percentage'] = round(len(df) / n_raw * 100.0, 2)
        else:
            df = df[~any_bad].reset_index(drop=True)
            rule_counts['valid_records_retained'] = len(df)
            rule_counts['outliers_filtered'] = int(any_bad.sum())
            rule_counts['retention_percentage'] = round(len(df) / n_raw * 100.0, 2)

    df.attrs['cleaning_audit'] = rule_counts

    if max_records and len(df) > max_records:
        df = df.sample(n=max_records, random_state=42).reset_index(drop=True)
        df.attrs['cleaning_audit'] = rule_counts

    return df


def _clean_nhanes_refused_dk(series: pd.Series, codes=(7, 9, 77, 99, 777, 999, 7777, 9999)) -> pd.Series:
    return series.where(~series.isin(codes), np.nan)


def load_nhanes_dataset(nhanes_dir: Optional[str] = None) -> pd.DataFrame:
    """
    Loads and merges CDC NHANES 2015–2016 (_I) and 2017–2018 (_J) continuous cycles.

    Outcome definition (CVD):
      Adult respondents (RIDAGEYR >= 20) with valid answers on the Medical
      Conditions Questionnaire items:
        MCQ160B — congestive heart failure
        MCQ160C — coronary heart disease
        MCQ160D — angina / angina pectoris
        MCQ160E — heart attack (myocardial infarction)
        MCQ160F — stroke
      cvd = 1 if any of MCQ160B–F equals 1 ("Yes"); 0 if respondents answered
      validly without any "Yes". Naturally occurring non-response across clinical,
      laboratory, dietary, sleep, activity, smoking and alcohol fields is
      preserved explicitly so S0–S3 and B5 test genuine real-world missingness.

    Survey weight:
      Combining two 2-year MEC examination cycles assigns WTMEC4YR = WTMEC2YR / 2
      per CDC analytic guidelines.
    """
    ndir = nhanes_dir or NHANES_DIR
    cycles = []
    for suf, cycle_name in [('_I', '2015-2016'), ('_J', '2017-2018')]:
        demo = pd.read_sas(os.path.join(ndir, f'DEMO{suf}.XPT'), encoding='infer')
        bpx = pd.read_sas(os.path.join(ndir, f'BPX{suf}.XPT'), encoding='infer')
        bpq = pd.read_sas(os.path.join(ndir, f'BPQ{suf}.XPT'), encoding='infer')
        bmx = pd.read_sas(os.path.join(ndir, f'BMX{suf}.XPT'), encoding='infer')
        tchol = pd.read_sas(os.path.join(ndir, f'TCHOL{suf}.XPT'), encoding='infer')
        hdl = pd.read_sas(os.path.join(ndir, f'HDL{suf}.XPT'), encoding='infer')
        ghb = pd.read_sas(os.path.join(ndir, f'GHB{suf}.XPT'), encoding='infer')
        diq = pd.read_sas(os.path.join(ndir, f'DIQ{suf}.XPT'), encoding='infer')
        mcq = pd.read_sas(os.path.join(ndir, f'MCQ{suf}.XPT'), encoding='infer')
        smq = pd.read_sas(os.path.join(ndir, f'SMQ{suf}.XPT'), encoding='infer')
        alq = pd.read_sas(os.path.join(ndir, f'ALQ{suf}.XPT'), encoding='infer')
        paq = pd.read_sas(os.path.join(ndir, f'PAQ{suf}.XPT'), encoding='infer')
        slq = pd.read_sas(os.path.join(ndir, f'SLQ{suf}.XPT'), encoding='infer')
        huq = pd.read_sas(os.path.join(ndir, f'HUQ{suf}.XPT'), encoding='infer')
        dr = pd.read_sas(os.path.join(ndir, f'DR1TOT{suf}.XPT'), encoding='infer')

        # Merge on SEQN starting from DEMO + MEC-examined adults
        df = demo[['SEQN', 'RIDAGEYR', 'RIAGENDR', 'WTMEC2YR', 'SDMVSTRA', 'SDMVPSU', 'INDFMPIR']].copy()
        df['cycle'] = cycle_name
        df['wtmec4yr'] = df['WTMEC2YR'] / 2.0

        # Average up to 3 brachial readings for SBP / DBP (and pulse BPXPLS)
        bpx_sub = bpx[['SEQN', 'BPXSY1', 'BPXSY2', 'BPXSY3', 'BPXDI1', 'BPXDI2', 'BPXDI3', 'BPXPLS']].copy()
        bpx_sub['ap_hi'] = bpx_sub[['BPXSY1', 'BPXSY2', 'BPXSY3']].mean(axis=1)
        bpx_sub['ap_lo'] = bpx_sub[['BPXDI1', 'BPXDI2', 'BPXDI3']].mean(axis=1)
        bpx_sub.loc[bpx_sub['ap_lo'] == 0, 'ap_lo'] = np.nan
        bpx_sub = bpx_sub.rename(columns={'BPXPLS': 'resting_hr'})
        df = df.merge(bpx_sub[['SEQN', 'ap_hi', 'ap_lo', 'resting_hr']], on='SEQN', how='left')

        # BP meds
        bpq_sub = bpq[['SEQN', 'BPQ050A']].copy()
        bpq_sub['bp_meds'] = np.where(bpq_sub['BPQ050A'] == 1, 1.0,
                             np.where(bpq_sub['BPQ050A'] == 2, 0.0, np.nan))
        df = df.merge(bpq_sub[['SEQN', 'bp_meds']], on='SEQN', how='left')

        # Anthropometrics
        df = df.merge(bmx[['SEQN', 'BMXBMI', 'BMXHT', 'BMXWT']], on='SEQN', how='left')

        # Lipids & HbA1c
        df = df.merge(tchol[['SEQN', 'LBXTC']], on='SEQN', how='left')
        df = df.merge(hdl[['SEQN', 'LBDHDD']], on='SEQN', how='left')
        df = df.merge(ghb[['SEQN', 'LBXGH']], on='SEQN', how='left')

        # Diabetes diagnosis (DIQ010: 1=Yes, 2=No, 3=Borderline)
        diq_sub = diq[['SEQN', 'DIQ010']].copy()
        diq_sub['diabetes_sr'] = np.where(diq_sub['DIQ010'] == 1, 1.0,
                                 np.where(diq_sub['DIQ010'].isin([2, 3]), 0.0, np.nan))
        df = df.merge(diq_sub[['SEQN', 'diabetes_sr']], on='SEQN', how='left')

        # CVD Outcome (MCQ160B-F)
        mcq_cols = ['MCQ160B', 'MCQ160C', 'MCQ160D', 'MCQ160E', 'MCQ160F']
        df = df.merge(mcq[['SEQN'] + mcq_cols], on='SEQN', how='left')

        # Smoking (SMQ020: >=100 cigs; SMQ040: 1/2 current, 3 not at all)
        smq_sub = smq[['SEQN', 'SMQ020', 'SMQ040']].copy()
        smoke = np.full(len(smq_sub), np.nan)
        smoke[(smq_sub['SMQ020'] == 2) | (smq_sub['SMQ040'] == 3)] = 0.0
        smoke[smq_sub['SMQ040'].isin([1, 2])] = 1.0
        smq_sub['smoke'] = smoke
        df = df.merge(smq_sub[['SEQN', 'smoke']], on='SEQN', how='left')

        # Alcohol (ALQ130 drinks/day when drinking; ALQ101/ALQ111 never/ever)
        ever_col = 'ALQ101' if 'ALQ101' in alq.columns else 'ALQ111'
        alq_sub = alq[['SEQN', ever_col, 'ALQ130']].copy()
        alq_sub['ALQ130_clean'] = _clean_nhanes_refused_dk(alq_sub['ALQ130'], codes=(777, 999))
        alco_drinks = np.where(alq_sub[ever_col] == 2, 0.0, alq_sub['ALQ130_clean'])
        alq_sub['alco_drinks'] = np.clip(alco_drinks, 0, 25)
        df = df.merge(alq_sub[['SEQN', 'alco_drinks']], on='SEQN', how='left')

        # Physical activity (vigorous/moderate recreational PAQ650/PAQ665, sedentary PAD680)
        paq_sub = paq[['SEQN', 'PAQ605', 'PAQ620', 'PAQ650', 'PAQ665', 'PAD680']].copy()
        pad680 = _clean_nhanes_refused_dk(paq_sub['PAD680'], codes=(7777, 9999))
        any_valid_pa = paq_sub[['PAQ605', 'PAQ620', 'PAQ650', 'PAQ665']].isin([1, 2]).any(axis=1)
        any_active = (paq_sub[['PAQ605', 'PAQ620', 'PAQ650', 'PAQ665']] == 1).any(axis=1)
        paq_sub['active'] = np.where(~any_valid_pa, np.nan, np.where(any_active, 1.0, 0.0))
        paq_sub['sedentary_min'] = pad680
        df = df.merge(paq_sub[['SEQN', 'active', 'sedentary_min']], on='SEQN', how='left')

        # Sleep (SLD012)
        slq_sub = slq[['SEQN', 'SLD012']].copy()
        df = df.merge(slq_sub, on='SEQN', how='left')

        # General health (HUQ010: 1=Excellent..5=Poor)
        huq_sub = huq[['SEQN', 'HUQ010']].copy()
        huq_sub['gen_health'] = _clean_nhanes_refused_dk(huq_sub['HUQ010'], codes=(7, 9))
        df = df.merge(huq_sub[['SEQN', 'gen_health']], on='SEQN', how='left')

        # Dietary sodium day 1 (DR1TSODI mg)
        df = df.merge(dr[['SEQN', 'DR1TSODI']], on='SEQN', how='left')

        cycles.append(df)

    nh = pd.concat(cycles, ignore_index=True)

    # Restrict to adults >= 20 years examined at MEC (WTMEC2YR > 0) with valid CVD outcome
    mcq_cols = ['MCQ160B', 'MCQ160C', 'MCQ160D', 'MCQ160E', 'MCQ160F']
    valid_outcome = nh[mcq_cols].isin([1.0, 2.0]).any(axis=1)
    nh = nh[(nh['RIDAGEYR'] >= 20) & (nh['WTMEC2YR'] > 0) & valid_outcome].copy().reset_index(drop=True)

    nh['cardio'] = (nh[mcq_cols] == 1.0).any(axis=1).astype(int)
    # Diabetes composite outcome: diagnosed OR HbA1c >= 6.5%
    nh['diabetes'] = np.where((nh['diabetes_sr'] == 1.0) | (nh['LBXGH'] >= 6.5), 1, 0)

    # Harmonize core column names
    nh = nh.rename(columns={
        'RIDAGEYR': 'age_years',
        'BMXBMI': 'bmi',
        'BMXHT': 'height',
        'BMXWT': 'weight',
        'LBXTC': 'total_chol',
        'LBDHDD': 'hdl_chol',
        'LBXGH': 'hba1c',
        'SLD012': 'sleep_hours',
        'DR1TSODI': 'sodium_mg',
    })
    # gender: NHANES RIAGENDR 1=Male, 2=Female -> harmonise to Kaggle convention (1=Female, 2=Male) AND binary sex_male (0/1)
    nh['gender'] = np.where(nh['RIAGENDR'] == 2, 1, 2)
    nh['gender_binary'] = np.where(nh['RIAGENDR'] == 1, 1, 0)
    nh['alco_heavy'] = np.where(nh['alco_drinks'].isna(), np.nan, (nh['alco_drinks'] >= 3).astype(float))

    # Derive pulse pressure and MAP (leaves NaN where BP is missing)
    nh['pulse_pressure'] = nh['ap_hi'] - nh['ap_lo']
    nh['map'] = nh['ap_lo'] + (nh['pulse_pressure'] / 3.0)

    # Record missingness audit before imputation
    audit_vars = ['ap_hi', 'ap_lo', 'resting_hr', 'bp_meds', 'bmi', 'total_chol', 'hdl_chol',
                  'hba1c', 'smoke', 'alco_drinks', 'active', 'sedentary_min', 'sleep_hours',
                  'gen_health', 'sodium_mg', 'INDFMPIR']
    miss_rates = {v: round(float(nh[v].isna().mean() * 100.0), 2) for v in audit_vars}
    nh.attrs['missingness_rates_pct'] = miss_rates
    nh.attrs['total_adults_mec'] = len(nh)
    nh.attrs['cvd_cases'] = int(nh['cardio'].sum())
    nh.attrs['cvd_prevalence_unweighted'] = round(float(nh['cardio'].mean()), 4)
    # Weighted prevalence
    w = nh['wtmec4yr'].to_numpy()
    nh.attrs['cvd_prevalence_weighted'] = round(float(np.sum(w * nh['cardio'].to_numpy()) / np.sum(w)), 4)

    return nh


def load_brfss_diabetes_dataset(
    filepath: Optional[str] = None,
    max_records: Optional[int] = None
) -> pd.DataFrame:
    """Loads CDC BRFSS 2015 Diabetes Health Indicators (70,692 balanced subsample)."""
    path = filepath or BRFSS_DIABETES_PATH
    if not os.path.exists(path):
        raise FileNotFoundError(f"BRFSS Diabetes dataset not found at {path}.")
    df = pd.read_csv(path)
    df = df.rename(columns={
        'Diabetes_binary': 'diabetes',
        'Sex': 'gender_binary',
        'Age': 'age_category',
        'BMI': 'bmi',
        'Smoker': 'smoke',
        'PhysActivity': 'active',
        'HighBP': 'high_bp',
        'HighChol': 'high_chol',
        'HvyAlcoholConsump': 'heavy_alcohol',
        'GenHlth': 'gen_health',
        'Fruits': 'fruits',
        'Veggies': 'veggies',
    })
    df['diabetes'] = df['diabetes'].astype(int)
    if max_records and len(df) > max_records:
        df = df.sample(n=max_records, random_state=42).reset_index(drop=True)
    return df


def load_uci_cleveland_dataset(filepath: Optional[str] = None) -> pd.DataFrame:
    """Loads UCI Cleveland Heart Disease dataset (303 records; Detrano et al., 1989)."""
    path = filepath or UCI_HEART_PATH
    if not os.path.exists(path):
        raise FileNotFoundError(f"UCI Cleveland dataset not found at {path}.")
    df = pd.read_csv(path)
    if 'target' in df.columns:
        df['cardio'] = (df['target'] > 0).astype(int)
    return df


def load_uci_early_diabetes_dataset(filepath: Optional[str] = None) -> pd.DataFrame:
    """
    Loads UCI Early Stage Diabetes Risk Prediction dataset (520 records; Islam et al., 2020).
    Explicitly documented as a symptom-based recognition task rather than pre-symptomatic
    risk prediction.
    """
    path = filepath or UCI_EARLY_DIABETES_PATH
    if not os.path.exists(path):
        raise FileNotFoundError(f"UCI Early Diabetes dataset not found at {path}.")
    df = pd.read_csv(path)
    df['target'] = (df['class'] == 'Positive').astype(int)
    df['Gender'] = (df['Gender'] == 'Male').astype(int)
    for c in df.columns:
        if c not in ['Age', 'Gender', 'class', 'target']:
            df[c] = (df[c] == 'Yes').astype(int)
    return df


def get_dataset_profile(df: pd.DataFrame) -> Dict[str, Any]:
    return {
        'total_samples': len(df),
        'positive_prevalence': float(round(df['cardio'].mean(), 4)) if 'cardio' in df.columns else None,
        'mean_age': float(round(df['age_years'].mean(), 1)) if 'age_years' in df.columns else None,
        'female_pct': float(round((df['gender'] == 1).mean() * 100, 1)) if 'gender' in df.columns else None,
        'smoker_pct': float(round(df['smoke'].mean() * 100, 1)) if 'smoke' in df.columns else None,
        'active_pct': float(round(df['active'].mean() * 100, 1)) if 'active' in df.columns else None,
        'mean_sbp': float(round(df['ap_hi'].mean(), 1)) if 'ap_hi' in df.columns else None,
        'mean_dbp': float(round(df['ap_lo'].mean(), 1)) if 'ap_lo' in df.columns else None,
        'mean_weight': float(round(df['weight'].mean(), 1)) if 'weight' in df.columns else None,
        'mean_height': float(round(df['height'].mean(), 1)) if 'height' in df.columns else None,
    }

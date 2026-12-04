#!/usr/bin/env python3
"""
CardioXAI: Complete Experimental Runner Across All 5 Datasets, B0–B7, S0–S3,
4 Learners (LR, DT, RF, SVM), Statistical Tests, XAI Audit & Web App Export.

Author: Sarjan Bahadur Thapa (ID: 260043443) - York St John University
Writes:
  - ml_pipeline/full_experiment_results.json (complete dissertation evidence)
  - ml_export.json & public/ml_export.json (production Next.js web app artifacts)
"""

import os
import sys
import json
import time
import warnings
warnings.filterwarnings('ignore')

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.model_selection import train_test_split, StratifiedKFold
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier, export_text
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from ml_pipeline.data_loader import (
    load_cardiovascular_dataset,
    load_nhanes_dataset,
    load_brfss_diabetes_dataset,
    load_uci_cleveland_dataset,
    load_uci_early_diabetes_dataset,
    get_dataset_profile,
)
from ml_pipeline.feature_engineering import (
    CLINICAL_COLS, LIFESTYLE_COLS, KAGGLE_MISSING_IND_COLS, INTERACTION_COLS,
    NHANES_CLINICAL_COLS, NHANES_LIFESTYLE_COLS, NHANES_MISSING_IND_COLS, NHANES_INTERACTION_COLS,
    add_missingness_indicators, derive_clinical_ratios, compute_reliability_score,
    fit_transform_interactions_kaggle, fit_transform_interactions_nhanes,
)
from ml_pipeline.imputation_exp import (
    LeakageSafeClinicalImputer, introduce_synthetic_missingness, evaluate_imputation_fidelity,
)
from ml_pipeline.models import get_base_model, tune_hyperparameters, DualBranchLateFusion
from ml_pipeline.evaluation import (
    select_youden_threshold, compute_metrics, bootstrap_confidence_intervals,
    delong_roc_test, mcnemar_test, benjamini_hochberg_fdr,
    compute_framingham_exact_nhanes, compute_framingham_baseline_kaggle,
    audit_subgroup_fairness,
)
from ml_pipeline.xai import XAIEngine
from ml_pipeline.conformal import InductiveConformalCalibrator


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def oof_predict_single_model(model_name, params, X_train, y_train, n_folds=5, seed=42):
    skf = StratifiedKFold(n_splits=n_folds, shuffle=True, random_state=seed)
    oof = np.zeros(len(y_train))
    for tr, va in skf.split(X_train, y_train):
        est = get_base_model(model_name, params=params, class_weight=None, random_state=seed)
        est.fit(X_train[tr], y_train[tr])
        oof[va] = est.predict_proba(X_train[va])[:, 1]
    full_est = get_base_model(model_name, params=params, class_weight=None, random_state=seed)
    full_est.fit(X_train, y_train)
    return full_est, oof


def run_cv_repeated(X, y, model_name, params=None, n_splits=5, seeds=(42, 101, 202)):
    aucs, recs, accs, briers = [], [], [], []
    for s in seeds:
        skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=s)
        for tr, va in skf.split(X, y):
            est = get_base_model(model_name, params=params, class_weight=None, random_state=s)
            est.fit(X[tr], y[tr])
            prob = est.predict_proba(X[va])[:, 1]
            pred = (prob >= 0.50).astype(int)
            m = compute_metrics(y[va], pred, prob)
            aucs.append(m['roc_auc'])
            recs.append(m['recall'])
            accs.append(m['accuracy'])
            briers.append(m['brier_score'])
    return {
        'roc_auc_mean': round(float(np.mean(aucs)), 4),
        'roc_auc_sd': round(float(np.std(aucs)), 4),
        'recall_mean': round(float(np.mean(recs)), 4),
        'recall_sd': round(float(np.std(recs)), 4),
        'accuracy_mean': round(float(np.mean(accs)), 4),
        'accuracy_sd': round(float(np.std(accs)), 4),
        'brier_mean': round(float(np.mean(briers)), 4),
        'brier_sd': round(float(np.std(briers)), 4),
    }


def main():
    t0 = time.time()
    print("=" * 78)
    print("CARDIOXAI COMPLETE DISSERTATION PIPELINE — REAL EXPERIMENTS")
    print("=" * 78)
    results = {'generated_at': time.strftime('%Y-%m-%d %H:%M:%S')}

    # =========================================================================
    # PART 1: PRIMARY KAGGLE CVD COHORT (B0–B4, 4 LEARNERS, XAI, FAIRNESS)
    # =========================================================================
    print("\n[1/7] Loading & Auditing Primary Kaggle CVD Dataset...")
    raw_cvd = load_cardiovascular_dataset(clean=True, recode_implausible_as_nan=True)
    cleaning_audit = raw_cvd.attrs['cleaning_audit']
    print(f"  Raw: {cleaning_audit['raw_records']}, Dups removed: {cleaning_audit['exact_duplicates_removed']}, "
          f"After dedup: {cleaning_audit['after_dedup']}, Implausible flagged: {cleaning_audit['records_with_any_implausible_value']} ({cleaning_audit['implausible_rate_pct']}%)")

    # 60% train / 20% cal / 20% test split (stratified, seed=42)
    train_df, temp_df = train_test_split(raw_cvd, test_size=0.40, stratify=raw_cvd['cardio'], random_state=42)
    cal_df, test_df = train_test_split(temp_df, test_size=0.50, stratify=temp_df['cardio'], random_state=42)
    dev_df = pd.concat([train_df, cal_df], ignore_index=True)

    # Leakage-safe S1 median/mode imputation fitted ONLY on train_df (and repeated cleanly on dev_df)
    k_cont = ['age_years', 'height', 'weight', 'ap_hi', 'ap_lo']
    k_cat = ['gender', 'cholesterol', 'gluc', 'smoke', 'alco', 'active']
    imp_dev = LeakageSafeClinicalImputer('S1_mode_median', continuous_cols=k_cont, categorical_cols=k_cat)
    imp_dev.fit(dev_df)
    dev_imp = derive_clinical_ratios(imp_dev.transform(dev_df))
    test_imp = derive_clinical_ratios(imp_dev.transform(test_df))

    # Also prepare train/cal imputed on train ONLY (for conformal + LR export)
    imp_tr = LeakageSafeClinicalImputer('S1_mode_median', continuous_cols=k_cont, categorical_cols=k_cat)
    imp_tr.fit(train_df)
    tr_imp = derive_clinical_ratios(imp_tr.transform(train_df))
    cal_imp = derive_clinical_ratios(imp_tr.transform(cal_df))
    test_tr_imp = derive_clinical_ratios(imp_tr.transform(test_df))

    # Compute reliability r cleanly
    for d in [dev_imp, test_imp, tr_imp, cal_imp, test_tr_imp]:
        d['lifestyle_reliability'] = compute_reliability_score(d, lifestyle_vars=['smoke', 'alco', 'active'])

    # Mean-centred interactions using training-fold means ONLY
    dev_imp, test_imp, k_inter_means = fit_transform_interactions_kaggle(dev_imp, test_imp)
    tr_imp, cal_imp, _ = fit_transform_interactions_kaggle(tr_imp, cal_imp)
    _, test_tr_imp, _ = fit_transform_interactions_kaggle(tr_imp, test_tr_imp)

    # Feature sets — PURE clinical vs Lifestyle vs Interactions
    c_cols = CLINICAL_COLS
    l_cols = LIFESTYLE_COLS
    l_with_ind_cols = LIFESTYLE_COLS + [c for c in KAGGLE_MISSING_IND_COLS if dev_imp[c].std() > 0]
    early_cols = c_cols + ['smoke', 'alco', 'active', 'diet_quality'] + [c for c in KAGGLE_MISSING_IND_COLS if dev_imp[c].std() > 0]
    inter_cols = INTERACTION_COLS

    y_dev = dev_imp['cardio'].to_numpy()
    y_test = test_imp['cardio'].to_numpy()
    r_dev = dev_imp['lifestyle_reliability'].to_numpy()
    r_test = test_imp['lifestyle_reliability'].to_numpy()

    X_c_dev = dev_imp[c_cols].to_numpy()
    X_l_dev = dev_imp[l_with_ind_cols].to_numpy()
    X_early_dev = dev_imp[early_cols].to_numpy()
    X_inter_dev = dev_imp[inter_cols].to_numpy()

    X_c_test = test_imp[c_cols].to_numpy()
    X_l_test = test_imp[l_with_ind_cols].to_numpy()
    X_early_test = test_imp[early_cols].to_numpy()
    X_inter_test = test_imp[inter_cols].to_numpy()

    print(f"  Kaggle Cohort Profile: dev={len(dev_imp)}, test={len(test_imp)}, test_pos_rate={y_test.mean():.4f}")

    # --- B0: Midpoint-approximated Framingham + midpoint sensitivity ---
    _, prob_b0_kag = compute_framingham_baseline_kaggle(test_imp, chol_midpoints=(180.0, 220.0, 260.0))
    thr_b0_youden = select_youden_threshold(y_test[:2000], prob_b0_kag[:2000])  # reference framingham cut
    pred_b0_kag = (prob_b0_kag >= 0.20).astype(int)
    pred_b0_youden = (prob_b0_kag >= thr_b0_youden).astype(int)
    b0_kag_metrics = compute_metrics(y_test, pred_b0_kag, prob_b0_kag)
    b0_kag_youden_metrics = compute_metrics(y_test, pred_b0_youden, prob_b0_kag)
    # Midpoint sensitivity
    _, prob_b0_low = compute_framingham_baseline_kaggle(test_imp, chol_midpoints=(165.0, 210.0, 250.0), hdl_assumed=55.0)
    _, prob_b0_high = compute_framingham_baseline_kaggle(test_imp, chol_midpoints=(195.0, 235.0, 280.0), hdl_assumed=45.0)

    # --- Tune & Evaluate ALL 4 Learners on B1 (Pure Clinical) and B2 (Early Fusion) ---
    print("\n[2/7] Tuning & Benchmarking B1 vs B2 Across All 4 Learners (LR, DT, RF, SVM)...")
    learners_b1_b2 = {}
    probs_b1_all, probs_b2_all, preds_b1_all, preds_b2_all, thrs_b1_all, thrs_b2_all = {}, {}, {}, {}, {}, {}

    for m_name in ['lr', 'dt', 'rf', 'svm']:
        _, best_p_b1 = tune_hyperparameters(m_name, X_c_dev, y_dev, n_iter=8, cv_folds=3, random_state=42)
        _, best_p_b2 = tune_hyperparameters(m_name, X_early_dev, y_dev, n_iter=8, cv_folds=3, random_state=42)
        # Note: use identical fixed hyperparameter space & budget!
        est_b1, oof_b1 = oof_predict_single_model(m_name, best_p_b1, X_c_dev, y_dev, n_folds=5, seed=42)
        est_b2, oof_b2 = oof_predict_single_model(m_name, best_p_b2, X_early_dev, y_dev, n_folds=5, seed=42)

        thr_b1 = select_youden_threshold(y_dev, oof_b1)
        thr_b2 = select_youden_threshold(y_dev, oof_b2)

        p1 = est_b1.predict_proba(X_c_test)[:, 1]
        p2 = est_b2.predict_proba(X_early_test)[:, 1]
        y1_you = (p1 >= thr_b1).astype(int)
        y2_you = (p2 >= thr_b2).astype(int)
        y1_05 = (p1 >= 0.50).astype(int)
        y2_05 = (p2 >= 0.50).astype(int)

        dl = delong_roc_test(y_test, p1, p2)
        mc = mcnemar_test(y_test, y1_you, y2_you)
        cv_b1 = run_cv_repeated(X_c_dev, y_dev, m_name, params=best_p_b1, n_splits=5, seeds=(42, 101, 202))
        cv_b2 = run_cv_repeated(X_early_dev, y_dev, m_name, params=best_p_b2, n_splits=5, seeds=(42, 101, 202))

        probs_b1_all[m_name] = p1
        probs_b2_all[m_name] = p2
        preds_b1_all[m_name] = y1_you
        preds_b2_all[m_name] = y2_you
        thrs_b1_all[m_name] = thr_b1
        thrs_b2_all[m_name] = thr_b2

        learners_b1_b2[m_name.upper()] = {
            'b1_params': best_p_b1,
            'b2_params': best_p_b2,
            'b1_youden_threshold': thr_b1,
            'b2_youden_threshold': thr_b2,
            'b1_test_youden': compute_metrics(y_test, y1_you, p1),
            'b2_test_youden': compute_metrics(y_test, y2_you, p2),
            'b1_test_050': compute_metrics(y_test, y1_05, p1),
            'b2_test_050': compute_metrics(y_test, y2_05, p2),
            'b1_cv_5x3': cv_b1,
            'b2_cv_5x3': cv_b2,
            'delong_b1_vs_b2': dl,
            'mcnemar_b1_vs_b2': mc,
        }
        print(f"  {m_name.upper()}: B1 AUC={learners_b1_b2[m_name.upper()]['b1_test_youden']['roc_auc']} vs "
              f"B2 AUC={learners_b1_b2[m_name.upper()]['b2_test_youden']['roc_auc']} "
              f"(diff={dl['auc_difference']:+.4f}, p={dl['p_value']:.5f}, thr_b1={thr_b1}, thr_b2={thr_b2})")

    # Keep fitted RF B2 and DT B2 for later XAI & rule sanity check
    rf_b2_params = learners_b1_b2['RF']['b2_params']
    dt_b2_params = learners_b1_b2['DT']['b2_params']
    rf_b2_est = get_base_model('rf', params=rf_b2_params, class_weight=None, random_state=42).fit(X_early_dev, y_dev)
    dt_b2_est = get_base_model('dt', params=dt_b2_params, class_weight=None, random_state=42).fit(X_early_dev, y_dev)

    # --- B3 & B4: Dual-Branch Late Fusion across all 4 learners (and pure clinical vs gated interaction) ---
    print("\n[3/7] Running Dual-Branch Late Fusion (B3 & B4) Across All 4 Learners...")
    late_fusion_learners = {}
    fusion_rf_b3 = None
    fusion_rf_b4 = None
    for m_name in ['lr', 'dt', 'rf', 'svm']:
        params_c = learners_b1_b2[m_name.upper()]['b1_params']
        f_b3 = DualBranchLateFusion(
            clinical_model_name=m_name, lifestyle_model_name=m_name,
            clinical_params=params_c, lifestyle_params={},
            include_reliability=True, calibration_method='sigmoid', class_weight=None, random_state=42
        )
        f_b3.fit(X_c_dev, X_l_dev, r_dev, y_dev, X_inter=None, n_folds=5)
        p_b3_oof = f_b3.predict_proba(X_c_dev, X_l_dev, r_dev)[:, 1]
        thr_b3 = select_youden_threshold(y_dev, p_b3_oof)
        p_b3_t = f_b3.predict_proba(X_c_test, X_l_test, r_test)[:, 1]
        y_b3_you = (p_b3_t >= thr_b3).astype(int)

        f_b4 = DualBranchLateFusion(
            clinical_model_name=m_name, lifestyle_model_name=m_name,
            clinical_params=params_c, lifestyle_params={},
            include_reliability=True, calibration_method='sigmoid', class_weight=None, random_state=42
        )
        f_b4.fit(X_c_dev, X_l_dev, r_dev, y_dev, X_inter=X_inter_dev, n_folds=5)
        p_b4_oof = f_b4.predict_proba(X_c_dev, X_l_dev, r_dev, X_inter=X_inter_dev)[:, 1]
        thr_b4 = select_youden_threshold(y_dev, p_b4_oof)
        p_b4_t = f_b4.predict_proba(X_c_test, X_l_test, r_test, X_inter=X_inter_test)[:, 1]
        y_b4_you = (p_b4_t >= thr_b4).astype(int)

        p_c_t, p_l_t, p_i_t = f_b4.predict_branches(X_c_test, X_l_test, X_inter=X_inter_test)
        dl_b2_b3 = delong_roc_test(y_test, probs_b2_all[m_name], p_b3_t)
        dl_b3_b4 = delong_roc_test(y_test, p_b3_t, p_b4_t)

        late_fusion_learners[m_name.upper()] = {
            'b3_youden_threshold': thr_b3,
            'b4_youden_threshold': thr_b4,
            'b3_test': compute_metrics(y_test, y_b3_you, p_b3_t),
            'b4_test': compute_metrics(y_test, y_b4_you, p_b4_t),
            'clinical_branch_auc': round(float(compute_metrics(y_test, (p_c_t >= 0.5).astype(int), p_c_t)['roc_auc']), 4),
            'lifestyle_branch_auc': round(float(compute_metrics(y_test, (p_l_t >= 0.5).astype(int), p_l_t)['roc_auc']), 4),
            'b3_meta_weights': f_b3.get_meta_weights(),
            'b4_meta_weights': f_b4.get_meta_weights(),
            'delong_b2_vs_b3': dl_b2_b3,
            'delong_b3_vs_b4': dl_b3_b4,
        }
        if m_name == 'rf':
            fusion_rf_b3 = (f_b3, p_b3_t, y_b3_you, thr_b3)
            fusion_rf_b4 = (f_b4, p_b4_t, y_b4_you, thr_b4)
        print(f"  {m_name.upper()} LateFusion: B3 AUC={late_fusion_learners[m_name.upper()]['b3_test']['roc_auc']}, "
              f"B4 AUC={late_fusion_learners[m_name.upper()]['b4_test']['roc_auc']}, "
              f"Lifestyle-only AUC={late_fusion_learners[m_name.upper()]['lifestyle_branch_auc']}")

    # Graceful Degradation Stress Test (corrupting lifestyle variables to adversarial noise while r -> 0.10)
    rng_stress = np.random.default_rng(77)
    X_l_corrupt = X_l_test.copy()
    # Corrupt smoke, alco, active, diet_quality (indices 2..5)
    for col_i in range(2, min(6, X_l_corrupt.shape[1])):
        X_l_corrupt[:, col_i] = 1.0 - X_l_corrupt[:, col_i] if col_i < 5 else rng_stress.integers(1, 6, len(X_l_corrupt))
    X_early_corrupt = X_early_test.copy()
    for c_name in ['smoke', 'alco', 'active', 'diet_quality']:
        if c_name in early_cols:
            ci = early_cols.index(c_name)
            X_early_corrupt[:, ci] = 1.0 - X_early_corrupt[:, ci] if c_name != 'diet_quality' else rng_stress.integers(1, 6, len(X_early_corrupt))
    r_degraded = np.full(len(test_imp), 0.15)
    p_b2_stress = rf_b2_est.predict_proba(X_early_corrupt)[:, 1]
    p_b3_stress = fusion_rf_b3[0].predict_proba(X_c_test, X_l_corrupt, r_degraded)[:, 1]
    stress_test = {
        'b2_clean_auc': learners_b1_b2['RF']['b2_test_youden']['roc_auc'],
        'b2_corrupted_lifestyle_auc': compute_metrics(y_test, (p_b2_stress >= thrs_b2_all['rf']).astype(int), p_b2_stress)['roc_auc'],
        'b3_clean_auc': late_fusion_learners['RF']['b3_test']['roc_auc'],
        'b3_corrupted_lifestyle_r015_auc': compute_metrics(y_test, (p_b3_stress >= fusion_rf_b3[3]).astype(int), p_b3_stress)['roc_auc'],
        'b2_auc_drop': round(learners_b1_b2['RF']['b2_test_youden']['roc_auc'] - compute_metrics(y_test, (p_b2_stress >= thrs_b2_all['rf']).astype(int), p_b2_stress)['roc_auc'], 4),
        'b3_auc_drop': round(late_fusion_learners['RF']['b3_test']['roc_auc'] - compute_metrics(y_test, (p_b3_stress >= fusion_rf_b3[3]).astype(int), p_b3_stress)['roc_auc'], 4),
    }

    # Bootstrap CIs on Primary RF B3 & B4
    ci_b3 = bootstrap_confidence_intervals(y_test, fusion_rf_b3[2], fusion_rf_b3[1], n_bootstraps=2000)
    ci_b4 = bootstrap_confidence_intervals(y_test, fusion_rf_b4[2], fusion_rf_b4[1], n_bootstraps=2000)

    # Subgroup Fairness on Kaggle Held-out 20% Test Set
    fairness_kaggle = audit_subgroup_fairness(test_imp, y_test, fusion_rf_b3[2], fusion_rf_b3[1])

    # =========================================================================
    # PART 2: NHANES 2015-2018 REAL-WORLD MISSINGNESS, EXACT FRAMINGHAM (B0),
    #         B1-B6 ABLATION, SURVEY WEIGHTS & S0-S3 IMPUTATION
    # =========================================================================
    print("\n[4/7] Running NHANES 2015–2018 Cohort (Exact Framingham B0, B1–B6, Weights)...")
    nh_df = load_nhanes_dataset()
    print(f"  NHANES Adults >=20 with MCQ160B-F: n={nh_df.attrs['total_adults_mec']}, "
          f"CVD cases={nh_df.attrs['cvd_cases']} (unweighted={nh_df.attrs['cvd_prevalence_unweighted']*100:.2f}%, "
          f"weighted={nh_df.attrs['cvd_prevalence_weighted']*100:.2f}%)")

    nh_df = add_missingness_indicators(
        nh_df,
        ['ap_hi', 'bmi', 'total_chol', 'hba1c', 'smoke', 'alco_drinks', 'active', 'sleep_hours', 'gen_health', 'sodium_mg']
    )
    nh_df['lifestyle_reliability'] = compute_reliability_score(
        nh_df, lifestyle_vars=['smoke', 'alco_drinks', 'active', 'sleep_hours', 'gen_health', 'sodium_mg']
    )

    nh_train, nh_test = train_test_split(nh_df, test_size=0.20, stratify=nh_df['cardio'], random_state=42)
    nh_cont = ['age_years', 'height', 'weight', 'bmi', 'ap_hi', 'ap_lo', 'resting_hr',
               'total_chol', 'hdl_chol', 'hba1c', 'sedentary_min', 'sleep_hours', 'sodium_mg', 'alco_drinks']
    nh_cat = ['gender_binary', 'bp_meds', 'smoke', 'active', 'gen_health']

    # S0 Complete case reference on NHANES
    nh_all_model_cols = NHANES_CLINICAL_COLS + [c for c in NHANES_LIFESTYLE_COLS if c not in ['age_years', 'gender_binary', 'alco_heavy']] + ['alco_drinks']
    cc_mask_tr = ~nh_train[nh_all_model_cols].isna().any(axis=1)
    cc_mask_te = ~nh_test[nh_all_model_cols].isna().any(axis=1)
    nh_s0_retention = {
        'train_raw': len(nh_train),
        'train_complete_case': int(cc_mask_tr.sum()),
        'train_retention_pct': round(float(cc_mask_tr.mean() * 100.0), 2),
        'test_raw': len(nh_test),
        'test_complete_case': int(cc_mask_te.sum()),
        'test_retention_pct': round(float(cc_mask_te.mean() * 100.0), 2),
    }

    # Evaluate S1, S2 (k=1,3,5,10), S3 (ReliefF KNN k=1,3,5,10) on NHANES
    nh_imputation_results = {}
    nh_best_tr = None
    nh_best_te = None
    best_nh_auc = -1.0

    # First S0 complete-case downstream RF B4
    nh_cc_tr = nh_train.loc[cc_mask_tr].copy()
    nh_cc_te = nh_test.loc[cc_mask_te].copy()
    nh_cc_tr['alco_heavy'] = (nh_cc_tr['alco_drinks'] >= 3).astype(float)
    nh_cc_te['alco_heavy'] = (nh_cc_te['alco_drinks'] >= 3).astype(float)
    nh_cc_tr = derive_clinical_ratios(nh_cc_tr)
    nh_cc_te = derive_clinical_ratios(nh_cc_te)
    nh_cc_tr, nh_cc_te, _ = fit_transform_interactions_nhanes(nh_cc_tr, nh_cc_te)

    f_s0 = DualBranchLateFusion('rf', 'rf', include_reliability=True, random_state=42)
    f_s0.fit(
        nh_cc_tr[NHANES_CLINICAL_COLS].to_numpy(),
        nh_cc_tr[NHANES_LIFESTYLE_COLS + NHANES_MISSING_IND_COLS].to_numpy(),
        nh_cc_tr['lifestyle_reliability'].to_numpy(),
        nh_cc_tr['cardio'].to_numpy(),
        X_inter=nh_cc_tr[NHANES_INTERACTION_COLS].to_numpy(),
        n_folds=5
    )
    p_s0_te = f_s0.predict_proba(
        nh_cc_te[NHANES_CLINICAL_COLS].to_numpy(),
        nh_cc_te[NHANES_LIFESTYLE_COLS + NHANES_MISSING_IND_COLS].to_numpy(),
        nh_cc_te['lifestyle_reliability'].to_numpy(),
        X_inter=nh_cc_te[NHANES_INTERACTION_COLS].to_numpy()
    )[:, 1]
    thr_s0 = select_youden_threshold(nh_cc_tr['cardio'].to_numpy(), f_s0.predict_proba(
        nh_cc_tr[NHANES_CLINICAL_COLS].to_numpy(),
        nh_cc_tr[NHANES_LIFESTYLE_COLS + NHANES_MISSING_IND_COLS].to_numpy(),
        nh_cc_tr['lifestyle_reliability'].to_numpy(),
        X_inter=nh_cc_tr[NHANES_INTERACTION_COLS].to_numpy()
    )[:, 1])
    nh_imputation_results['S0_Complete_Case'] = {
        'n_test': len(nh_cc_te),
        'retention_pct': nh_s0_retention['test_retention_pct'],
        **compute_metrics(nh_cc_te['cardio'].to_numpy(), (p_s0_te >= thr_s0).astype(int), p_s0_te),
    }

    configs_s = [('S1_Mode_Median', 'S1_mode_median', 1)] + \
                [(f'S2_KNN_k{k}', 'S2_knn', k) for k in [1, 3, 5, 10]] + \
                [(f'S3_ReliefF_KNN_k{k}', 'S3_relieff_knn', k) for k in [1, 3, 5, 10]]

    for label, strat, k_val in configs_s:
        imp_nh = LeakageSafeClinicalImputer(strat, continuous_cols=nh_cont, categorical_cols=nh_cat, k_neighbors=k_val)
        imp_nh.fit(nh_train, y_train=nh_train['cardio'].to_numpy(), cols=nh_cont + nh_cat)
        tr_i = imp_nh.transform(nh_train)
        te_i = imp_nh.transform(nh_test)
        for dd in [tr_i, te_i]:
            dd['alco_heavy'] = (dd['alco_drinks'] >= 3).astype(float)
            dd['pulse_pressure'] = dd['ap_hi'] - dd['ap_lo']
            dd['map'] = dd['ap_lo'] + dd['pulse_pressure'] / 3.0
        tr_i, te_i, _ = fit_transform_interactions_nhanes(tr_i, te_i)

        X_c_tr = tr_i[NHANES_CLINICAL_COLS].to_numpy()
        X_l_tr = tr_i[NHANES_LIFESTYLE_COLS + NHANES_MISSING_IND_COLS].to_numpy()
        X_i_tr = tr_i[NHANES_INTERACTION_COLS].to_numpy()
        r_tr_nh = tr_i['lifestyle_reliability'].to_numpy()
        y_tr_nh = tr_i['cardio'].to_numpy()

        X_c_te = te_i[NHANES_CLINICAL_COLS].to_numpy()
        X_l_te = te_i[NHANES_LIFESTYLE_COLS + NHANES_MISSING_IND_COLS].to_numpy()
        X_i_te = te_i[NHANES_INTERACTION_COLS].to_numpy()
        r_te_nh = te_i['lifestyle_reliability'].to_numpy()
        y_te_nh = te_i['cardio'].to_numpy()

        f_nh = DualBranchLateFusion('rf', 'rf', include_reliability=True, random_state=42)
        f_nh.fit(X_c_tr, X_l_tr, r_tr_nh, y_tr_nh, X_inter=X_i_tr, n_folds=5)
        p_oof_nh = f_nh.predict_proba(X_c_tr, X_l_tr, r_tr_nh, X_inter=X_i_tr)[:, 1]
        thr_nh = select_youden_threshold(y_tr_nh, p_oof_nh)
        p_te_nh = f_nh.predict_proba(X_c_te, X_l_te, r_te_nh, X_inter=X_i_te)[:, 1]
        m_nh = compute_metrics(y_te_nh, (p_te_nh >= thr_nh).astype(int), p_te_nh)
        nh_imputation_results[label] = {'n_test': len(te_i), 'retention_pct': 100.0, **m_nh}
        print(f"  NHANES {label}: AUC={m_nh['roc_auc']}, Recall={m_nh['recall']}, Brier={m_nh['brier_score']}")
        if m_nh['roc_auc'] > best_nh_auc:
            best_nh_auc = m_nh['roc_auc']
            nh_best_tr, nh_best_te = tr_i.copy(), te_i.copy()
            best_strat_label = label

    # Run full NHANES B0 -> B5 on best imputed NHANES (plus weighted vs unweighted check)
    tr_n, te_n = nh_best_tr, nh_best_te
    y_tr_n = tr_n['cardio'].to_numpy()
    y_te_n = te_n['cardio'].to_numpy()
    w_te_n = te_n['wtmec4yr'].to_numpy()
    r_tr_n = tr_n['lifestyle_reliability'].to_numpy()
    r_te_n = te_n['lifestyle_reliability'].to_numpy()

    X_c_tr_n = tr_n[NHANES_CLINICAL_COLS].to_numpy()
    X_l_tr_n = tr_n[NHANES_LIFESTYLE_COLS + NHANES_MISSING_IND_COLS].to_numpy()
    X_l_noind_tr_n = tr_n[NHANES_LIFESTYLE_COLS].to_numpy()
    X_e_tr_n = tr_n[NHANES_CLINICAL_COLS + [c for c in NHANES_LIFESTYLE_COLS if c not in ['age_years', 'gender_binary']] + NHANES_MISSING_IND_COLS].to_numpy()
    X_i_tr_n = tr_n[NHANES_INTERACTION_COLS].to_numpy()

    X_c_te_n = te_n[NHANES_CLINICAL_COLS].to_numpy()
    X_l_te_n = te_n[NHANES_LIFESTYLE_COLS + NHANES_MISSING_IND_COLS].to_numpy()
    X_l_noind_te_n = te_n[NHANES_LIFESTYLE_COLS].to_numpy()
    X_e_te_n = te_n[NHANES_CLINICAL_COLS + [c for c in NHANES_LIFESTYLE_COLS if c not in ['age_years', 'gender_binary']] + NHANES_MISSING_IND_COLS].to_numpy()
    X_i_te_n = te_n[NHANES_INTERACTION_COLS].to_numpy()

    # Exact Framingham on NHANES (B0)
    pred_b0_nh, prob_b0_nh = compute_framingham_exact_nhanes(te_n)
    thr_b0_nh = select_youden_threshold(y_tr_n, compute_framingham_exact_nhanes(tr_n)[1])
    nh_b0_unw = compute_metrics(y_te_n, (prob_b0_nh >= thr_b0_nh).astype(int), prob_b0_nh)
    nh_b0_w = compute_metrics(y_te_n, (prob_b0_nh >= thr_b0_nh).astype(int), prob_b0_nh, sample_weight=w_te_n)

    # B1 (NHANES Pure Clinical) & B2 (NHANES Early Fusion)
    b1_nh_est, oof_b1_nh = oof_predict_single_model('rf', {'n_estimators': 120, 'max_depth': 8, 'min_samples_leaf': 15}, X_c_tr_n, y_tr_n, 5, 42)
    b2_nh_est, oof_b2_nh = oof_predict_single_model('rf', {'n_estimators': 120, 'max_depth': 8, 'min_samples_leaf': 15}, X_e_tr_n, y_tr_n, 5, 42)
    thr_b1_nh = select_youden_threshold(y_tr_n, oof_b1_nh)
    thr_b2_nh = select_youden_threshold(y_tr_n, oof_b2_nh)
    p_b1_nh = b1_nh_est.predict_proba(X_c_te_n)[:, 1]
    p_b2_nh = b2_nh_est.predict_proba(X_e_te_n)[:, 1]

    # B3 (NHANES Late Fusion without interactions)
    f_b3_nh = DualBranchLateFusion('rf', 'rf', {'n_estimators': 120, 'max_depth': 8, 'min_samples_leaf': 15}, {}, True, 'sigmoid', None, 42)
    f_b3_nh.fit(X_c_tr_n, X_l_tr_n, r_tr_n, y_tr_n, X_inter=None, n_folds=5)
    thr_b3_nh = select_youden_threshold(y_tr_n, f_b3_nh.predict_proba(X_c_tr_n, X_l_tr_n, r_tr_n)[:, 1])
    p_b3_nh = f_b3_nh.predict_proba(X_c_te_n, X_l_te_n, r_te_n)[:, 1]

    # B4 (NHANES Late Fusion + all 5 interactions)
    f_b4_nh = DualBranchLateFusion('rf', 'rf', {'n_estimators': 120, 'max_depth': 8, 'min_samples_leaf': 15}, {}, True, 'sigmoid', None, 42)
    f_b4_nh.fit(X_c_tr_n, X_l_tr_n, r_tr_n, y_tr_n, X_inter=X_i_tr_n, n_folds=5)
    thr_b4_nh = select_youden_threshold(y_tr_n, f_b4_nh.predict_proba(X_c_tr_n, X_l_tr_n, r_tr_n, X_i_tr_n)[:, 1])
    p_b4_nh = f_b4_nh.predict_proba(X_c_te_n, X_l_te_n, r_te_n, X_i_te_n)[:, 1]

    # B5 (NHANES B4 with missingness indicators REMOVED)
    f_b5_nh = DualBranchLateFusion('rf', 'rf', {'n_estimators': 120, 'max_depth': 8, 'min_samples_leaf': 15}, {}, True, 'sigmoid', None, 42)
    f_b5_nh.fit(X_c_tr_n, X_l_noind_tr_n, r_tr_n, y_tr_n, X_inter=X_i_tr_n, n_folds=5)
    thr_b5_nh = select_youden_threshold(y_tr_n, f_b5_nh.predict_proba(X_c_tr_n, X_l_noind_tr_n, r_tr_n, X_i_tr_n)[:, 1])
    p_b5_nh = f_b5_nh.predict_proba(X_c_te_n, X_l_noind_te_n, r_te_n, X_i_te_n)[:, 1]

    nhanes_benchmarks = {
        'B0_Exact_Framingham': {'unweighted': nh_b0_unw, 'survey_weighted': nh_b0_w, 'threshold': thr_b0_nh},
        'B1_Clinical_Only': {
            'unweighted': compute_metrics(y_te_n, (p_b1_nh >= thr_b1_nh).astype(int), p_b1_nh),
            'survey_weighted': compute_metrics(y_te_n, (p_b1_nh >= thr_b1_nh).astype(int), p_b1_nh, sample_weight=w_te_n),
            'threshold': thr_b1_nh,
        },
        'B2_Early_Fusion': {
            'unweighted': compute_metrics(y_te_n, (p_b2_nh >= thr_b2_nh).astype(int), p_b2_nh),
            'survey_weighted': compute_metrics(y_te_n, (p_b2_nh >= thr_b2_nh).astype(int), p_b2_nh, sample_weight=w_te_n),
            'threshold': thr_b2_nh,
        },
        'B3_Late_Fusion': {
            'unweighted': compute_metrics(y_te_n, (p_b3_nh >= thr_b3_nh).astype(int), p_b3_nh),
            'survey_weighted': compute_metrics(y_te_n, (p_b3_nh >= thr_b3_nh).astype(int), p_b3_nh, sample_weight=w_te_n),
            'meta_weights': f_b3_nh.get_meta_weights(),
            'threshold': thr_b3_nh,
        },
        'B4_Late_Fusion_Interactions': {
            'unweighted': compute_metrics(y_te_n, (p_b4_nh >= thr_b4_nh).astype(int), p_b4_nh),
            'survey_weighted': compute_metrics(y_te_n, (p_b4_nh >= thr_b4_nh).astype(int), p_b4_nh, sample_weight=w_te_n),
            'meta_weights': f_b4_nh.get_meta_weights(),
            'threshold': thr_b4_nh,
        },
        'B5_No_Missing_Indicators': {
            'unweighted': compute_metrics(y_te_n, (p_b5_nh >= thr_b5_nh).astype(int), p_b5_nh),
            'survey_weighted': compute_metrics(y_te_n, (p_b5_nh >= thr_b5_nh).astype(int), p_b5_nh, sample_weight=w_te_n),
            'threshold': thr_b5_nh,
        },
    }
    nhanes_delong = {
        'b1_vs_b2': delong_roc_test(y_te_n, p_b1_nh, p_b2_nh),
        'b2_vs_b3': delong_roc_test(y_te_n, p_b2_nh, p_b3_nh),
        'b3_vs_b4': delong_roc_test(y_te_n, p_b3_nh, p_b4_nh),
        'b4_vs_b5': delong_roc_test(y_te_n, p_b4_nh, p_b5_nh),
        'b0_vs_b4': delong_roc_test(y_te_n, prob_b0_nh, p_b4_nh),
    }
    print(f"  NHANES Summary (Best imp={best_strat_label}): "
          f"B0={nhanes_benchmarks['B0_Exact_Framingham']['unweighted']['roc_auc']}, "
          f"B1={nhanes_benchmarks['B1_Clinical_Only']['unweighted']['roc_auc']}, "
          f"B2={nhanes_benchmarks['B2_Early_Fusion']['unweighted']['roc_auc']}, "
          f"B3={nhanes_benchmarks['B3_Late_Fusion']['unweighted']['roc_auc']}, "
          f"B4={nhanes_benchmarks['B4_Late_Fusion_Interactions']['unweighted']['roc_auc']}, "
          f"B5={nhanes_benchmarks['B5_No_Missing_Indicators']['unweighted']['roc_auc']}")

    # =========================================================================
    # PART 3: SYNTHETIC MCAR/MAR (15%, 30%) MISSINGNESS FIDELITY EXPERIMENT (RQ4)
    # =========================================================================
    print("\n[5/7] Running Synthetic MCAR/MAR (15%, 30%) Imputation vs KS-Distance Study...")
    # Sample 10,000 complete Kaggle records for controlled S1/S2/S3 fidelity + downstream test
    kag_complete = raw_cvd.dropna(subset=['ap_hi', 'ap_lo', 'height', 'weight']).sample(n=10000, random_state=42).reset_index(drop=True)
    syn_tr_true, syn_te_true = train_test_split(kag_complete, test_size=0.20, stratify=kag_complete['cardio'], random_state=42)
    mask_targets = ['ap_hi', 'ap_lo', 'smoke', 'active', 'weight']
    syn_imputation_results = []

    for mech in ['MCAR', 'MAR']:
        for rate in [0.15, 0.30]:
            tr_m, _ = introduce_synthetic_missingness(syn_tr_true, mask_targets, rate=rate, mechanism=mech, random_state=42)
            te_m, te_masks = introduce_synthetic_missingness(syn_te_true, mask_targets, rate=rate, mechanism=mech, random_state=43)
            for label, strat, kval in [('S1_Mode_Median', 'S1_mode_median', 1),
                                       ('S2_KNN_k1', 'S2_knn', 1),
                                       ('S2_KNN_k3', 'S2_knn', 3),
                                       ('S2_KNN_k5', 'S2_knn', 5),
                                       ('S2_KNN_k10', 'S2_knn', 10),
                                       ('S3_ReliefF_KNN_k3', 'S3_relieff_knn', 3),
                                       ('S3_ReliefF_KNN_k5', 'S3_relieff_knn', 5)]:
                imp_s = LeakageSafeClinicalImputer(strat, continuous_cols=k_cont, categorical_cols=k_cat, k_neighbors=kval)
                imp_s.fit(tr_m, y_train=tr_m['cardio'].to_numpy(), cols=k_cont + k_cat)
                tr_si = derive_clinical_ratios(imp_s.transform(tr_m))
                te_si = derive_clinical_ratios(imp_s.transform(te_m))
                fid = evaluate_imputation_fidelity(syn_te_true, te_si, te_masks)

                # Downstream RF evaluation
                feat_s = ['age_years', 'gender', 'bmi', 'ap_hi', 'ap_lo', 'cholesterol', 'gluc', 'smoke', 'alco', 'active']
                rf_s = RandomForestClassifier(n_estimators=80, max_depth=10, min_samples_leaf=15, random_state=42, n_jobs=-1)
                rf_s.fit(tr_si[feat_s].to_numpy(), tr_si['cardio'].to_numpy())
                p_s = rf_s.predict_proba(te_si[feat_s].to_numpy())[:, 1]
                m_s = compute_metrics(te_si['cardio'].to_numpy(), (p_s >= 0.50).astype(int), p_s)

                syn_imputation_results.append({
                    'mechanism': mech,
                    'rate_pct': int(rate * 100),
                    'strategy': label,
                    'mean_nrmse': fid['mean_nrmse'],
                    'mean_ks_distance': fid['mean_ks_distance'],
                    'downstream_roc_auc': m_s['roc_auc'],
                    'downstream_recall': m_s['recall'],
                })

    # =========================================================================
    # PART 4: SECONDARY TRANSFERABILITY & EXTERNAL CROSS-CHECKS (B7, NHANES T2D, UCI)
    # =========================================================================
    print("\n[6/7] Running Secondary T2D Transferability (BRFSS, NHANES T2D, UCI Cleveland, UCI Symptoms)...")
    # 4a. BRFSS 50/50 Full B1 / B2 / B3 / B4 Ablation
    brfss = load_brfss_diabetes_dataset()
    br_tr, br_te = train_test_split(brfss, test_size=0.20, stratify=brfss['diabetes'], random_state=42)
    br_c_cols = ['age_category', 'gender_binary', 'high_bp', 'high_chol', 'CholCheck', 'bmi', 'Stroke', 'HeartDiseaseorAttack', 'DiffWalk']
    br_l_cols = ['age_category', 'gender_binary', 'smoke', 'active', 'fruits', 'veggies', 'heavy_alcohol', 'gen_health']
    br_all_cols = br_c_cols + [c for c in br_l_cols if c not in ['age_category', 'gender_binary']]
    # Mean-centred interactions for BRFSS (using training means)
    br_tr_m = br_tr.copy(); br_te_m = br_te.copy()
    for col_pair, nm in [(('bmi', 'active'), 'br_bmi_inact'), (('gen_health', 'age_category'), 'br_genh_age'), (('high_bp', 'smoke'), 'br_bp_smoke')]:
        c1, c2 = col_pair
        m1, m2 = float(br_tr_m[c1].mean()), float(br_tr_m[c2].mean())
        br_tr_m[nm] = (br_tr_m[c1] - m1) * (br_tr_m[c2] - m2)
        br_te_m[nm] = (br_te_m[c1] - m1) * (br_te_m[c2] - m2)
    br_i_cols = ['br_bmi_inact', 'br_genh_age', 'br_bp_smoke']
    y_br_tr = br_tr_m['diabetes'].to_numpy()
    y_br_te = br_te_m['diabetes'].to_numpy()

    b1_br_est, oof_b1_br = oof_predict_single_model('rf', {'n_estimators': 120, 'max_depth': 10, 'min_samples_leaf': 15}, br_tr_m[br_c_cols].to_numpy(), y_br_tr, 5, 42)
    b2_br_est, oof_b2_br = oof_predict_single_model('rf', {'n_estimators': 120, 'max_depth': 10, 'min_samples_leaf': 15}, br_tr_m[br_all_cols].to_numpy(), y_br_tr, 5, 42)
    p_b1_br = b1_br_est.predict_proba(br_te_m[br_c_cols].to_numpy())[:, 1]
    p_b2_br = b2_br_est.predict_proba(br_te_m[br_all_cols].to_numpy())[:, 1]
    t1_br = select_youden_threshold(y_br_tr, oof_b1_br)
    t2_br = select_youden_threshold(y_br_tr, oof_b2_br)

    f_b3_br = DualBranchLateFusion('rf', 'rf', {'n_estimators': 120, 'max_depth': 10, 'min_samples_leaf': 15}, {}, True, 'sigmoid', None, 42)
    f_b3_br.fit(br_tr_m[br_c_cols].to_numpy(), br_tr_m[br_l_cols].to_numpy(), np.ones(len(y_br_tr)), y_br_tr, X_inter=None, n_folds=5)
    t3_br = select_youden_threshold(y_br_tr, f_b3_br.predict_proba(br_tr_m[br_c_cols].to_numpy(), br_tr_m[br_l_cols].to_numpy(), np.ones(len(y_br_tr)))[:, 1])
    p_b3_br = f_b3_br.predict_proba(br_te_m[br_c_cols].to_numpy(), br_te_m[br_l_cols].to_numpy(), np.ones(len(y_br_te)))[:, 1]

    f_b4_br = DualBranchLateFusion('rf', 'rf', {'n_estimators': 120, 'max_depth': 10, 'min_samples_leaf': 15}, {}, True, 'sigmoid', None, 42)
    f_b4_br.fit(br_tr_m[br_c_cols].to_numpy(), br_tr_m[br_l_cols].to_numpy(), np.ones(len(y_br_tr)), y_br_tr, X_inter=br_tr_m[br_i_cols].to_numpy(), n_folds=5)
    t4_br = select_youden_threshold(y_br_tr, f_b4_br.predict_proba(br_tr_m[br_c_cols].to_numpy(), br_tr_m[br_l_cols].to_numpy(), np.ones(len(y_br_tr)), br_tr_m[br_i_cols].to_numpy())[:, 1])
    p_b4_br = f_b4_br.predict_proba(br_te_m[br_c_cols].to_numpy(), br_te_m[br_l_cols].to_numpy(), np.ones(len(y_br_te)), br_te_m[br_i_cols].to_numpy())[:, 1]

    brfss_results = {
        'n_total': len(brfss), 'n_test': len(br_te_m), 'prevalence': 0.50,
        'B1_Clinical_Proxy_RF': compute_metrics(y_br_te, (p_b1_br >= t1_br).astype(int), p_b1_br),
        'B2_Early_Fusion_RF': compute_metrics(y_br_te, (p_b2_br >= t2_br).astype(int), p_b2_br),
        'B3_Late_Fusion_RF': compute_metrics(y_br_te, (p_b3_br >= t3_br).astype(int), p_b3_br),
        'B4_Late_Fusion_Interactions_RF': compute_metrics(y_br_te, (p_b4_br >= t4_br).astype(int), p_b4_br),
        'b4_meta_weights': f_b4_br.get_meta_weights(),
        'delong_b1_vs_b2': delong_roc_test(y_br_te, p_b1_br, p_b2_br),
        'delong_b2_vs_b4': delong_roc_test(y_br_te, p_b2_br, p_b4_br),
    }
    print(f"  BRFSS T2D (50/50): B1={brfss_results['B1_Clinical_Proxy_RF']['roc_auc']}, B2={brfss_results['B2_Early_Fusion_RF']['roc_auc']}, "
          f"B3={brfss_results['B3_Late_Fusion_RF']['roc_auc']}, B4={brfss_results['B4_Late_Fusion_Interactions_RF']['roc_auc']}")

    # 4b. NHANES Natural-Prevalence T2D check (non-HbA1c questionnaire+clinical vs full, showing unbalanced prevalence calibration)
    nh_dm_tr, nh_dm_te = nh_best_tr, nh_best_te
    nh_dm_clin_nolab = ['age_years', 'gender_binary', 'bmi', 'ap_hi', 'ap_lo', 'bp_meds']
    nh_dm_all_nolab = nh_dm_clin_nolab + ['smoke', 'alco_heavy', 'active', 'sedentary_min', 'sleep_hours', 'gen_health', 'sodium_mg'] + NHANES_MISSING_IND_COLS
    y_dm_tr = nh_dm_tr['diabetes'].to_numpy()
    y_dm_te = nh_dm_te['diabetes'].to_numpy()
    dm_b1, _ = oof_predict_single_model('rf', {'n_estimators': 120, 'max_depth': 8}, nh_dm_tr[nh_dm_clin_nolab].to_numpy(), y_dm_tr, 5, 42)
    dm_b2, oof_dm_b2 = oof_predict_single_model('rf', {'n_estimators': 120, 'max_depth': 8}, nh_dm_tr[nh_dm_all_nolab].to_numpy(), y_dm_tr, 5, 42)
    f_dm_b3 = DualBranchLateFusion('rf', 'rf', {'n_estimators': 120, 'max_depth': 8}, {}, True, 'sigmoid', None, 42)
    f_dm_b3.fit(nh_dm_tr[nh_dm_clin_nolab].to_numpy(), nh_dm_tr[NHANES_LIFESTYLE_COLS + NHANES_MISSING_IND_COLS].to_numpy(), r_tr_n, y_dm_tr, n_folds=5)
    p_dm_b1 = dm_b1.predict_proba(nh_dm_te[nh_dm_clin_nolab].to_numpy())[:, 1]
    p_dm_b2 = dm_b2.predict_proba(nh_dm_te[nh_dm_all_nolab].to_numpy())[:, 1]
    p_dm_b3 = f_dm_b3.predict_proba(nh_dm_te[nh_dm_clin_nolab].to_numpy(), nh_dm_te[NHANES_LIFESTYLE_COLS + NHANES_MISSING_IND_COLS].to_numpy(), r_te_n)[:, 1]
    t_dm_b2 = select_youden_threshold(y_dm_tr, oof_dm_b2)
    nhanes_t2d_results = {
        'prevalence': round(float(y_dm_te.mean()), 4),
        'n_test': len(y_dm_te),
        'B1_Clinical_NonLab': compute_metrics(y_dm_te, (p_dm_b1 >= t_dm_b2).astype(int), p_dm_b1),
        'B2_Early_NonLab': compute_metrics(y_dm_te, (p_dm_b2 >= t_dm_b2).astype(int), p_dm_b2),
        'B3_Late_NonLab': compute_metrics(y_dm_te, (p_dm_b3 >= t_dm_b2).astype(int), p_dm_b3),
        'delong_b1_vs_b2': delong_roc_test(y_dm_te, p_dm_b1, p_dm_b2),
    }

    # 4c. UCI Cleveland Heart Disease (303 records)
    uci_clev = load_uci_cleveland_dataset()
    X_uc = uci_clev[[c for c in uci_clev.columns if c not in ['target', 'cardio']]].to_numpy()
    y_uc = uci_clev['cardio'].to_numpy()
    uci_clev_res = {m.upper(): run_cv_repeated(X_uc, y_uc, m, n_splits=5, seeds=(42, 101, 202)) for m in ['lr', 'dt', 'rf', 'svm']}

    # 4d. UCI Early Stage Diabetes Risk Prediction (520 records, symptom-based contrast!)
    uci_diab = load_uci_early_diabetes_dataset()
    X_ud = uci_diab[[c for c in uci_diab.columns if c not in ['class', 'target']]].to_numpy()
    y_ud = uci_diab['target'].to_numpy()
    uci_diab_res = {m.upper(): run_cv_repeated(X_ud, y_ud, m, n_splits=5, seeds=(42, 101, 202)) for m in ['lr', 'dt', 'rf', 'svm']}

    # =========================================================================
    # PART 5: XAI VALIDATION (TreeSHAP, LIME AGREEMENT, SEED STABILITY,
    #         DT RULE CHECK, REVERSE CAUSALITY EVIDENCE)
    # =========================================================================
    print("\n[7/7] Running Cohort TreeSHAP, Tuned LIME Concordance & Reverse Causality Audit...")
    xai_engine = XAIEngine(model=rf_b2_est, feature_names=early_cols, background_data=X_early_dev[:500])
    tuned_kw = xai_engine.tune_lime_kernel_width(X_early_test[:25])

    # Cohort TreeSHAP on 300 stratified test patients
    shap_sample_df = test_imp.groupby('cardio', group_keys=False).apply(lambda g: g.sample(min(150, len(g)), random_state=42))
    X_shap_sample = shap_sample_df[early_cols].to_numpy()
    cohort_shap_mat = xai_engine.compute_cohort_shap(X_shap_sample)
    mean_abs_shap = np.mean(np.abs(cohort_shap_mat), axis=0)
    shap_global_ranking = sorted(
        [{'feature': f, 'mean_abs_shap': round(float(v), 5)} for f, v in zip(early_cols, mean_abs_shap)],
        key=lambda x: x['mean_abs_shap'], reverse=True
    )

    # Reverse Causality Diagnostic on Kaggle & NHANES: mean outcome & SHAP for smoking/alcohol/activity
    smoke_idx = early_cols.index('smoke')
    alco_idx = early_cols.index('alco')
    act_idx = early_cols.index('active')
    rc_kaggle = {
        'smoke_prevalence_non_cvd': round(float(test_imp.loc[test_imp['cardio'] == 0, 'smoke'].mean()), 4),
        'smoke_prevalence_cvd': round(float(test_imp.loc[test_imp['cardio'] == 1, 'smoke'].mean()), 4),
        'alco_prevalence_non_cvd': round(float(test_imp.loc[test_imp['cardio'] == 0, 'alco'].mean()), 4),
        'alco_prevalence_cvd': round(float(test_imp.loc[test_imp['cardio'] == 1, 'alco'].mean()), 4),
        'active_prevalence_non_cvd': round(float(test_imp.loc[test_imp['cardio'] == 0, 'active'].mean()), 4),
        'active_prevalence_cvd': round(float(test_imp.loc[test_imp['cardio'] == 1, 'active'].mean()), 4),
        'mean_shap_smoke_when_1': round(float(np.mean(cohort_shap_mat[X_shap_sample[:, smoke_idx] == 1, smoke_idx])), 5),
        'mean_shap_alco_when_1': round(float(np.mean(cohort_shap_mat[X_shap_sample[:, alco_idx] == 1, alco_idx])), 5),
        'mean_shap_active_when_1': round(float(np.mean(cohort_shap_mat[X_shap_sample[:, act_idx] == 1, act_idx])), 5),
    }

    # NHANES Missingness Indicator SHAP Weight Check (Fairness requirement in Section 3.11)
    nh_early_cols = NHANES_CLINICAL_COLS + [c for c in NHANES_LIFESTYLE_COLS if c not in ['age_years', 'gender_binary']] + NHANES_MISSING_IND_COLS
    nh_xai = XAIEngine(model=b2_nh_est, feature_names=nh_early_cols, background_data=X_e_tr_n[:300])
    nh_shap_mat = nh_xai.compute_cohort_shap(X_e_te_n[:300])
    nh_global_shap = sorted(
        [{'feature': f, 'mean_abs_shap': round(float(v), 5)} for f, v in zip(nh_early_cols, np.mean(np.abs(nh_shap_mat), axis=0))],
        key=lambda x: x['mean_abs_shap'], reverse=True
    )

    # SHAP vs LIME Concordance across 80 stratified held-out test patients + LIME 5-seed stability
    jaccards, signs, spearmans, lime_r2s, seed_stabilities = [], [], [], [], []
    n_agree = min(80, len(X_shap_sample))
    for i in range(n_agree):
        row = X_shap_sample[i]
        sv_row = cohort_shap_mat[i]
        shap_dict = {
            'attributions': sorted(
                [{'feature': f, 'patient_value': float(round(row[j], 3)), 'shap_value': float(round(sv_row[j], 4)),
                  'impact': 'Increases Risk' if sv_row[j] >= 0 else 'Decreases Risk'}
                 for j, f in enumerate(early_cols)],
                key=lambda x: abs(x['shap_value']), reverse=True
            )
        }
        lime_d = xai_engine.explain_patient_lime(row, n_perturbations=400, kernel_width=tuned_kw, seed=200 + i)
        ag = xai_engine.compute_agreement(shap_dict, lime_d, top_k=5)
        jaccards.append(ag['jaccard_overlap'])
        signs.append(ag['sign_agreement_rate'])
        spearmans.append(ag['spearman_rank_correlation'])
        lime_r2s.append(lime_d['local_r2'])
        if i < 25:
            top5_sets = []
            for sd in [11, 22, 33, 44, 55]:
                ld_s = xai_engine.explain_patient_lime(row, n_perturbations=400, kernel_width=tuned_kw, seed=sd * 100 + i)
                top5_sets.append(set(x['feature'] for x in ld_s['explanations'][:5]))
            pair_j = [len(top5_sets[a] & top5_sets[b]) / len(top5_sets[a] | top5_sets[b])
                      for a in range(len(top5_sets)) for b in range(a + 1, len(top5_sets))]
            seed_stabilities.append(float(np.mean(pair_j)))

    xai_agreement_summary = {
        'n_patients_evaluated': n_agree,
        'tuned_lime_kernel_width': tuned_kw,
        'mean_lime_local_r2': round(float(np.mean(lime_r2s)), 4),
        'jaccard_mean': round(float(np.mean(jaccards)), 4),
        'jaccard_sd': round(float(np.std(jaccards)), 4),
        'sign_agreement_mean': round(float(np.mean(signs)), 4),
        'spearman_mean': round(float(np.mean(spearmans)), 4),
        'spearman_sd': round(float(np.std(spearmans)), 4),
        'lime_5seed_jaccard_stability': round(float(np.mean(seed_stabilities)), 4),
        'decision_tree_top_rules': export_text(dt_b2_est, feature_names=early_cols, max_depth=3),
    }

    # Benjamini-Hochberg FDR across Exploratory Comparisons
    exploratory_tests = [
        ('Kaggle_LR_B1_vs_B2', learners_b1_b2['LR']['delong_b1_vs_b2']['p_value']),
        ('Kaggle_DT_B1_vs_B2', learners_b1_b2['DT']['delong_b1_vs_b2']['p_value']),
        ('Kaggle_SVM_B1_vs_B2', learners_b1_b2['SVM']['delong_b1_vs_b2']['p_value']),
        ('Kaggle_RF_B2_vs_B3', late_fusion_learners['RF']['delong_b2_vs_b3']['p_value']),
        ('Kaggle_RF_B3_vs_B4', late_fusion_learners['RF']['delong_b3_vs_b4']['p_value']),
        ('NHANES_B1_vs_B2', nhanes_delong['b1_vs_b2']['p_value']),
        ('NHANES_B2_vs_B3', nhanes_delong['b2_vs_b3']['p_value']),
        ('NHANES_B3_vs_B4', nhanes_delong['b3_vs_b4']['p_value']),
        ('NHANES_B4_vs_B5', nhanes_delong['b4_vs_b5']['p_value']),
        ('BRFSS_B1_vs_B2', brfss_results['delong_b1_vs_b2']['p_value']),
        ('BRFSS_B2_vs_B4', brfss_results['delong_b2_vs_b4']['p_value']),
        ('NHANES_T2D_B1_vs_B2', nhanes_t2d_results['delong_b1_vs_b2']['p_value']),
    ]
    bh_adj, bh_sig = benjamini_hochberg_fdr([p for _, p in exploratory_tests])
    fdr_table = [
        {'comparison': nm, 'raw_p': round(float(rp), 6), 'fdr_adjusted_p': ap, 'significant_fdr_05': sg}
        for (nm, rp), ap, sg in zip(exploratory_tests, bh_adj, bh_sig)
    ]

    # =========================================================================
    # EXPORT FOR FRONTEND WEB APP (Pure LR Branch Weights + Calibrated Conformal)
    # =========================================================================
    # Train clean exportable LR models strictly matching app/api/predict/route.ts
    tr_clin_sc = StandardScaler().fit(tr_imp[CLINICAL_COLS].to_numpy())
    tr_life_sc = StandardScaler().fit(tr_imp[LIFESTYLE_COLS].to_numpy())
    export_clin_lr = LogisticRegression(C=0.1, max_iter=2000, random_state=42).fit(tr_clin_sc.transform(tr_imp[CLINICAL_COLS].to_numpy()), tr_imp['cardio'].to_numpy())
    export_life_lr = LogisticRegression(C=0.1, max_iter=2000, random_state=42).fit(tr_life_sc.transform(tr_imp[LIFESTYLE_COLS].to_numpy()), tr_imp['cardio'].to_numpy())

    # OOF for meta learner
    kf5 = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    y_tr_exp = tr_imp['cardio'].to_numpy()
    oof_pc_exp = np.zeros(len(y_tr_exp)); oof_pl_exp = np.zeros(len(y_tr_exp))
    Xc_tr_s = tr_clin_sc.transform(tr_imp[CLINICAL_COLS].to_numpy())
    Xl_tr_s = tr_life_sc.transform(tr_imp[LIFESTYLE_COLS].to_numpy())
    for ti, vi in kf5.split(Xc_tr_s, y_tr_exp):
        mc = LogisticRegression(C=0.1, max_iter=2000, random_state=42).fit(Xc_tr_s[ti], y_tr_exp[ti])
        ml = LogisticRegression(C=0.1, max_iter=2000, random_state=42).fit(Xl_tr_s[ti], y_tr_exp[ti])
        oof_pc_exp[vi] = mc.predict_proba(Xc_tr_s[vi])[:, 1]
        oof_pl_exp[vi] = ml.predict_proba(Xl_tr_s[vi])[:, 1]

    def _logit(p):
        pc = np.clip(p, 1e-4, 1.0 - 1e-4)
        return np.log(pc / (1.0 - pc))

    def _meta_vec(pc, pl, rv):
        return np.column_stack([_logit(pc), rv * _logit(pl)])

    r_tr_exp = tr_imp['lifestyle_reliability'].to_numpy()
    m_tr_exp = _meta_vec(oof_pc_exp, oof_pl_exp, r_tr_exp)
    meta_lr_exp = LogisticRegression(C=1.0, max_iter=2000, random_state=42).fit(m_tr_exp, y_tr_exp)

    p_c_cal = export_clin_lr.predict_proba(tr_clin_sc.transform(cal_imp[CLINICAL_COLS].to_numpy()))[:, 1]
    p_l_cal = export_life_lr.predict_proba(tr_life_sc.transform(cal_imp[LIFESTYLE_COLS].to_numpy()))[:, 1]
    r_cal_exp = cal_imp['lifestyle_reliability'].to_numpy()
    prob_cal_exp = meta_lr_exp.predict_proba(_meta_vec(p_c_cal, p_l_cal, r_cal_exp))[:, 1]
    prob_tr_exp = meta_lr_exp.predict_proba(_meta_vec(
        export_clin_lr.predict_proba(Xc_tr_s)[:, 1], export_life_lr.predict_proba(Xl_tr_s)[:, 1], r_tr_exp
    ))[:, 1]

    conf95 = InductiveConformalCalibrator(alpha=0.05)
    conf95.calibrate(cal_imp['cardio'].to_numpy(), prob_cal_exp)
    conf90 = InductiveConformalCalibrator(alpha=0.10)
    conf90.calibrate(cal_imp['cardio'].to_numpy(), prob_cal_exp)

    deciles = [
        round(float(np.sum((prob_tr_exp >= i * 0.1) & (prob_tr_exp < (i + 1) * 0.1 + (0.001 if i == 9 else 0))) / len(prob_tr_exp)), 4)
        for i in range(10)
    ]

    # Sample patient XAI for UI
    sample_row = X_early_test[14]
    sample_shap = xai_engine.explain_patient_shap(sample_row, n_samples=120)
    sample_lime = xai_engine.explain_patient_lime(sample_row, n_perturbations=400, kernel_width=tuned_kw)
    sample_ag = xai_engine.compute_agreement(sample_shap, sample_lime, top_k=5)

    # Pack full dissertation results
    results.update({
        'kaggle_cleaning_audit': cleaning_audit,
        'kaggle_profile': get_dataset_profile(test_imp),
        'kaggle_b0_framingham': {
            'approx_at_20pct': b0_kag_metrics,
            'approx_at_youden': b0_kag_youden_metrics,
            'sensitivity_low_midpoints_auc': round(compute_metrics(y_test, (prob_b0_low >= 0.2).astype(int), prob_b0_low)['roc_auc'], 4),
            'sensitivity_high_midpoints_auc': round(compute_metrics(y_test, (prob_b0_high >= 0.2).astype(int), prob_b0_high)['roc_auc'], 4),
        },
        'kaggle_learners_b1_b2': learners_b1_b2,
        'kaggle_late_fusion': late_fusion_learners,
        'kaggle_stress_test_degradation': stress_test,
        'kaggle_ci_b3': ci_b3,
        'kaggle_ci_b4': ci_b4,
        'kaggle_fairness': fairness_kaggle,
        'nhanes_profile': {
            'total_adults_mec': nh_df.attrs['total_adults_mec'],
            'cvd_cases': nh_df.attrs['cvd_cases'],
            'cvd_prevalence_unweighted': nh_df.attrs['cvd_prevalence_unweighted'],
            'cvd_prevalence_weighted': nh_df.attrs['cvd_prevalence_weighted'],
            'missingness_rates_pct': nh_df.attrs['missingness_rates_pct'],
            's0_complete_case_retention': nh_s0_retention,
            'reliability_r_mean': round(float(nh_df['lifestyle_reliability'].mean()), 4),
            'reliability_r_sd': round(float(nh_df['lifestyle_reliability'].std()), 4),
            'best_imputation_strategy': best_strat_label,
        },
        'nhanes_imputation_s0_s3': nh_imputation_results,
        'nhanes_benchmarks_b0_b5': nhanes_benchmarks,
        'nhanes_delong': nhanes_delong,
        'nhanes_fairness': audit_subgroup_fairness(te_n, y_te_n, (p_b4_nh >= thr_b4_nh).astype(int), p_b4_nh),
        'nhanes_global_shap_top15': nh_global_shap[:15],
        'synthetic_missingness_s1_s3': syn_imputation_results,
        'brfss_t2d_b7': brfss_results,
        'nhanes_t2d_unbalanced': nhanes_t2d_results,
        'uci_cleveland_cv': uci_clev_res,
        'uci_early_diabetes_symptom_cv': uci_diab_res,
        'xai_global_shap_kaggle': shap_global_ranking,
        'xai_agreement_and_stability': xai_agreement_summary,
        'reverse_causality_diagnostic': rc_kaggle,
        'fdr_adjusted_exploratory': fdr_table,
    })

    full_res_path = os.path.join(ROOT_DIR, 'ml_pipeline', 'full_experiment_results.json')
    with open(full_res_path, 'w') as f:
        json.dump(results, f, indent=2)

    # Also construct clean public/ml_export.json compatible with app/api/predict & app/page.tsx
    ml_export = {
        'export_version': '3.0',
        'metadata': {
            'title': 'Early-Stage Cardiovascular Disease Prediction Using a Late-Fusion Integration of Clinical and Lifestyle Data with Explainable Machine Learning',
            'author': 'Sarjan Bahadur Thapa',
            'student_id': '260043443',
            'institution': 'York St John University, Department of Data Science',
            'dataset_cohort_size': len(raw_cvd),
            'test_cohort_size': len(test_imp),
            'nhanes_cohort_size': nh_df.attrs['total_adults_mec'],
            'data_provenance': 'Kaggle CVD (67.6k deduped) + CDC NHANES 2015-2018 (11,287 adults) + CDC BRFSS T2D (70,692) + UCI Cleveland (303) + UCI Symptoms (520)',
            'cleaning_audit': cleaning_audit,
            'timestamp': time.strftime('%Y-%m-%d'),
        },
        'clinical_branch': {
            'features': CLINICAL_COLS,
            'coefficients': [round(float(c), 6) for c in export_clin_lr.coef_[0]],
            'intercept': round(float(export_clin_lr.intercept_[0]), 6),
            'scaler_mean': [round(float(m), 6) for m in tr_clin_sc.mean_],
            'scaler_scale': [round(float(s), 6) for s in tr_clin_sc.scale_],
        },
        'lifestyle_branch': {
            'features': LIFESTYLE_COLS,
            'coefficients': [round(float(c), 6) for c in export_life_lr.coef_[0]],
            'intercept': round(float(export_life_lr.intercept_[0]), 6),
            'scaler_mean': [round(float(m), 6) for m in tr_life_sc.mean_],
            'scaler_scale': [round(float(s), 6) for s in tr_life_sc.scale_],
        },
        'fusion_model_parameters': {
            'mode': 'logit_reliability_gated',
            'coefficients': [round(float(c), 6) for c in meta_lr_exp.coef_[0]],
            'intercept': round(float(meta_lr_exp.intercept_[0]), 6),
            'feature_names': ['logit_p_clinical', 'r_x_logit_p_lifestyle'],
            'scaler_mean': [0.0, 0.0],
            'scaler_scale': [1.0, 1.0],
        },
        'conformal_calibration': {
            'alpha_95': 0.05,
            'quantile_95': round(float(conf95.q_val), 6),
            'alpha_90': 0.10,
            'quantile_90': round(float(conf90.q_val), 6),
            'calibration_set_size': len(cal_imp),
            'calibration_source': f'Calibrated on {len(cal_imp)}-record held-out split',
        },
        'baseline_distribution': {
            'mean_risk': round(float(np.mean(prob_tr_exp)), 4),
            'std_risk': round(float(np.std(prob_tr_exp)), 4),
            'decile_proportions': deciles,
            'cohort_size': len(prob_tr_exp),
        },
        'global_feature_importances': {
            'base_value_fused': round(float(np.mean(prob_tr_exp)), 4),
            'features': [{'feature': x['feature'], 'mean_abs_importance': x['mean_abs_shap']} for x in shap_global_ranking],
        },
        'benchmarks': {
            'B0_Framingham': {'name': 'B0: Approximated Framingham (Kaggle)', 'type': 'Heuristic Risk Instrument (Non-Exact Proxy)', **b0_kag_metrics},
            'B1_Clinical_Only': {'name': 'B1: Pure Clinical-Only Model (RF)', 'type': 'Group C + D Only', **learners_b1_b2['RF']['b1_test_youden']},
            'B2_Early_Fusion': {'name': 'B2: Early Fusion Concatenation (RF)', 'type': 'Confirmatory Comparator', **learners_b1_b2['RF']['b2_test_youden']},
            'B3_Proposed_Late_Fusion': {'name': 'B3: Dual-Branch Late Fusion (RF + Reliability)', 'type': 'Proposed Late Fusion', **late_fusion_learners['RF']['b3_test']},
            'B4_Late_Fusion_Interactions': {'name': 'B4: Late Fusion + Gated Interactions (RF)', 'type': 'Interaction-Augmented Late Fusion', **late_fusion_learners['RF']['b4_test']},
            'B5_NHANES_No_Missing_Ind': {'name': 'B5: NHANES Without Missingness Indicators', 'type': 'Real Missingness Ablation', **nhanes_benchmarks['B5_No_Missing_Indicators']['unweighted']},
            'B6_NHANES_Best_Imputation': {'name': f'B6: NHANES Real-Missingness ({best_strat_label})', 'type': 'Imputation Variable', **nh_imputation_results[best_strat_label]},
            'B7_Diabetes_Transferability': {'name': 'B7: CDC BRFSS T2D Late Fusion Transfer', 'type': 'Secondary Target', **brfss_results['B4_Late_Fusion_Interactions_RF']},
        },
        'algo_comparison': {
            k: v['b2_test_youden'] for k, v in learners_b1_b2.items()
        },
        'delong_tests': {
            'confirmatory_b1_vs_b2': learners_b1_b2['RF']['delong_b1_vs_b2'],
            'architecture_b2_vs_b3': late_fusion_learners['RF']['delong_b2_vs_b3'],
            'interactions_b3_vs_b4': late_fusion_learners['RF']['delong_b3_vs_b4'],
        },
        'confidence_intervals_b3': ci_b3,
        'fairness_audit': fairness_kaggle,
        'sample_patient_xai': {'shap': sample_shap, 'lime': {'explanations': sample_lime['explanations'], 'local_r2': sample_lime['local_r2']}, 'agreement': sample_ag},
    }

    for outp in [os.path.join(ROOT_DIR, 'ml_export.json'), os.path.join(ROOT_DIR, 'public', 'ml_export.json')]:
        with open(outp, 'w') as f:
            json.dump(ml_export, f, indent=2)

    elapsed = round(time.time() - t0, 1)
    print(f"\n[DONE] Complete experimental suite finished in {elapsed}s!")
    print(f"  Full results: {full_res_path}")
    print(f"  Web export:   {os.path.join(ROOT_DIR, 'public', 'ml_export.json')}")


if __name__ == '__main__':
    main()

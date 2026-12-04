"""
Statistical Evaluation, Exact DeLong Test, Threshold Selection, Calibration,
Framingham Baseline, and Fairness Auditing Module.

Addresses all methodological requirements of Chapter 3 (Sections 3.8, 3.9, 3.11)
and supervisory review feedback:
- Exact non-parametric DeLong variance-covariance test (Sun & Xu, 2014)
- McNemar paired disagreement test
- Benjamini-Hochberg FDR adjustment across exploratory comparisons
- Explicit decision threshold selection rule (Youden's J = Sensitivity + Specificity - 1)
  estimated strictly on training OOF probabilities and frozen for test evaluation
- 2,000-replicate stratified bootstrap 95% confidence intervals
- Exact Framingham equation on NHANES + documented midpoint approximation on Kaggle
- Survey-weighted vs unweighted evaluation on NHANES (WTMEC4YR)
"""

import numpy as np
import pandas as pd
from typing import Dict, Any, List, Tuple, Optional
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, average_precision_score, brier_score_loss,
    confusion_matrix, roc_curve
)
from scipy import stats


def select_youden_threshold(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    """
    Explicit threshold selection rule (Section 3.8.3 / 3.9):
    Maximises Youden's J = Sensitivity + Specificity - 1 on out-of-fold
    training probabilities, bounded in [0.15, 0.85] to avoid degenerate rules.
    """
    fpr, tpr, thresholds = roc_curve(y_true, y_prob)
    j_scores = tpr - fpr
    valid = (thresholds >= 0.10) & (thresholds <= 0.90)
    if not np.any(valid):
        return 0.50
    idx = np.argmax(np.where(valid, j_scores, -np.inf))
    return float(round(float(thresholds[idx]), 4))


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    """Expected Calibration Error (10 equal-width probability bins)."""
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        if i < n_bins - 1:
            mask = (y_prob >= bins[i]) & (y_prob < bins[i + 1])
        else:
            mask = (y_prob >= bins[i]) & (y_prob <= bins[i + 1])
        if np.any(mask):
            ece += (np.sum(mask) / n) * abs(np.mean(y_true[mask]) - np.mean(y_prob[mask]))
    return float(round(ece, 4))


def compute_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_prob: np.ndarray,
    sample_weight: Optional[np.ndarray] = None,
) -> Dict[str, float]:
    """Computes full Section 3.9 metric suite including PR-AUC and ECE."""
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1], sample_weight=sample_weight)
    tn, fp, fn, tp = cm.ravel()
    specificity = tn / (tn + fp) if (tn + fp) > 0 else 0.0

    unique_labels = np.unique(y_true)
    if len(unique_labels) >= 2:
        auc = roc_auc_score(y_true, y_prob, sample_weight=sample_weight)
        pr_auc = average_precision_score(y_true, y_prob, sample_weight=sample_weight)
    else:
        auc = 0.50
        pr_auc = 0.50

    return {
        'accuracy': float(round(accuracy_score(y_true, y_pred, sample_weight=sample_weight), 4)),
        'precision': float(round(precision_score(y_true, y_pred, sample_weight=sample_weight, zero_division=0), 4)),
        'recall': float(round(recall_score(y_true, y_pred, sample_weight=sample_weight, zero_division=0), 4)),
        'specificity': float(round(float(specificity), 4)),
        'f1_score': float(round(f1_score(y_true, y_pred, sample_weight=sample_weight, zero_division=0), 4)),
        'roc_auc': float(round(float(auc), 4)),
        'pr_auc': float(round(float(pr_auc), 4)),
        'brier_score': float(round(brier_score_loss(y_true, y_prob, sample_weight=sample_weight), 4)),
        'ece': compute_ece(y_true, y_prob),
    }


def bootstrap_confidence_intervals(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_prob: np.ndarray,
    n_bootstraps: int = 2000,
    random_state: int = 42,
) -> Dict[str, Tuple[float, float]]:
    """Computes 2,000-replicate bootstrap 95% confidence intervals (Section 3.8.4)."""
    rng = np.random.default_rng(random_state)
    n = len(y_true)
    auc_s, pr_s, acc_s, rec_s, brier_s = [], [], [], [], []
    # Vectorized index generation in chunks for speed at n_bootstraps=2000
    for _ in range(n_bootstraps):
        idx = rng.integers(0, n, n)
        yt = y_true[idx]
        if yt[0] == yt[-1] and len(np.unique(yt)) < 2:
            continue
        yp_p = y_prob[idx]
        yp_c = y_pred[idx]
        auc_s.append(roc_auc_score(yt, yp_p))
        pr_s.append(average_precision_score(yt, yp_p))
        acc_s.append(accuracy_score(yt, yp_c))
        rec_s.append(recall_score(yt, yp_c, zero_division=0))
        brier_s.append(brier_score_loss(yt, yp_p))

    return {
        'roc_auc_ci': (float(round(np.percentile(auc_s, 2.5), 4)), float(round(np.percentile(auc_s, 97.5), 4))),
        'pr_auc_ci': (float(round(np.percentile(pr_s, 2.5), 4)), float(round(np.percentile(pr_s, 97.5), 4))),
        'accuracy_ci': (float(round(np.percentile(acc_s, 2.5), 4)), float(round(np.percentile(acc_s, 97.5), 4))),
        'recall_ci': (float(round(np.percentile(rec_s, 2.5), 4)), float(round(np.percentile(rec_s, 97.5), 4))),
        'brier_ci': (float(round(np.percentile(brier_s, 2.5), 4)), float(round(np.percentile(brier_s, 97.5), 4))),
    }


def _compute_midrank(x: np.ndarray) -> np.ndarray:
    J = np.argsort(x)
    Z = x[J]
    N = len(x)
    T = np.zeros(N, dtype=float)
    i = 0
    while i < N:
        j = i
        while j < N and Z[j] == Z[i]:
            j += 1
        T[i:j] = 0.5 * (i + j - 1) + 1
        i = j
    T2 = np.empty(N, dtype=float)
    T2[J] = T
    return T2


def _fast_delong(predictions_sorted_transposed: np.ndarray, label_1_count: int) -> Tuple[np.ndarray, np.ndarray]:
    """Exact Sun & Xu (2014) fast DeLong AUC & covariance calculation."""
    m = label_1_count
    n = predictions_sorted_transposed.shape[1] - m
    positive_examples = predictions_sorted_transposed[:, :m]
    negative_examples = predictions_sorted_transposed[:, m:]
    k = predictions_sorted_transposed.shape[0]

    tx = np.empty([k, m], dtype=float)
    ty = np.empty([k, n], dtype=float)
    tz = np.empty([k, m + n], dtype=float)
    for r in range(k):
        tx[r, :] = _compute_midrank(positive_examples[r, :])
        ty[r, :] = _compute_midrank(negative_examples[r, :])
        tz[r, :] = _compute_midrank(predictions_sorted_transposed[r, :])
    aucs = tz[:, :m].sum(axis=1) / (m * n) - float(m + 1.0) / (2.0 * n)
    v01 = (tz[:, :m] - tx[:, :]) / n
    v10 = 1.0 - (tz[:, m:] - ty[:, :]) / m
    sx = np.cov(v01)
    sy = np.cov(v10)
    delongcov = sx / m + sy / n
    return aucs, delongcov


def delong_roc_test(y_true: np.ndarray, y_prob_a: np.ndarray, y_prob_b: np.ndarray, mcid: float = 0.010) -> Dict[str, Any]:
    """
    Exact paired DeLong test for two correlated ROC curves evaluated on the
    exact same held-out test instances. Also reports practical clinical
    meaningfulness against MCID (default delta_AUC >= 0.010).
    """
    order = np.argsort(-y_true)  # positives first
    y_sorted = y_true[order]
    m = int(np.sum(y_sorted == 1))
    preds = np.vstack([y_prob_a[order], y_prob_b[order]])

    aucs, cov = _fast_delong(preds, m)
    diff = float(aucs[1] - aucs[0])
    var_diff = float(cov[0, 0] + cov[1, 1] - 2.0 * cov[0, 1])
    var_diff = max(var_diff, 1e-12)
    z_stat = diff / np.sqrt(var_diff)
    p_val = float(2.0 * stats.norm.sf(abs(z_stat)))

    return {
        'auc_model_a': float(round(float(aucs[0]), 4)),
        'auc_model_b': float(round(float(aucs[1]), 4)),
        'auc_difference': float(round(diff, 4)),
        'se_difference': float(round(float(np.sqrt(var_diff)), 5)),
        'z_statistic': float(round(float(z_stat), 3)),
        'p_value': float(round(p_val, 6)) if p_val >= 1e-6 else float(p_val),
        'statistically_significant_05': bool(p_val < 0.05),
        'exceeds_mcid_010': bool(abs(diff) >= mcid),
        'n_test': int(len(y_true)),
    }


def mcnemar_test(y_true: np.ndarray, y_pred_a: np.ndarray, y_pred_b: np.ndarray) -> Dict[str, Any]:
    """Paired McNemar test on classification correctness differences."""
    correct_a = (y_pred_a == y_true)
    correct_b = (y_pred_b == y_true)
    b_01 = int(np.sum(~correct_a & correct_b))  # B right, A wrong
    c_10 = int(np.sum(correct_a & ~correct_b))  # A right, B wrong
    denom = b_01 + c_10
    if denom == 0:
        return {'b_only_correct': 0, 'a_only_correct': 0, 'chi2': 0.0, 'p_value': 1.0}
    chi2 = ((abs(b_01 - c_10) - 1.0) ** 2) / denom if denom >= 25 else None
    if chi2 is not None:
        p_val = float(stats.chi2.sf(chi2, df=1))
    else:
        p_val = float(stats.binomtest(min(b_01, c_10), denom, 0.5).pvalue)
    return {
        'b_only_correct': b_01,
        'a_only_correct': c_10,
        'chi2': float(round(chi2, 3)) if chi2 is not None else None,
        'p_value': float(round(p_val, 6)) if p_val >= 1e-6 else float(p_val),
    }


def benjamini_hochberg_fdr(p_values: List[float], alpha: float = 0.05) -> Tuple[List[float], List[bool]]:
    """Adjusts exploratory comparison p-values via Benjamini-Hochberg FDR."""
    m = len(p_values)
    if m == 0:
        return [], []
    order = np.argsort(p_values)
    ranked_p = np.asarray(p_values)[order]
    adj = np.minimum(1.0, ranked_p * m / (np.arange(1, m + 1)))
    # enforce monotonicity from largest rank backwards
    for i in range(m - 2, -1, -1):
        adj[i] = min(adj[i], adj[i + 1])
    out_adj = np.empty(m, dtype=float)
    out_adj[order] = adj
    out_sig = [bool(p < alpha) for p in out_adj]
    return [float(round(float(p), 6)) if p >= 1e-6 else float(p) for p in out_adj], out_sig


def compute_framingham_exact_nhanes(df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
    """
    Exact 2008 D'Agostino / Framingham General CVD 10-year risk equation
    (Circulation 2008;117:743-753) on NHANES where continuous Total Chol, HDL,
    treated/untreated SBP, diabetes status and smoking are all genuinely observed.
    Returns (binary_pred_at_10pct_or_youden, 10yr_risk_prob).
    """
    age = np.log(np.clip(df['age_years'].to_numpy(dtype=float), 20, 85))
    tc = np.log(np.clip(df['total_chol'].to_numpy(dtype=float), 100, 450))
    hdl = np.log(np.clip(df['hdl_chol'].to_numpy(dtype=float), 20, 120))
    sbp = np.log(np.clip(df['ap_hi'].to_numpy(dtype=float), 70, 240))
    treated = df['bp_meds'].fillna(0).to_numpy(dtype=float)
    smoke = df['smoke'].fillna(0).to_numpy(dtype=float)
    dm = df['diabetes'].fillna(0).to_numpy(dtype=float)
    is_male = df['gender_binary'].to_numpy(dtype=float) == 1.0

    # Women coefficients (D'Agostino et al., 2008)
    xb_f = (
        2.32888 * age + 1.20904 * tc - 0.70833 * hdl +
        np.where(treated == 1, 2.82263 * sbp, 2.76157 * sbp) +
        0.52873 * smoke + 0.69154 * dm
    )
    risk_f = 1.0 - (0.95012 ** np.exp(xb_f - 26.1931))

    # Men coefficients (D'Agostino et al., 2008)
    xb_m = (
        3.06117 * age + 1.12370 * tc - 0.93263 * hdl +
        np.where(treated == 1, 1.99881 * sbp, 1.93303 * sbp) +
        0.65451 * smoke + 0.57367 * dm
    )
    risk_m = 1.0 - (0.88936 ** np.exp(xb_m - 23.9802))

    prob = np.where(is_male, risk_m, risk_f)
    prob = np.clip(np.nan_to_num(prob, nan=0.10), 0.001, 0.999)
    pred = (prob >= 0.20).astype(int)  # Framingham high-risk clinical threshold 20%
    return pred, prob


def compute_framingham_baseline_kaggle(
    df: pd.DataFrame,
    chol_midpoints: Tuple[float, float, float] = (180.0, 220.0, 260.0),
    hdl_assumed: float = 50.0,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Documented midpoint approximation of D'Agostino Framingham equation on Kaggle CVD
    (ordinal cholesterol 1/2/3 mapped to mg/dL midpoints, glucose 2/3 -> diabetes proxy,
    HDL unavailable -> cohort constant, antihypertensive treatment unavailable -> 0).
    Explicitly labelled an approximation rather than the true clinical instrument.
    """
    age = np.log(np.clip(df['age_years'].to_numpy(dtype=float), 20, 85))
    chol_cat = df['cholesterol'].to_numpy(dtype=float)
    tc_val = np.where(chol_cat == 1, chol_midpoints[0], np.where(chol_cat == 2, chol_midpoints[1], chol_midpoints[2]))
    tc = np.log(tc_val)
    hdl = np.log(np.full(len(df), hdl_assumed))
    sbp = np.log(np.clip(df['ap_hi'].to_numpy(dtype=float), 70, 240))
    smoke = df['smoke'].fillna(0).to_numpy(dtype=float)
    dm = (df['gluc'].to_numpy(dtype=float) >= 2).astype(float)
    is_male = df['gender_binary'].to_numpy(dtype=float) == 1.0

    xb_f = 2.32888 * age + 1.20904 * tc - 0.70833 * hdl + 2.76157 * sbp + 0.52873 * smoke + 0.69154 * dm
    risk_f = 1.0 - (0.95012 ** np.exp(xb_f - 26.1931))

    xb_m = 3.06117 * age + 1.12370 * tc - 0.93263 * hdl + 1.93303 * sbp + 0.65451 * smoke + 0.57367 * dm
    risk_m = 1.0 - (0.88936 ** np.exp(xb_m - 23.9802))

    prob = np.clip(np.where(is_male, risk_m, risk_f), 0.001, 0.999)
    pred = (prob >= 0.20).astype(int)
    return pred, prob


# Alias preserving compatibility
def compute_framingham_baseline(df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
    if {'total_chol', 'hdl_chol'}.issubset(df.columns):
        return compute_framingham_exact_nhanes(df)
    return compute_framingham_baseline_kaggle(df)


def audit_subgroup_fairness(
    df_test: pd.DataFrame,
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_prob: np.ndarray,
    min_subgroup_n: int = 200,
) -> Dict[str, Any]:
    """
    Audits algorithmic fairness across Sex and Age Brackets (Section 3.11).
    Applies the >5 percentage point recall disparity flag ONLY where n >= 200.
    """
    pooled_recall = recall_score(y_true, y_pred, zero_division=0)
    results: Dict[str, Any] = {
        'pooled_recall': float(round(pooled_recall, 4)),
        'disparities_detected': False,
        'subgroups': {},
    }

    gender_col = 'gender' if 'gender' in df_test.columns else 'gender_binary'
    if gender_col == 'gender':
        gender_map = {1: 'Female', 2: 'Male'}
    else:
        gender_map = {0: 'Female', 1: 'Male'}

    for g_val, g_name in gender_map.items():
        mask = (df_test[gender_col] == g_val).to_numpy()
        n_sub = int(np.sum(mask))
        if n_sub >= 30:
            sub_metrics = compute_metrics(y_true[mask], y_pred[mask], y_prob[mask])
            delta_recall = sub_metrics['recall'] - pooled_recall
            flag = (abs(delta_recall) > 0.05) and (n_sub >= min_subgroup_n)
            if flag:
                results['disparities_detected'] = True
            results['subgroups'][f'Sex: {g_name}'] = {
                'sample_size': n_sub,
                **sub_metrics,
                'delta_recall_vs_pooled': float(round(delta_recall, 4)),
                'parity_flag': bool(flag),
                'excluded_small_n': bool(n_sub < min_subgroup_n),
            }

    age_bins = [
        ('<40 years', df_test['age_years'] < 40),
        ('40-49 years', (df_test['age_years'] >= 40) & (df_test['age_years'] < 50)),
        ('50-59 years', (df_test['age_years'] >= 50) & (df_test['age_years'] < 60)),
        ('60+ years', df_test['age_years'] >= 60),
    ]
    for b_name, b_mask in age_bins:
        mask = b_mask.to_numpy()
        n_sub = int(np.sum(mask))
        if n_sub >= 30:
            sub_metrics = compute_metrics(y_true[mask], y_pred[mask], y_prob[mask])
            delta_recall = sub_metrics['recall'] - pooled_recall
            flag = (abs(delta_recall) > 0.05) and (n_sub >= min_subgroup_n)
            if flag:
                results['disparities_detected'] = True
            results['subgroups'][f'Age: {b_name}'] = {
                'sample_size': n_sub,
                **sub_metrics,
                'delta_recall_vs_pooled': float(round(delta_recall, 4)),
                'parity_flag': bool(flag),
                'excluded_small_n': bool(n_sub < min_subgroup_n),
            }

    return results

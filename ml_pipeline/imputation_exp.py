"""
Missingness & Imputation Experimental Module (RQ4, S0–S3).

Implements leak-free evaluation of:
  - S0: Complete-case analysis
  - S1: Mode (categorical) / Median (continuous) imputation
  - S2: KNN imputation (k in {1, 3, 5, 10})
  - S3: ReliefF-weighted KNN imputation (k in {1, 3, 5, 10}), matching
        Beretta & Santaniello (2016)

Evaluates both:
  1. Synthetic MCAR and MAR regimes (15% and 30% artificial deletion) with
     ground-truth imputation RMSE and Kolmogorov-Smirnov (KS) distributional
     fidelity distance.
  2. Real-world item non-response on NHANES 2015–2018 (comparing downstream
     model ROC-AUC, Recall, and Brier score across S0–S3).
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any
from scipy import stats
from sklearn.impute import SimpleImputer, KNNImputer
from sklearn.preprocessing import StandardScaler


def compute_relieff_weights(
    X: np.ndarray,
    y: np.ndarray,
    n_neighbors: int = 10,
    max_samples: int = 1500,
    random_state: int = 42,
) -> np.ndarray:
    """
    Computes ReliefF feature relevance weights on training data only.
    Handles missing values pairwise or after temporary median fill for distance.
    Returns strictly positive weights normalized to mean 1.0.
    """
    rng = np.random.default_rng(random_state)
    n, p = X.shape

    # Fill missing temporarily with column medians just for neighbor distance in ReliefF
    col_med = np.nanmedian(X, axis=0)
    col_med = np.where(np.isnan(col_med), 0.0, col_med)
    X_fill = np.where(np.isnan(X), col_med, X)

    # Min-max scale to [0, 1] for standard ReliefF diff
    col_min = np.min(X_fill, axis=0)
    col_max = np.max(X_fill, axis=0)
    span = np.where((col_max - col_min) > 1e-8, col_max - col_min, 1.0)
    X_norm = (X_fill - col_min) / span

    if n > max_samples:
        idx_sub = rng.choice(n, size=max_samples, replace=False)
        X_sub = X_norm[idx_sub]
        y_sub = y[idx_sub]
    else:
        X_sub = X_norm
        y_sub = y

    m = len(X_sub)
    weights = np.zeros(p, dtype=float)
    pos_idx = np.where(y_sub == 1)[0]
    neg_idx = np.where(y_sub == 0)[0]

    if len(pos_idx) < n_neighbors + 1 or len(neg_idx) < n_neighbors + 1:
        return np.ones(p, dtype=float)

    sample_eval = rng.choice(m, size=min(400, m), replace=False)
    for i in sample_eval:
        xi = X_sub[i]
        yi = y_sub[i]
        same_pool = pos_idx if yi == 1 else neg_idx
        diff_pool = neg_idx if yi == 1 else pos_idx

        d_same = np.sum(np.abs(X_sub[same_pool] - xi), axis=1)
        nearest_hits = same_pool[np.argsort(d_same)[1:n_neighbors + 1]]

        d_diff = np.sum(np.abs(X_sub[diff_pool] - xi), axis=1)
        nearest_misses = diff_pool[np.argsort(d_diff)[:n_neighbors]]

        hit_diff = np.mean(np.abs(X_sub[nearest_hits] - xi), axis=0)
        miss_diff = np.mean(np.abs(X_sub[nearest_misses] - xi), axis=0)
        weights += (miss_diff - hit_diff) / len(sample_eval)

    # Preserve relative positive ReliefF salience without flattening to a constant floor
    pos_w = np.maximum(weights, 0.0)
    max_w = float(np.max(pos_w))
    if max_w < 1e-8:
        # Fallback to variation above minimum if all features are weak
        shifted = weights - float(np.min(weights))
        if float(np.max(shifted)) < 1e-8:
            return np.ones(p, dtype=float)
        weights = shifted + 0.05 * float(np.max(shifted))
    else:
        weights = pos_w + 0.05 * max_w
    weights = weights / np.mean(weights)
    return weights


class LeakageSafeClinicalImputer:
    """
    Fits imputation strictly on training fold and transforms train/val/test folds.
    Supports strategy in {'S1_mode_median', 'S2_knn', 'S3_relieff_knn'}.
    """
    def __init__(
        self,
        strategy: str = 'S1_mode_median',
        continuous_cols: Optional[List[str]] = None,
        categorical_cols: Optional[List[str]] = None,
        k_neighbors: int = 3,
        random_state: int = 42,
    ):
        self.strategy = strategy
        self.continuous_cols = continuous_cols or []
        self.categorical_cols = categorical_cols or []
        self.k_neighbors = k_neighbors
        self.random_state = random_state

        self.scaler = StandardScaler()
        self.cont_imputer = None
        self.cat_imputer = None
        self.knn_imputer = None
        self.feature_weights = None
        self.feature_names: List[str] = []

    def fit(self, df_train: pd.DataFrame, y_train: Optional[np.ndarray] = None, cols: Optional[List[str]] = None):
        self.feature_names = cols or (self.continuous_cols + self.categorical_cols)
        X = df_train[self.feature_names].to_numpy(dtype=float)

        if self.strategy == 'S1_mode_median':
            self.cont_cols_idx = [i for i, c in enumerate(self.feature_names) if c in self.continuous_cols]
            self.cat_cols_idx = [i for i, c in enumerate(self.feature_names) if c not in self.continuous_cols]
            self.cont_medians = np.nanmedian(X[:, self.cont_cols_idx], axis=0) if self.cont_cols_idx else np.array([])
            # Mode for categorical
            cat_modes = []
            for idx in self.cat_cols_idx:
                col_vals = X[:, idx]
                valid = col_vals[~np.isnan(col_vals)]
                if len(valid) == 0:
                    cat_modes.append(0.0)
                else:
                    vals, counts = np.unique(valid, return_counts=True)
                    cat_modes.append(float(vals[np.argmax(counts)]))
            self.cat_modes = np.array(cat_modes)
            return self

        # S2 or S3: standardize on observed values, optionally weight by sqrt(ReliefF)
        means = np.nanmean(X, axis=0)
        means = np.where(np.isnan(means), 0.0, means)
        stds = np.nanstd(X, axis=0)
        stds = np.where((np.isnan(stds)) | (stds < 1e-6), 1.0, stds)
        self.means_ = means
        self.stds_ = stds
        X_scaled = (X - means) / stds

        if self.strategy == 'S3_relieff_knn' and y_train is not None:
            self.feature_weights = compute_relieff_weights(X_scaled, y_train, random_state=self.random_state)
        else:
            self.feature_weights = np.ones(len(self.feature_names), dtype=float)

        scale_factor = np.sqrt(self.feature_weights)
        X_weighted = X_scaled * scale_factor
        self.knn_imputer = KNNImputer(n_neighbors=self.k_neighbors, weights='distance')
        # Subsample fit to keep KNN fitting responsive while still representative on large cohorts
        if len(X_weighted) > 6000:
            rng = np.random.default_rng(self.random_state)
            sub_idx = rng.choice(len(X_weighted), size=6000, replace=False)
            self.knn_imputer.fit(X_weighted[sub_idx])
        else:
            self.knn_imputer.fit(X_weighted)
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        X = out[self.feature_names].to_numpy(dtype=float)

        if self.strategy == 'S1_mode_median':
            for pos, idx in enumerate(self.cont_cols_idx):
                mask = np.isnan(X[:, idx])
                X[mask, idx] = self.cont_medians[pos]
            for pos, idx in enumerate(self.cat_cols_idx):
                mask = np.isnan(X[:, idx])
                X[mask, idx] = self.cat_modes[pos]
        else:
            X_scaled = (X - self.means_) / self.stds_
            scale_factor = np.sqrt(self.feature_weights)
            X_weighted = X_scaled * scale_factor
            X_imp_weighted = self.knn_imputer.transform(X_weighted)
            X_imp_scaled = X_imp_weighted / scale_factor
            X_imp = (X_imp_scaled * self.stds_) + self.means_
            # Preserve exact observed entries, fill only NaNs, round categorical
            nan_mask = np.isnan(X)
            X = np.where(nan_mask, X_imp, X)
            for i, c in enumerate(self.feature_names):
                if c in self.categorical_cols:
                    X[:, i] = np.round(X[:, i])

        for i, c in enumerate(self.feature_names):
            out[c] = X[:, i]
        return out


def introduce_synthetic_missingness(
    df: pd.DataFrame,
    target_cols: List[str],
    rate: float = 0.15,
    mechanism: str = 'MCAR',
    driver_col: str = 'age_years',
    random_state: int = 42,
) -> Tuple[pd.DataFrame, Dict[str, np.ndarray]]:
    """
    Masks observed entries in target_cols under MCAR or MAR (conditioning on age/BMI).
    Returns masked DataFrame and exact boolean masks per column.
    """
    rng = np.random.default_rng(random_state)
    masked_df = df.copy()
    masks: Dict[str, np.ndarray] = {}
    n = len(df)

    if mechanism == 'MAR' and driver_col in df.columns:
        drv = df[driver_col].to_numpy(dtype=float)
        z = (drv - np.nanmean(drv)) / (np.nanstd(drv) + 1e-6)
        raw_p = 1.0 / (1.0 + np.exp(-0.9 * z))
        # Rescale probabilities to match exact overall missingness rate
        probs_base = np.clip(raw_p * (rate / np.mean(raw_p)), 0.02, 0.85)
    else:
        probs_base = np.full(n, rate)

    for col in target_cols:
        if col not in masked_df.columns:
            continue
        obs = ~masked_df[col].isna().to_numpy()
        draw = rng.random(n) < probs_base
        mask = obs & draw
        masked_df.loc[mask, col] = np.nan
        masks[col] = mask

    return masked_df, masks


def evaluate_imputation_fidelity(
    df_true: pd.DataFrame,
    df_imputed: pd.DataFrame,
    masks: Dict[str, np.ndarray],
) -> Dict[str, float]:
    """
    Computes normalized RMSE across masked cells and Kolmogorov-Smirnov (KS)
    distributional distance (Beretta & Santaniello, 2016) between original and
    imputed marginal distributions.
    """
    nrmse_list = []
    ks_list = []
    for col, mask in masks.items():
        if mask.sum() == 0:
            continue
        y_true_vals = df_true[col].to_numpy(dtype=float)
        y_imp_vals = df_imputed[col].to_numpy(dtype=float)
        col_std = float(np.std(y_true_vals))
        if col_std < 1e-6:
            col_std = 1.0
        rmse = float(np.sqrt(np.mean((y_true_vals[mask] - y_imp_vals[mask]) ** 2)))
        nrmse_list.append(rmse / col_std)
        ks_stat, _ = stats.ks_2samp(y_true_vals, y_imp_vals)
        ks_list.append(float(ks_stat))

    return {
        'mean_nrmse': round(float(np.mean(nrmse_list)) if nrmse_list else 0.0, 4),
        'mean_ks_distance': round(float(np.mean(ks_list)) if ks_list else 0.0, 4),
    }

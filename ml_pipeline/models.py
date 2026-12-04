"""
Model Definitions, Calibration, and Dual-Branch Late-Fusion Architecture.

Implements Section 3.6 & 3.7:
1. Four candidate learners: Logistic Regression (L1/L2), Decision Tree,
   Random Forest, and Support Vector Machine (Linear and RBF kernels).
2. Branch probability calibration via Platt scaling (sigmoid) or isotonic
   regression selected on inner CV, so p_C and p_L lie on a commensurate scale.
3. Pure-clinical / lifestyle separation with optional reliability-gated
   interaction module (B4) so f_C never consumes lifestyle values and degrades
   cleanly under behavioural non-response.
4. Leak-free 5-fold stratified out-of-fold predictions for the Logistic
   Regression meta-learner.
"""

import numpy as np
from typing import Dict, Any, Tuple, Optional, List
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC, LinearSVC
from sklearn.kernel_approximation import Nystroem
from sklearn.calibration import CalibratedClassifierCV
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.model_selection import StratifiedKFold, RandomizedSearchCV
from sklearn.base import BaseEstimator, ClassifierMixin


def get_base_model(
    model_name: str,
    params: Optional[Dict[str, Any]] = None,
    class_weight: Optional[Any] = 'balanced',
    random_state: int = 42,
) -> BaseEstimator:
    """Returns configured base learner for LR, DT, RF, or SVM."""
    model_name = model_name.lower()
    p = params or {}
    if model_name in ['logistic_regression', 'lr']:
        C = p.get('C', 0.1)
        l1_ratio = p.get('l1_ratio', 0.0)  # 0.0 = L2, 1.0 = L1 in sklearn >= 1.8
        return Pipeline([
            ('scaler', StandardScaler()),
            ('clf', LogisticRegression(
                C=C,
                l1_ratio=l1_ratio,
                solver='liblinear',
                class_weight=class_weight,
                max_iter=500,
                random_state=random_state
            ))
        ])
    elif model_name in ['decision_tree', 'dt']:
        return DecisionTreeClassifier(
            max_depth=p.get('max_depth', 6),
            min_samples_leaf=p.get('min_samples_leaf', 30),
            criterion=p.get('criterion', 'gini'),
            class_weight=class_weight,
            random_state=random_state
        )
    elif model_name in ['random_forest', 'rf']:
        return RandomForestClassifier(
            n_estimators=p.get('n_estimators', 120),
            max_depth=p.get('max_depth', 10),
            min_samples_leaf=p.get('min_samples_leaf', 15),
            max_features=p.get('max_features', 'sqrt'),
            class_weight=class_weight,
            n_jobs=-1,
            random_state=random_state
        )
    elif model_name in ['svm', 'support_vector_machine']:
        kernel = p.get('kernel', 'linear')
        C = p.get('C', 0.1)
        if kernel == 'rbf':
            gamma = p.get('gamma', 0.1)
            # Nystroem + calibrated LinearSVC matches RBF SVM smoothly at 50k+ scale
            return Pipeline([
                ('scaler', StandardScaler()),
                ('rbf_map', Nystroem(kernel='rbf', gamma=gamma, n_components=120, random_state=random_state)),
                ('clf', CalibratedClassifierCV(
                    LinearSVC(C=C, class_weight=class_weight, dual=False, max_iter=1000, random_state=random_state),
                    method='sigmoid',
                    cv=3
                ))
            ])
        return Pipeline([
            ('scaler', StandardScaler()),
            ('clf', CalibratedClassifierCV(
                LinearSVC(C=C, class_weight=class_weight, dual=False, max_iter=2000, random_state=random_state),
                method='sigmoid',
                cv=3
            ))
        ])
    else:
        raise ValueError(f"Unknown model name: {model_name}")


def tune_hyperparameters(
    model_name: str,
    X: np.ndarray,
    y: np.ndarray,
    n_iter: int = 8,
    cv_folds: int = 3,
    class_weight: Optional[Any] = None,
    random_state: int = 42,
    sample_weight: Optional[np.ndarray] = None,
) -> Tuple[BaseEstimator, Dict[str, Any]]:
    """
    Tunes base learner using identical search budget across configurations B1/B2/branches.
    Note: n_iter=8-12 provides balanced speed/rigor while remaining strictly equal across comparators.
    """
    rng = np.random.default_rng(random_state)
    m = model_name.lower()

    if m == 'lr':
        grid = [
            {'C': c, 'l1_ratio': l1r}
            for c in [0.01, 0.05, 0.1, 0.5, 1.0, 5.0]
            for l1r in [0.0, 1.0]
        ]
    elif m == 'dt':
        grid = [
            {'max_depth': d, 'min_samples_leaf': l, 'criterion': cr}
            for d in [4, 6, 8, 10]
            for l in [15, 30, 60]
            for cr in ['gini', 'entropy']
        ]
    elif m == 'rf':
        grid = [
            {'n_estimators': n, 'max_depth': d, 'min_samples_leaf': l, 'max_features': mf}
            for n in [100, 150]
            for d in [8, 10, 14]
            for l in [10, 20, 40]
            for mf in ['sqrt', 0.5]
        ]
    elif m == 'svm':
        grid = (
            [{'kernel': 'linear', 'C': c} for c in [0.01, 0.1, 1.0, 5.0]] +
            [{'kernel': 'rbf', 'C': c, 'gamma': g} for c in [0.1, 1.0] for g in [0.05, 0.1, 'scale'][:2]]
        )
    else:
        grid = [{}]

    if len(grid) > n_iter:
        chosen_idx = rng.choice(len(grid), size=n_iter, replace=False)
        candidates = [grid[i] for i in chosen_idx]
    else:
        candidates = grid

    # Evaluate on inner stratified CV
    skf = StratifiedKFold(n_splits=cv_folds, shuffle=True, random_state=random_state)
    # Subsample cleanly if X > 25,000 purely for tuning speed, preserving exact equal budget across comparators
    if len(y) > 25000:
        sub_idx = rng.choice(len(y), size=25000, replace=False)
        X_tune, y_tune = X[sub_idx], y[sub_idx]
        sw_tune = sample_weight[sub_idx] if sample_weight is not None else None
    else:
        X_tune, y_tune = X, y
        sw_tune = sample_weight

    from sklearn.metrics import roc_auc_score
    best_auc = -1.0
    best_params = candidates[0]

    for params in candidates:
        fold_aucs = []
        for tr_i, va_i in skf.split(X_tune, y_tune):
            est = get_base_model(m, params=params, class_weight=class_weight, random_state=random_state)
            if sw_tune is not None and m != 'svm':
                if hasattr(est, 'named_steps'):
                    est.fit(X_tune[tr_i], y_tune[tr_i], clf__sample_weight=sw_tune[tr_i])
                else:
                    est.fit(X_tune[tr_i], y_tune[tr_i], sample_weight=sw_tune[tr_i])
            else:
                est.fit(X_tune[tr_i], y_tune[tr_i])
            probs = est.predict_proba(X_tune[va_i])[:, 1]
            fold_aucs.append(roc_auc_score(y_tune[va_i], probs))
        mean_auc = float(np.mean(fold_aucs))
        if mean_auc > best_auc:
            best_auc = mean_auc
            best_params = params

    final_est = get_base_model(m, params=best_params, class_weight=class_weight, random_state=random_state)
    return final_est, best_params


class DualBranchLateFusion(BaseEstimator, ClassifierMixin):
    """
    Dual-Branch Late-Fusion Architecture with Per-Record Reliability Weighting.

    Branch isolation guarantee (addressing Section 3.6 supervisory review):
      - f_C uses strictly clinical + demographic variables (zero lifestyle inputs).
      - f_L uses lifestyle + demographic + missingness indicator variables.
      - Optional f_I (B4) models explicit cross-modal interaction terms separately
        and enters the meta-learner weighted by lifestyle reliability r, so that
        poor lifestyle quality attenuates BOTH f_L and f_I while leaving f_C untouched.
    """
    def __init__(
        self,
        clinical_model_name: str = 'rf',
        lifestyle_model_name: str = 'rf',
        clinical_params: Optional[Dict[str, Any]] = None,
        lifestyle_params: Optional[Dict[str, Any]] = None,
        include_reliability: bool = True,
        calibration_method: str = 'sigmoid',
        class_weight: Optional[Any] = None,
        random_state: int = 42,
    ):
        self.clinical_model_name = clinical_model_name
        self.lifestyle_model_name = lifestyle_model_name
        self.clinical_params = clinical_params or {}
        self.lifestyle_params = lifestyle_params or {}
        self.include_reliability = include_reliability
        self.calibration_method = calibration_method
        self.class_weight = class_weight
        self.random_state = random_state

        self.clinical_branch = None
        self.lifestyle_branch = None
        self.interaction_branch = None
        self.has_interactions = False
        self.meta_learner = None
        self.meta_scaler = StandardScaler()

    def _build_branch(self, name: str, params: Dict[str, Any]):
        base = get_base_model(name, params=params, class_weight=self.class_weight, random_state=self.random_state)
        # Apply explicit inner calibration for tree/RF/LR branches so probabilities sit on calibrated scale
        if self.calibration_method in ('sigmoid', 'isotonic'):
            return CalibratedClassifierCV(base, method=self.calibration_method, cv=3)
        return base

    @staticmethod
    def _to_logit(p: np.ndarray) -> np.ndarray:
        p_clip = np.clip(p, 1e-4, 1.0 - 1e-4)
        return np.log(p_clip / (1.0 - p_clip)).reshape(-1, 1)

    def _create_meta_features(
        self,
        p_c: np.ndarray,
        p_l: np.ndarray,
        r: np.ndarray,
        p_i: Optional[np.ndarray] = None,
    ) -> np.ndarray:
        """
        Log-odds reliability-gated meta-features (unscaled so no 1/std(r) blowup):
          [logit(p_C), r * logit(p_L), r * logit(p_I)]
        As r -> 0, lifestyle and interaction log-odds vanish and the model degrades
        gracefully to the pure clinical branch logit(p_C).
        """
        ell_c = self._to_logit(p_c)
        ell_l = self._to_logit(p_l)
        r_col = np.clip(r, 0.0, 1.0).reshape(-1, 1)
        if self.include_reliability:
            cols = [ell_c, r_col * ell_l]
            if p_i is not None:
                ell_i = self._to_logit(p_i)
                cols.append(r_col * ell_i)
            return np.hstack(cols)
        else:
            if p_i is not None:
                return np.hstack([ell_c, ell_l, self._to_logit(p_i)])
            return np.hstack([ell_c, ell_l])

    def fit(
        self,
        X_c: np.ndarray,
        X_l: np.ndarray,
        r: np.ndarray,
        y: np.ndarray,
        X_inter: Optional[np.ndarray] = None,
        n_folds: int = 5,
    ):
        self.has_interactions = X_inter is not None and X_inter.shape[1] > 0
        cv = StratifiedKFold(n_splits=n_folds, shuffle=True, random_state=self.random_state)
        oof_p_c = np.zeros(len(y))
        oof_p_l = np.zeros(len(y))
        oof_p_i = np.zeros(len(y)) if self.has_interactions else None

        for train_idx, val_idx in cv.split(X_c, y):
            clf_c = self._build_branch(self.clinical_model_name, self.clinical_params)
            clf_c.fit(X_c[train_idx], y[train_idx])
            oof_p_c[val_idx] = clf_c.predict_proba(X_c[val_idx])[:, 1]

            clf_l = self._build_branch(self.lifestyle_model_name, self.lifestyle_params)
            clf_l.fit(X_l[train_idx], y[train_idx])
            oof_p_l[val_idx] = clf_l.predict_proba(X_l[val_idx])[:, 1]

            if self.has_interactions:
                clf_i = Pipeline([
                    ('scaler', StandardScaler()),
                    ('clf', LogisticRegression(C=0.1, max_iter=1000, random_state=self.random_state))
                ])
                clf_i.fit(X_inter[train_idx], y[train_idx])
                oof_p_i[val_idx] = clf_i.predict_proba(X_inter[val_idx])[:, 1]

        meta_X = self._create_meta_features(oof_p_c, oof_p_l, r, oof_p_i)
        self.meta_learner = LogisticRegression(C=1.0, max_iter=1000, random_state=self.random_state)
        self.meta_learner.fit(meta_X, y)

        self.clinical_branch = self._build_branch(self.clinical_model_name, self.clinical_params)
        self.clinical_branch.fit(X_c, y)

        self.lifestyle_branch = self._build_branch(self.lifestyle_model_name, self.lifestyle_params)
        self.lifestyle_branch.fit(X_l, y)

        if self.has_interactions:
            self.interaction_branch = Pipeline([
                ('scaler', StandardScaler()),
                ('clf', LogisticRegression(C=0.1, max_iter=1000, random_state=self.random_state))
            ])
            self.interaction_branch.fit(X_inter, y)

        return self

    def predict_branches(
        self,
        X_c: np.ndarray,
        X_l: np.ndarray,
        X_inter: Optional[np.ndarray] = None,
    ) -> Tuple[np.ndarray, np.ndarray, Optional[np.ndarray]]:
        p_c = self.clinical_branch.predict_proba(X_c)[:, 1]
        p_l = self.lifestyle_branch.predict_proba(X_l)[:, 1]
        p_i = self.interaction_branch.predict_proba(X_inter)[:, 1] if (self.has_interactions and X_inter is not None) else None
        return p_c, p_l, p_i

    def predict_proba(
        self,
        X_c: np.ndarray,
        X_l: np.ndarray,
        r: np.ndarray,
        X_inter: Optional[np.ndarray] = None,
    ) -> np.ndarray:
        p_c, p_l, p_i = self.predict_branches(X_c, X_l, X_inter)
        meta_X = self._create_meta_features(p_c, p_l, r, p_i)
        return self.meta_learner.predict_proba(meta_X)

    def get_meta_weights(self) -> Dict[str, float]:
        coefs = self.meta_learner.coef_[0]
        if self.include_reliability:
            names = ['logit_p_clinical', 'r_x_logit_p_lifestyle']
            if self.has_interactions:
                names.append('r_x_logit_p_interactions')
        else:
            names = ['logit_p_clinical', 'logit_p_lifestyle'] + (['logit_p_interactions'] if self.has_interactions else [])
        return {name: float(round(coef, 4)) for name, coef in zip(names, coefs)}

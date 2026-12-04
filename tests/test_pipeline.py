"""
Comprehensive Automated Test Suite for CardioXAI ML Pipeline.

Verifies:
1. Data cleaning & physiological plausibility rules
2. Derived hemodynamics & mean-centred interaction engineering
3. Strict branch isolation (Pure Clinical f_C excludes lifestyle & interactions)
4. Logit-space Dual-Branch Late Fusion (B3 & B4) + graceful degradation as r -> 0
5. Exact Sun & Xu DeLong test, Youden-J threshold selection, McNemar & BH FDR
6. Leakage-safe ReliefF-KNN imputation (S3) & KS distributional distance
7. Standalone clinical bundle execution
"""

import unittest
import numpy as np
import pandas as pd
from ml_pipeline.data_loader import clean_cardiovascular_data
from ml_pipeline.feature_engineering import (
    derive_clinical_ratios,
    fit_transform_interactions_kaggle,
    split_modalities,
    CLINICAL_COLS,
    LIFESTYLE_COLS,
    INTERACTION_COLS,
)
from ml_pipeline.imputation_exp import (
    LeakageSafeClinicalImputer,
    introduce_synthetic_missingness,
    evaluate_imputation_fidelity,
    compute_relieff_weights,
)
from ml_pipeline.models import DualBranchLateFusion
from ml_pipeline.evaluation import (
    compute_metrics,
    select_youden_threshold,
    delong_roc_test,
    mcnemar_test,
    benjamini_hochberg_fdr,
)
from complete_system_bundle import compute_cardioxai_prediction


class TestCardioXAIPipeline(unittest.TestCase):

    def test_01_data_cleaning_plausibility(self):
        dirty_data = pd.DataFrame({
            'id': [1, 2, 3, 4],
            'age': [18000, 19000, 20000, 21000],
            'gender': [1, 2, 1, 2],
            'height': [165, 90, 175, 170],       # row 2 invalid height (90 cm)
            'weight': [65, 70, 250, 75],         # row 3 invalid weight (250 kg)
            'ap_hi': [120, 130, 140, -50],       # row 4 negative SBP
            'ap_lo': [80, 85, 90, 80],
            'cholesterol': [1, 2, 1, 3],
            'gluc': [1, 1, 2, 1],
            'smoke': [0, 1, 0, 0],
            'alco': [0, 0, 1, 0],
            'active': [1, 1, 0, 1],
            'cardio': [0, 1, 0, 1]
        })
        cleaned = clean_cardiovascular_data(dirty_data)
        self.assertEqual(len(cleaned), 1)
        self.assertEqual(cleaned.iloc[0]['id'], 1)

    def test_02_derived_ratios_and_branch_isolation(self):
        df = pd.DataFrame({
            'age_years': [40.0, 60.0],
            'gender': [1, 2],
            'height': [170.0, 170.0],
            'weight': [72.25, 86.7],
            'ap_hi': [120.0, 150.0],
            'ap_lo': [80.0, 90.0],
            'cholesterol': [1, 3],
            'gluc': [1, 2],
            'smoke': [0, 1],
            'alco': [0, 1],
            'active': [1, 0],
            'cardio': [0, 1],
        })
        df = derive_clinical_ratios(df)
        self.assertAlmostEqual(df.iloc[0]['bmi'], 25.0, places=1)
        self.assertAlmostEqual(df.iloc[0]['pulse_pressure'], 40.0, places=1)
        self.assertAlmostEqual(df.iloc[1]['map'], 110.0, places=1)

        df['lifestyle_reliability'] = [1.0, 0.9]
        tr, _, means = fit_transform_interactions_kaggle(df)
        self.assertIn('ap_hi_x_smoke', tr.columns)
        Xc, Xl, Xearly, _, _ = split_modalities(tr)
        # Verify pure clinical branch contains ZERO lifestyle or interaction columns
        for forbidden in ['smoke', 'alco', 'active', 'diet_quality'] + INTERACTION_COLS:
            self.assertNotIn(forbidden, Xc.columns)
        self.assertEqual(list(Xc.columns), CLINICAL_COLS)
        self.assertEqual(list(Xl.columns), LIFESTYLE_COLS)
        self.assertGreater(len(Xearly.columns), len(Xc.columns))

    def test_03_logit_late_fusion_and_graceful_degradation(self):
        rng = np.random.default_rng(42)
        n = 160
        Xc = rng.normal(0, 1, (n, 8))
        Xl = rng.normal(0, 1, (n, 5))
        Xi = rng.normal(0, 1, (n, 4))
        r = rng.uniform(0.5, 1.0, n)
        y = (Xc[:, 0] + 0.5 * Xc[:, 1] + 0.2 * Xl[:, 0] + rng.normal(0, 0.4, n) > 0).astype(int)

        # B4 with interaction branch
        model = DualBranchLateFusion('lr', 'lr', include_reliability=True, random_state=42)
        model.fit(Xc, Xl, r, y, X_inter=Xi, n_folds=3)

        p_clean = model.predict_proba(Xc[:20], Xl[:20], np.ones(20), X_inter=Xi[:20])[:, 1]
        # Corrupt lifestyle & interaction completely, set r -> 0
        Xl_bad = rng.normal(50, 20, (20, 5))
        Xi_bad = rng.normal(-50, 20, (20, 4))
        p_zero_r_a = model.predict_proba(Xc[:20], Xl[:20], np.zeros(20), X_inter=Xi[:20])[:, 1]
        p_zero_r_b = model.predict_proba(Xc[:20], Xl_bad, np.zeros(20), X_inter=Xi_bad)[:, 1]
        self.assertTrue(np.allclose(p_zero_r_a, p_zero_r_b, atol=1e-10))
        self.assertTrue(np.all((p_clean >= 0.0) & (p_clean <= 1.0)))

    def test_04_statistical_tests_and_youden(self):
        rng = np.random.default_rng(7)
        y_true = rng.integers(0, 2, size=500)
        p_a = np.clip(0.25 + 0.45 * y_true + rng.normal(0, 0.15, 500), 0.01, 0.99)
        p_b = np.clip(0.20 + 0.55 * y_true + rng.normal(0, 0.14, 500), 0.01, 0.99)

        thr = select_youden_threshold(y_true, p_b)
        self.assertGreaterEqual(thr, 0.10)
        self.assertLessEqual(thr, 0.90)

        dl = delong_roc_test(y_true, p_a, p_b)
        self.assertGreater(dl['auc_difference'], 0.0)
        self.assertIn('se_difference', dl)

        mc = mcnemar_test(y_true, (p_a >= 0.5).astype(int), (p_b >= 0.5).astype(int))
        self.assertIn('p_value', mc)

        adj, sig = benjamini_hochberg_fdr([0.001, 0.04, 0.25])
        self.assertEqual(len(adj), 3)
        self.assertLessEqual(adj[0], adj[1])

    def test_05_relieff_knn_imputation_and_ks(self):
        rng = np.random.default_rng(11)
        n = 150
        y = rng.integers(0, 2, size=n)
        df = pd.DataFrame({
            'ap_hi': 115 + 25 * y + rng.normal(0, 8, n),
            'weight': 70 + 8 * y + rng.normal(0, 6, n),
            'smoke': rng.integers(0, 2, n).astype(float),
            'cardio': y,
        })
        masked, masks = introduce_synthetic_missingness(df, ['ap_hi', 'weight'], rate=0.20, mechanism='MCAR', random_state=42)
        w = compute_relieff_weights(masked[['ap_hi', 'weight', 'smoke']].to_numpy(), y)
        self.assertAlmostEqual(float(np.mean(w)), 1.0, places=5)
        self.assertGreater(w[0], w[2])  # ap_hi separates CVD more strongly than noise smoke

        imp = LeakageSafeClinicalImputer('S3_relieff_knn', continuous_cols=['ap_hi', 'weight'], categorical_cols=['smoke'], k_neighbors=3)
        imp.fit(masked, y_train=y, cols=['ap_hi', 'weight', 'smoke'])
        filled = imp.transform(masked)
        self.assertEqual(int(filled[['ap_hi', 'weight', 'smoke']].isna().sum().sum()), 0)
        fid = evaluate_imputation_fidelity(df, filled, masks)
        self.assertGreater(fid['mean_nrmse'], 0.0)
        self.assertGreaterEqual(fid['mean_ks_distance'], 0.0)

    def test_06_zero_dependency_bundle(self):
        res = compute_cardioxai_prediction(
            age_years=60.0, gender=2, height=172.0, weight=86.0,
            ap_hi=155.0, ap_lo=95.0, cholesterol=3, gluc=2,
            smoke=1, alco=1, active=0, diet_quality=1,
        )
        self.assertGreater(res['predictions']['fused_risk_prob'], 0.70)
        self.assertEqual(res['predictions']['risk_tier'], 'Critical Stage Risk')
        self.assertEqual(len(res['xai']['lime']['explanations']), 5)


if __name__ == '__main__':
    unittest.main()

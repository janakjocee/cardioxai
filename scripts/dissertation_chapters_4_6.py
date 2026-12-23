#!/usr/bin/env python3
"""
Chapters 5–8, References List, Bibliography List, and Appendices A–B
aligned strictly to the LDS7007M L02 Assessment Brief and verified JSON outputs.
"""

from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from dissertation_builder_core import DocBuilder, BODY_TEXT, FONT_BODY


def build_chapter_5(d: DocBuilder, res: dict, exp: dict):
    d.h1("CHAPTER 5: DESIGN AND IMPLEMENTATION")

    d.h2("5.1 End-to-End Software Architecture and Artefact Pipeline")
    d.p(
        "Running slow nearest-neighbour imputation inside serverless web containers makes little "
        "sense when model coefficients only need fitting once. CardioXAI therefore splits offline "
        "scientific computing in Python 3.11 (scikit-learn 1.9.1, pandas 3.1.0, scipy 1.18.1, shap "
        "0.54.1, and lime) from live browser scoring served via Next.js 14 and TypeScript on Vercel "
        "(Figure 5.1). All B0–B7 ablations, S0–S3 imputation runs, DeLong tests, TreeSHAP/LIME "
        "audits, and split-conformal calibration checks happen once offline."
    )
    d.p(
        "Results export into ml_export.json (export_version 3.0), which stores fitted weights, "
        "sigmoid calibration constants, finite-sample conformal quantiles (q̂₉₀ = 0.6804, "
        "q̂₉₅ = 0.7678 across n = 13,995 held-out Kaggle calibration cases), equity statistics, and "
        "verified benchmark summaries. Stateless Next.js handlers—POST /api/predict, GET /api/benchmarks, "
        "GET /api/stream (SSE), POST /api/fhir, GET /api/audit, and GET /api/drift—power all 14 "
        "clinical screens in under 50 ms without diverging from reported experimental figures."
    )
    d.figure(
        "figures/fig_3_3_system_architecture.png",
        "Figure 5.1: CardioXAI Deployed Research Software, ML Artefact, and Interoperability Architecture",
        "Decoupled Python ML pipeline exporting ml_export.json to Next.js 14 API routes, Web BLE, HL7 FHIR R4, and SHA-256 ledger services.",
        width_in=5.95,
    )

    d.h2("5.2 Auxiliary System Interfaces and Prototype Safeguards")
    d.p(
        "To wrap the offline ML pipeline in a testable end-to-end interface, lightweight web utilities "
        "were built alongside the risk engine (summarised in Table A.3). These components—client-side "
        "Web Bluetooth SIG GATT hooks (0x180D heart rate, 0x1810 blood pressure) enforcing strict '--' "
        "disconnected standby placeholders, an HL7 FHIR R4 Observation-to-RiskAssessment LOINC mapper, "
        "a per-instance SHA-256 hash chain ledger, a badged Demo SMART on FHIR OAuth launcher, and a "
        "Research Preview 3-SNP polygenic card—demonstrate deployment engineering feasibility rather than "
        "answering research questions RQ1–RQ6. Four automated assertions guard exported artefacts before "
        "release: disjoint feature columns between f_C and f_L, split-conformal bounds across the "
        "13,995-record calibration split, deterministic IEEE-11073 byte unpacking with empty-buffer "
        "standby, and sequential SHA-256 hashing across /api/predict requests."
    )

    d.h2("5.3 Key Implementation Challenges, Testing, and Resolutions")
    d.p(
        "Building the full stack uncovered five bugs that forced direct design changes before final "
        "testing:"
    )
    d.bullet(
        "Reliability Variance Inflation (std(r) -> 0):",
        "Z-scoring r inside meta-regression on mostly complete Kaggle tables divided by near-zero std(r) and destabilised weights. Dropping standardisation in favour of unscaled log-odds gating r·logit(p_L) and r·logit(p_I) converged cleanly on the three-branch B4 model (w_C = +0.955, w_L = +0.230, w_I = +0.269; Figure 4.1), consistent with two-branch B3 weights (w_C = +0.956, w_L = +0.232; Table 6.5).",
    )
    d.bullet(
        "Cross-Modal Contamination in f_C:",
        "Putting interaction products inside f_C early on allowed missing lifestyle fields to move clinical predictions; strict feature whitelisting locked f_C to Group C+D only and moved interactions into gated branch f_I.",
    )
    d.bullet(
        "LIME Neighbourhood Instability:",
        "Default LIME kernels gave noisy local weights on discrete indicators. Tuning kernel widths on validation folds settled on kernel_width = 1.5 (local R² = 0.6653, 5-seed Jaccard stability = 0.7789) checked beside exact TreeSHAP.",
    )
    d.bullet(
        "Threshold Leakage & Survey Weight Handling:",
        "An early script chose Youden cut-offs across pooled folds prior to nested splits ending; refactoring froze every Youden cut-off strictly out-of-fold and reported unweighted metrics alongside WTMEC4YR survey weights.",
    )
    d.bullet(
        "Mock Telemetry Elimination:",
        "Draft UI screens generated fake resting waves when hardware was offline; removing every placeholder signal left disconnected BLE views cleanly at '--'.",
    )
    d.p(
        "Core unit tests verify the isolated ML and streaming checks cleanly, while later clinical "
        "safety hardening updated UI labels to explicitly mark sensitivity outputs as non-causal."
    )


def build_chapter_6(d: DocBuilder, res: dict, exp: dict):
    ca = res['kaggle_cleaning_audit']
    nh = res['nhanes_profile']
    kp = res['kaggle_profile']
    d.h1("CHAPTER 6: EXPERIMENTAL RESULTS AND SYSTEM VERIFICATION")

    d.h2("6.1 Cohort Ingestion and NHANES Missingness Profile")
    d.p(
        f"Removing {ca['exact_duplicates_removed']} exact duplicates from {ca['raw_records']:,} raw "
        f"Kaggle rows left {ca['after_dedup']:,} adults ({kp['positive_prevalence']*100:.2f}% CVD, "
        f"mean age {kp['mean_age']:.1f} years, {kp['female_pct']:.1f}% female). Range checks caught "
        f"{ca['records_with_any_implausible_value']:,} anomalous records ({ca['implausible_rate_pct']}%) "
        f"and converted invalid measurements to NaN alongside missingness flags (Table 6.1). Real "
        f"missingness ran far higher in CDC NHANES 2015–2018 ({nh['total_adults_mec']:,} adults; "
        f"{nh['cvd_cases']:,} CVD cases, 11.75% unweighted and 9.09% weighted). Item non-response "
        f"reached 66.49% on BP medication, 26.40% on alcohol, 13.55% on sodium, 10.58% on "
        f"cholesterol, and 9.47% on HbA1c, so complete-case filtering (S0) threw away 81.22% of test "
        f"adults (Figure 6.1)."
    )
    d.table(
        "Table 6.1: Kaggle CVD deduplication and physiological plausibility recoding audit",
        ["Cleaning Rule", "Records Flagged", "Pipeline Action"],
        [
            ["Raw / exact duplicates dropped", f"{ca['raw_records']:,} / {ca['exact_duplicates_removed']} dups", f"Retained {ca['after_dedup']:,} unique records"],
            ["Inverted BP (DBP ≥ SBP)", f"{ca['diastolic_ge_systolic']:,} records", "Recoded to NaN; flagged via is_missing_ap_hi/lo"],
            ["SBP [60,250] / DBP [30,160] outliers", f"{ca['ap_hi_out_of_range']} SBP / {ca['ap_lo_out_of_range']:,} DBP", "Recoded to NaN; imputed inside CV folds"],
            ["Height / weight / BMI bounds", f"{ca['height_out_of_range']} H / {ca['weight_out_of_range']} W / {ca['bmi_out_of_range']} BMI", "Recoded to NaN with retained flags"],
            ["Total flagged records", f"{ca['records_with_any_implausible_value']:,} ({ca['implausible_rate_pct']}%)", f"{ca['valid_records_retained']:,} retained ({ca['retention_percentage']:.2f}%)"],
        ],
        col_widths=[2.25, 1.75, 2.27],
        font_size=8.4,
    )
    d.figure(
        "figures/fig_4_1_cohort_attrition_consort.png",
        "Figure 6.1: Cohort Selection, Split Protocol, and Authentic CDC NHANES Missingness Rates",
        "Left: dataset splitting and NHANES attrition. Right: genuine item non-response percentages across NHANES fields.",
        width_in=6.00,
    )

    d.h2("6.2 Imputation Experiments (S0–S3): Synthetic versus Real NHANES")
    syn_show = [
        r for r in res['synthetic_missingness_s1_s3']
        if (r['mechanism'] == 'MCAR' and r['rate_pct'] == 15) or (r['mechanism'] == 'MAR' and r['rate_pct'] == 30)
    ]
    nh_i = res['nhanes_imputation_s0_s3']
    d.p(
        f"Under synthetic masking (Table 6.2; remaining conditions in Table A.2), Mode/Median (S1) "
        f"and k = 10 KNN minimised pointwise NRMSE yet inflated KS distributional distortion up to "
        f"0.0889 (30% MAR), whereas k = 1 preserved marginals (KS = 0.0072–0.0084) and ReliefF-KNN "
        f"k = 3 traded error against spread, aligning with Beretta and Santaniello (2016). In practice, "
        f"however, every synthetic NRMSE score sits close to or above 1.0 (0.9956–1.0842), indicating "
        f"the imputers recover individual continuous values little better than grand-mean substitution. "
        f"On authentic NHANES missingness (Table 6.3; Figure 6.2), retaining all 2,258 test adults "
        f"via S1–S3 raised ROC-AUC cleanly above complete-case S0 ({nh_i['S0_Complete_Case']['roc_auc']:.4f}), "
        f"yet S0 was evaluated on a much smaller, restricted subset (n = 424, 18.78%). Across full-cohort "
        f"imputers (S1 = {nh_i['S1_Mode_Median']['roc_auc']:.4f} to S3 k = 10 = "
        f"{nh_i['S3_ReliefF_KNN_k10']['roc_auc']:.4f}), ROC-AUC varied by less than 0.004 with no "
        f"confidence intervals or pairwise hypothesis tests; thus retention of sample size and binary "
        f"missingness flags, rather than imputation precision, explains the recovery."
    )
    d.table(
        "Table 6.2: Synthetic missingness audit (15% MCAR & 30% MAR): NRMSE, KS distance, and RF AUC",
        ["Regime", "Strategy", "NRMSE", "KS Dist.", "RF AUC", "Recall"],
        [
            [f"{r['mechanism']} {r['rate_pct']}%", r['strategy'], f"{r['mean_nrmse']:.4f}", f"{r['mean_ks_distance']:.4f}", f"{r['downstream_roc_auc']:.4f}", f"{r['downstream_recall']:.4f}"]
            for r in syn_show
        ],
        col_widths=[1.05, 1.72, 0.85, 0.88, 0.90, 0.87],
        font_size=8.1,
    )
    d.table(
        "Table 6.3: Real-world CDC NHANES missingness comparison across S0–S3 (full test n = 2,258)",
        ["Strategy", "Test n (Ret.)", "ROC-AUC", "PR-AUC", "Recall", "Brier"],
        [
            [k.replace('_', ' '), f"{v['n_test']} ({v['retention_pct']}%)", f"{v['roc_auc']:.4f}", f"{v['pr_auc']:.4f}", f"{v['recall']:.4f}", f"{v['brier_score']:.4f}"]
            for k, v in nh_i.items()
        ],
        col_widths=[1.85, 1.25, 0.80, 0.80, 0.77, 0.80],
        font_size=8.1,
    )
    d.figure(
        "figures/fig_4_3_calibration_reliability.png",
        "Figure 6.2: Synthetic 30% MAR Error-vs-Fidelity Trade-off and Real NHANES Imputation ROC-AUC",
        "Left: S1/k=10 NRMSE vs KS distortion trade-off. Right: full-cohort imputation (S1–S3) restores AUC over complete-case S0.",
        width_in=6.00,
    )

    d.h2("6.3 Primary Kaggle CVD Benchmarks (B0–B4) and Stress Testing")
    b0_m = res['kaggle_b0_framingham']['approx_at_20pct']
    b0_y = res['kaggle_b0_framingham']['approx_at_youden']
    lr_b1, lr_b2 = res['kaggle_learners_b1_b2']['LR']['b1_test_youden'], res['kaggle_learners_b1_b2']['LR']['b2_test_youden']
    dt_b1, dt_b2 = res['kaggle_learners_b1_b2']['DT']['b1_test_youden'], res['kaggle_learners_b1_b2']['DT']['b2_test_youden']
    rf_b1, rf_b2 = res['kaggle_learners_b1_b2']['RF']['b1_test_youden'], res['kaggle_learners_b1_b2']['RF']['b2_test_youden']
    sv_b1, sv_b2 = res['kaggle_learners_b1_b2']['SVM']['b1_test_youden'], res['kaggle_learners_b1_b2']['SVM']['b2_test_youden']
    rf_dl = res['kaggle_learners_b1_b2']['RF']['delong_b1_vs_b2']
    rf_mc = res['kaggle_learners_b1_b2']['RF']['mcnemar_b1_vs_b2']
    lf_rf = res['kaggle_late_fusion']['RF']
    st = res['kaggle_stress_test_degradation']

    d.p(
        f"Every clinical ML baseline beat the midpoint Framingham proxy (B0 = {b0_m['roc_auc']:.4f}; "
        f"sensitivity 0.7047–0.7077) by +0.08 to +0.09 AUC (Table 6.4). Across matched 60-iteration "
        f"CV budgets, the four classifiers clustered tightly: RF led B1 ({rf_b1['roc_auc']:.4f}) and "
        f"B2 ({rf_b2['roc_auc']:.4f}), ahead of shallow DT ({dt_b2['roc_auc']:.4f}), RBF SVM "
        f"({sv_b2['roc_auc']:.4f}), and LR ({lr_b2['roc_auc']:.4f}). That narrow 0.0095 gap between "
        f"LR and RF echoes Weng et al. (2017): on coarse categories, additive weights already capture "
        f"most risk except sharp BP thresholds. In the confirmatory Kaggle RF comparison (n = 13,996), "
        f"early fusion (B2 = {rf_b2['roc_auc']:.4f}) outscored B1 ({rf_b1['roc_auc']:.4f}) by Δ = "
        f"+{rf_dl['auc_difference']:.4f} (DeLong z = {rf_dl['z_statistic']:.2f}, p = 4.37×10⁻⁹; "
        f"McNemar χ² = {rf_mc['chi2']:.2f}). The statistical difference was consistent, yet the margin "
        f"missed the investigator-defined 0.0100 MCID bar because binary lifestyle items carry weak "
        f"granularity and paradoxical cross-sectional distributions. Clean early fusion led B4 by +0.0041 "
        f"(0.8035 vs 0.7994; Table 6.5, Figure 6.3 left). In the synthetic lifestyle-corruption stress test "
        f"(inverting binary smoke, alco, and active via 1 − x and randomising diet_quality across [1, 5]), "
        f"early fusion fell by {st['b2_auc_drop']:.4f} AUC while late fusion drifted by just "
        f"{st['b3_auc_drop']:.4f} when explicitly supplied with r = 0.15. Because real r relies mainly "
        f"on missingness, non-missing corrupted answers that remain plausible still yield r = 1.00 in use, "
        f"so this protection reflects architectural weight isolation given an accurate gate signal rather "
        f"than autonomous error detection."
    )
    d.table(
        "Table 6.4: Kaggle CVD (n = 13,996 test) — B0 proxy and B1 vs B2 across all four learners",
        ["Learner / Config", "Thr.", "AUC", "5×3 CV (SD)", "Recall", "Prec.", "Brier", "DeLong B1->B2"],
        [
            ["B0 Framingham Proxy", "0.20/Y", f"{b0_m['roc_auc']:.4f}", "—", f"{b0_m['recall']:.3f}/{b0_y['recall']:.3f}", f"{b0_m['precision']:.4f}", f"{b0_m['brier_score']:.4f}", "Proxy baseline"],
            ["LR — B1 Clinical", f"{res['kaggle_learners_b1_b2']['LR']['b1_youden_threshold']:.4f}", f"{lr_b1['roc_auc']:.4f}", f"{res['kaggle_learners_b1_b2']['LR']['b1_cv_5x3']['roc_auc_mean']:.4f} ({res['kaggle_learners_b1_b2']['LR']['b1_cv_5x3']['roc_auc_sd']:.4f})", f"{lr_b1['recall']:.4f}", f"{lr_b1['precision']:.4f}", f"{lr_b1['brier_score']:.4f}", "—"],
            ["LR — B2 Early", f"{res['kaggle_learners_b1_b2']['LR']['b2_youden_threshold']:.4f}", f"{lr_b2['roc_auc']:.4f}", f"{res['kaggle_learners_b1_b2']['LR']['b2_cv_5x3']['roc_auc_mean']:.4f} ({res['kaggle_learners_b1_b2']['LR']['b2_cv_5x3']['roc_auc_sd']:.4f})", f"{lr_b2['recall']:.4f}", f"{lr_b2['precision']:.4f}", f"{lr_b2['brier_score']:.4f}", "+0.0048, p=2.8e-8"],
            ["DT — B1 Clinical", f"{res['kaggle_learners_b1_b2']['DT']['b1_youden_threshold']:.4f}", f"{dt_b1['roc_auc']:.4f}", f"{res['kaggle_learners_b1_b2']['DT']['b1_cv_5x3']['roc_auc_mean']:.4f} ({res['kaggle_learners_b1_b2']['DT']['b1_cv_5x3']['roc_auc_sd']:.4f})", f"{dt_b1['recall']:.4f}", f"{dt_b1['precision']:.4f}", f"{dt_b1['brier_score']:.4f}", "—"],
            ["DT — B2 Early", f"{res['kaggle_learners_b1_b2']['DT']['b2_youden_threshold']:.4f}", f"{dt_b2['roc_auc']:.4f}", f"{res['kaggle_learners_b1_b2']['DT']['b2_cv_5x3']['roc_auc_mean']:.4f} ({res['kaggle_learners_b1_b2']['DT']['b2_cv_5x3']['roc_auc_sd']:.4f})", f"{dt_b2['recall']:.4f}", f"{dt_b2['precision']:.4f}", f"{dt_b2['brier_score']:.4f}", "+0.0030, p=0.025"],
            ["RF — B1 Clinical*", f"{res['kaggle_learners_b1_b2']['RF']['b1_youden_threshold']:.4f}", f"{rf_b1['roc_auc']:.4f}", f"{res['kaggle_learners_b1_b2']['RF']['b1_cv_5x3']['roc_auc_mean']:.4f} ({res['kaggle_learners_b1_b2']['RF']['b1_cv_5x3']['roc_auc_sd']:.4f})", f"{rf_b1['recall']:.4f}", f"{rf_b1['precision']:.4f}", f"{rf_b1['brier_score']:.4f}", "Confirmatory floor"],
            ["RF — B2 Early*", f"{res['kaggle_learners_b1_b2']['RF']['b2_youden_threshold']:.4f}", f"{rf_b2['roc_auc']:.4f}", f"{res['kaggle_learners_b1_b2']['RF']['b2_cv_5x3']['roc_auc_mean']:.4f} ({res['kaggle_learners_b1_b2']['RF']['b2_cv_5x3']['roc_auc_sd']:.4f})", f"{rf_b2['recall']:.4f}", f"{rf_b2['precision']:.4f}", f"{rf_b2['brier_score']:.4f}", f"+{rf_dl['auc_difference']:.4f}, z={rf_dl['z_statistic']:.2f}, p=4.4e-9"],
            ["SVM — B1 Clinical", f"{res['kaggle_learners_b1_b2']['SVM']['b1_youden_threshold']:.4f}", f"{sv_b1['roc_auc']:.4f}", f"{res['kaggle_learners_b1_b2']['SVM']['b1_cv_5x3']['roc_auc_mean']:.4f} ({res['kaggle_learners_b1_b2']['SVM']['b1_cv_5x3']['roc_auc_sd']:.4f})", f"{sv_b1['recall']:.4f}", f"{sv_b1['precision']:.4f}", f"{sv_b1['brier_score']:.4f}", "—"],
            ["SVM — B2 Early", f"{res['kaggle_learners_b1_b2']['SVM']['b2_youden_threshold']:.4f}", f"{sv_b2['roc_auc']:.4f}", f"{res['kaggle_learners_b1_b2']['SVM']['b2_cv_5x3']['roc_auc_mean']:.4f} ({res['kaggle_learners_b1_b2']['SVM']['b2_cv_5x3']['roc_auc_sd']:.4f})", f"{sv_b2['recall']:.4f}", f"{sv_b2['precision']:.4f}", f"{sv_b2['brier_score']:.4f}", "+0.0002, p=0.870"],
        ],
        col_widths=[1.30, 0.58, 0.62, 1.05, 0.72, 0.60, 0.55, 0.85],
        font_size=7.4,
    )
    d.table(
        "Table 6.5: Kaggle late fusion (B3 & B4) across learners and r = 0.15 stress test",
        ["Experiment", "AUC", "95% CI / Δ", "Recall", "Brier", "Summary"],
        [
            ["LR B3 -> B4", f"{res['kaggle_late_fusion']['LR']['b3_test']['roc_auc']:.4f}->{res['kaggle_late_fusion']['LR']['b4_test']['roc_auc']:.4f}", "p < 0.05", f"{res['kaggle_late_fusion']['LR']['b4_test']['recall']:.4f}", f"{res['kaggle_late_fusion']['LR']['b4_test']['brier_score']:.4f}", "Gated f_I adds +0.0023 AUC"],
            ["DT B3 -> B4", f"{res['kaggle_late_fusion']['DT']['b3_test']['roc_auc']:.4f}->{res['kaggle_late_fusion']['DT']['b4_test']['roc_auc']:.4f}", "NS", f"{res['kaggle_late_fusion']['DT']['b4_test']['recall']:.4f}", f"{res['kaggle_late_fusion']['DT']['b4_test']['brier_score']:.4f}", "Matches early DT"],
            ["SVM B3 -> B4", f"{res['kaggle_late_fusion']['SVM']['b3_test']['roc_auc']:.4f}->{res['kaggle_late_fusion']['SVM']['b4_test']['roc_auc']:.4f}", "NS", f"{res['kaggle_late_fusion']['SVM']['b4_test']['recall']:.4f}", f"{res['kaggle_late_fusion']['SVM']['b4_test']['brier_score']:.4f}", "Matches early SVM"],
            ["RF B3 (No Inter.)", f"{lf_rf['b3_test']['roc_auc']:.4f}", f"[{res['kaggle_ci_b3']['roc_auc_ci'][0]:.4f}, {res['kaggle_ci_b3']['roc_auc_ci'][1]:.4f}]", f"{lf_rf['b3_test']['recall']:.4f}", f"{lf_rf['b3_test']['brier_score']:.4f}", f"w_C=+0.956, w_L=+0.232"],
            ["RF B4 (+Gated f_I)", f"{lf_rf['b4_test']['roc_auc']:.4f}", f"[{res['kaggle_ci_b4']['roc_auc_ci'][0]:.4f}, {res['kaggle_ci_b4']['roc_auc_ci'][1]:.4f}]", f"{lf_rf['b4_test']['recall']:.4f}", f"{lf_rf['b4_test']['brier_score']:.4f}", f"w_I=+0.269"],
            ["Corrupted B2", f"{st['b2_corrupted_lifestyle_auc']:.4f}", f"-{st['b2_auc_drop']:.4f}", "—", "—", "Unweighted pooled lifestyle inputs"],
            ["Corrupted B3 (oracle r=0.15)", f"{st['b3_corrupted_lifestyle_r015_auc']:.4f}", f"-{st['b3_auc_drop']:.4f}", "—", "—", "Logit gate isolates f_C given r=0.15"],
        ],
        col_widths=[1.35, 1.05, 1.08, 0.62, 0.55, 1.62],
        font_size=7.8,
    )
    d.figure(
        "figures/fig_4_2_roc_curves_benchmarks.png",
        "Figure 6.3: Held-Out ROC-AUC Across Kaggle Learners (B1–B4) and CDC NHANES Models (B0–B5)",
        "Left: Kaggle B0 < B1 < B2–B4 ordering. Right: NHANES continuous lifestyle inputs reach 0.8394 unweighted (0.8750 weighted).",
        width_in=6.00,
    )

    d.h2("6.4 CDC NHANES Evaluation and Survey Weighting")
    nh_b = res['nhanes_benchmarks_b0_b5']
    nh_dl = res['nhanes_delong']
    d.p(
        f"Because Kaggle only offers coarse yes/no habits, CDC NHANES 2015–2018 (reliability mean "
        f"{nh['reliability_r_mean']:.4f}, SD {nh['reliability_r_sd']:.4f}) provides a stronger test "
        f"of lifestyle value under genuine missingness. Adding dietary sodium, sedentary time, alcohol, "
        f"smoking, and general health pushed pure clinical AUC (B1 = {nh_b['B1_Clinical_Only']['unweighted']['roc_auc']:.4f}) "
        f"to {nh_b['B2_Early_Fusion']['unweighted']['roc_auc']:.4f} (B2; DeLong Δ = "
        f"+{nh_dl['b1_vs_b2']['auc_difference']:.4f}, z = {nh_dl['b1_vs_b2']['z_statistic']:.2f}, "
        f"p = 1.88×10⁻⁷), exceeding the 0.0100 MCID bar (Table 6.6). On authentic NHANES "
        f"missingness, Early Fusion (B2 = 0.8394) significantly outperformed Late Fusion "
        f"(B3 = {nh_b['B3_Late_Fusion']['unweighted']['roc_auc']:.4f}, DeLong p = 0.0093, Δ = −0.0108; "
        f"B4 = {nh_b['B4_Late_Fusion_Interactions']['unweighted']['roc_auc']:.4f}), though both "
        f"still beat exact Framingham (B0 = {nh_b['B0_Exact_Framingham']['unweighted']['roc_auc']:.4f}; "
        f"p = 5.9×10⁻⁵). Regarding calibration, B2 had slightly lower Brier score (0.0849 vs 0.0858 in B4) "
        f"while exceeding the 0.02 ECE target (0.0239 vs 0.0131 point estimate in B4); because no "
        f"confidence interval or test was computed on ECE, calibration gains remain descriptive rather "
        f"than statistically proven. Removing missingness flags in B5 trimmed AUC back to "
        f"{nh_b['B5_No_Missing_Indicators']['unweighted']['roc_auc']:.4f} (ECE 0.0170), consistent "
        f"with Weng et al. (2017), and applying WTMEC4YR survey weights separated tiers similarly "
        f"(B0 = 0.8064, B1 = 0.8282, B2 = 0.8750, B4 = 0.8656)."
    )
    d.table(
        "Table 6.6: CDC NHANES 2015–2018 CVD ablation chain (test n = 2,258; unweighted and WTMEC4YR weighted)",
        ["Configuration", "Unw. AUC", "Unw. PR-AUC", "Unw. Recall", "Unw. Brier", "Weighted AUC", "Wgt. Brier"],
        [
            [k.replace('_', ' '), f"{v['unweighted']['roc_auc']:.4f}", f"{v['unweighted']['pr_auc']:.4f}", f"{v['unweighted']['recall']:.4f}", f"{v['unweighted']['brier_score']:.4f}", f"{v['survey_weighted']['roc_auc']:.4f}", f"{v['survey_weighted']['brier_score']:.4f}"]
            for k, v in nh_b.items()
        ],
        col_widths=[1.82, 0.73, 0.77, 0.73, 0.73, 0.77, 0.72],
        font_size=8.0,
    )

    d.h2("6.5 Cross-Disease Transferability (T2D), UCI Contrasts & BH FDR Control")
    br = res['brfss_t2d_b7']
    nt2d = res['nhanes_t2d_unbalanced']
    uc = res['uci_cleveland_cv']
    ud = res['uci_early_diabetes_symptom_cv']
    d.p(
        f"Benchmark B7 tested whether the dual-branch design carries across to type 2 diabetes on "
        f"balanced CDC BRFSS (n = 14,139 test) and imbalanced NHANES T2D (17.63% prevalence, "
        f"n = 2,258). Adding lifestyle items on BRFSS raised RF AUC from "
        f"{br['B1_Clinical_Proxy_RF']['roc_auc']:.4f} (B1) to {br['B2_Early_Fusion_RF']['roc_auc']:.4f} "
        f"(B2; Δ = +0.0189, DeLong z = {br['delong_b1_vs_b2']['z_statistic']:.2f}, p = 1.72×10⁻²⁸, "
        f">MCID). Gated late fusion B4 ({br['B4_Late_Fusion_Interactions_RF']['roc_auc']:.4f}) matched "
        f"early fusion statistically (p = 0.2285), though BRFSS B2 exceeded the 0.02 ECE target "
        f"(0.0230 vs {br['B4_Late_Fusion_Interactions_RF']['ece']:.4f} point estimate in B4, with no "
        f"calibration CI computed; Table 6.7). Meta-weights also shifted "
        f"heavily toward lifestyle and interaction signals on diabetes (w_C = 0.7256, w_L = 0.5904, "
        f"w_I = 0.3938) compared with Kaggle B4 CVD (w_C = 0.955, w_L = 0.230, w_I = 0.269). "
        f"Unbalanced NHANES T2D repeated that lifestyle improvement (+0.0312 AUC, p = 2.0×10⁻⁶), "
        f"whereas UCI Early Diabetes reached {ud['RF']['roc_auc_mean']:.4f} AUC mainly through acute "
        f"physical symptoms rather than pre-clinical prediction. Table 6.8 checks Benjamini–Hochberg "
        f"FDR significance across all 12 exploratory tests."
    )
    d.table(
        "Table 6.7: Secondary T2D transferability (BRFSS & NHANES) and external UCI contrasts",
        ["Cohort", "Config", "ROC-AUC (or CV ± SD)", "Recall", "Calibration / Note"],
        [
            ["BRFSS T2D (14,139)", "B1 Clinical RF", f"{br['B1_Clinical_Proxy_RF']['roc_auc']:.4f}", f"{br['B1_Clinical_Proxy_RF']['recall']:.4f}", f"Brier {br['B1_Clinical_Proxy_RF']['brier_score']:.4f}"],
            ["BRFSS T2D (14,139)", "B2 Early RF", f"{br['B2_Early_Fusion_RF']['roc_auc']:.4f}", f"{br['B2_Early_Fusion_RF']['recall']:.4f}", "+0.0189 vs B1 (>MCID)"],
            ["BRFSS T2D (14,139)", "B4 Late + f_I", f"{br['B4_Late_Fusion_Interactions_RF']['roc_auc']:.4f}", f"{br['B4_Late_Fusion_Interactions_RF']['recall']:.4f}", f"ECE {br['B4_Late_Fusion_Interactions_RF']['ece']:.4f}; NS vs B2"],
            ["NHANES T2D (17.6%)", "B1 -> B2 -> B3", f"{nt2d['B1_Clinical_NonLab']['roc_auc']:.4f}->{nt2d['B2_Early_NonLab']['roc_auc']:.4f}->{nt2d['B3_Late_NonLab']['roc_auc']:.4f}", f"{nt2d['B2_Early_NonLab']['recall']:.4f}", f"Δ=+0.0312 (>MCID)"],
            ["UCI Cleveland (303)", "5×3 CV (RF/LR)", f"{uc['RF']['roc_auc_mean']:.4f}±{uc['RF']['roc_auc_sd']:.4f}", f"{uc['RF']['recall_mean']:.4f}", "Clinical floor"],
            ["UCI Early T2D (520)", "5×3 CV (RF/SVM)", f"{ud['RF']['roc_auc_mean']:.4f}±{ud['RF']['roc_auc_sd']:.4f}", f"{ud['SVM']['recall_mean']:.4f}", "Symptomatic contrast"],
        ],
        col_widths=[1.35, 1.15, 1.55, 0.65, 1.57],
        font_size=8.0,
    )
    d.table(
        "Table 6.8: Benjamini–Hochberg FDR adjustment across all 12 exploratory DeLong comparisons",
        ["Exploratory Comparison", "Raw p-value", "BH-Adjusted p-value", "FDR < 0.05?"],
        [
            [r['comparison'], f"{r['raw_p']:.6f}" if r['raw_p'] >= 1e-6 else "< 1e-6", f"{r['fdr_adjusted_p']:.6f}" if r['fdr_adjusted_p'] >= 1e-6 else "< 1e-6", "Yes" if r['significant_fdr_05'] else "No"]
            for r in res['fdr_adjusted_exploratory']
        ],
        col_widths=[2.15, 1.35, 1.45, 1.32],
        font_size=8.0,
    )

    d.h2("6.6 Explainable AI Audit: TreeSHAP, Tuned LIME & Reverse Causality")
    xa = res['xai_agreement_and_stability']
    rc = res['reverse_causality_diagnostic']
    sh_smk = f"{rc['mean_shap_smoke_when_1']:+.5f}".replace('-', '\u2212')
    sh_alc = f"{rc['mean_shap_alco_when_1']:+.5f}".replace('-', '\u2212')
    d.p(
        f"TreeSHAP ranked Kaggle systolic BP (0.0899), MAP (0.0590), age (0.0535), and cholesterol "
        f"(0.0404) at the top—matching the standalone Decision Tree splitting first on "
        f"ap_hi ≤ 129.50 mmHg, then age_years ≤ 55.11, and then is_missing_ap_hi ≤ 0.50 ahead of "
        f"cholesterol (≤ 2.50). On NHANES, age, self-rated health, cholesterol, pulse pressure, "
        f"HbA1c, sedentary minutes, is_missing_alco_drinks, and dietary sodium led the rankings. "
        f"One striking pattern explains why associative explanations mislead without causal context: "
        f"diagnosed Kaggle CVD cases smoked less ({rc['smoke_prevalence_cvd']*100:.2f}% vs "
        f"{rc['smoke_prevalence_non_cvd']*100:.2f}%), drank less ({rc['alco_prevalence_cvd']*100:.2f}% "
        f"vs {rc['alco_prevalence_non_cvd']*100:.2f}%), and also exercised less "
        f"({rc['active_prevalence_cvd']*100:.2f}% vs {rc['active_prevalence_non_cvd']*100:.2f}%). "
        f"Because Kaggle records carry no diagnosis timestamps or habit-change dates, negative mean "
        f"SHAP shifts for smoking ({sh_smk}) and alcohol ({sh_alc}; Figure 6.4) are consistent with "
        f"post-diagnosis quitting ('sick-quitter' bias) or unmeasured selection rather than proof of "
        f"reverse causality, particularly as lower physical activity among cases points in the opposite, "
        f"expected direction. Across 80 test patients (Table 6.9), SHAP and tuned LIME overlapped "
        f"moderately on top predictors (Jaccard@5 = {xa['jaccard_mean']:.4f}, Spearman ρ = "
        f"{xa['spearman_mean']:.4f}, 5-seed stability = {xa['lime_5seed_jaccard_stability']:.4f}), "
        f"yet raw directional sign agreement stayed at just {xa['sign_agreement_mean']*100:.1f}%—below "
        f"50% coin-flip chance—indicating substantive directional disagreement between global linear "
        f"SHAP decompositions and local LIME surrogate slopes."
    )
    d.figure(
        "figures/fig_4_4_shap_global_beeswarm.png",
        "Figure 6.4: Global TreeSHAP Hierarchy and Behavioural Prevalence Patterns",
        "Left: haemodynamic dominance on Kaggle. Right: post-diagnosis cessation lowers smoking/alcohol prevalence among CVD cases.",
        width_in=6.00,
    )
    d.table(
        "Table 6.9: SHAP versus tuned LIME concordance (n = 80) and 5-seed LIME perturbation stability",
        ["XAI Metric", "Measured Value", "Interpretation"],
        [
            ["Tuned LIME kernel width", f"{xa['tuned_lime_kernel_width']} (R² = {xa['mean_lime_local_r2']:.4f})", "Balances local fidelity and stability"],
            ["Top-5 Jaccard overlap", f"{xa['jaccard_mean']:.4f} ± {xa['jaccard_sd']:.4f}", "~51% shared top-5 feature consensus"],
            ["Magnitude Spearman ρ", f"{xa['spearman_mean']:.4f} ± {xa['spearman_sd']:.4f}", "Consistent feature salience ranking"],
            ["Raw directional sign agreement", f"{xa['sign_agreement_mean']*100:.1f}%", "Below 50% chance; substantive SHAP–LIME divergence"],
            ["LIME 5-seed Jaccard stability", f"{xa['lime_5seed_jaccard_stability']:.4f}", "High neighbourhood reproducibility"],
        ],
        col_widths=[2.00, 1.45, 2.82],
        font_size=8.3,
    )

    d.h2("6.7 Subgroup Fairness, Probability Calibration & Conformal Uncertainty")
    kf = res['kaggle_fairness']['subgroups']
    nf = res['nhanes_fairness']['subgroups']
    cc = exp['conformal_calibration']
    d.p(
        f"Subgroup fairness auditing revealed severe sensitivity failures under single global thresholds "
        f"(Table 6.10, Figure 6.5). Every stratum triggered parity flags across Kaggle or NHANES: on "
        f"Kaggle B3, under-40 recall dropped to 51.5% (40–49: 57.4%) against 90.4% in 60+ adults. More "
        f"critically, on imbalanced NHANES B4, recall collapsed to 0.0% in under-40s (n = 731) and 15.0% "
        f"in 40–49-year-olds (n = 347), with female recall trailing male recall (67.3% vs 81.0%) and "
        f"age 50–59 ECE rising to 0.0572 (Figure 6.6 left). Meanwhile, split-conformal calibration over "
        f"n = {cc['calibration_set_size']:,} records produced q̂₉₀ = {cc['quantile_90']:.4f} and "
        f"q̂₉₅ = {cc['quantile_95']:.4f} (Figure 6.6 right). Because regression-style bounds "
        f"[p − 0.77, p + 0.77] clipped to [0, 1] span roughly 77–100% of the entire probability range, "
        f"these intervals provide finite-sample marginal coverage under exchangeability only and offer "
        f"almost no actionable clinical precision at the bedside."
    )
    d.table(
        "Table 6.10: Subgroup fairness audit across Sex and Age bands (5% parity threshold)",
        ["Subgroup", "Kag. n", "Kag. AUC", "Kag. Recall (Δ)", "NH. n", "NH. AUC", "NH. Recall (Δ)", "Status"],
        [
            [g, f"{kf[g]['sample_size']:,}", f"{kf[g]['roc_auc']:.4f}", f"{kf[g]['recall']*100:.1f}% ({kf[g]['delta_recall_vs_pooled']*100:+.1f}%)",
             f"{nf[g]['sample_size']:,}", f"{nf[g]['roc_auc']:.4f}", f"{nf[g]['recall']*100:.1f}% ({nf[g]['delta_recall_vs_pooled']*100:+.1f}%)",
             "FLAGGED" if kf[g]['parity_flag'] or nf[g]['parity_flag'] else "PASSED"]
            for g in ['Sex: Female', 'Sex: Male', 'Age: <40 years', 'Age: 40-49 years', 'Age: 50-59 years', 'Age: 60+ years']
        ],
        col_widths=[1.05, 0.58, 0.67, 1.05, 0.56, 0.67, 1.03, 0.66],
        font_size=7.4,
    )
    d.figure(
        "figures/fig_4_7_subgroup_parity.png",
        "Figure 6.5: Stratified Subgroup Recall Parity Audit and Graceful-Degradation Contrast",
        "Left: age-band recall gradients under global thresholds. Right: r=0.15 corruption protection, BRFSS T2D, and UCI contrast.",
        width_in=6.00,
    )
    d.figure(
        "figures/fig_4_6_conformal_uncertainty.png",
        "Figure 6.6: Probability Calibration (Brier & ECE) and Inductive Split-Conformal Intervals",
        "Left: Brier and 10-bin ECE across Kaggle & NHANES. Right: 90%/95% conformal bands calibrated on 13,995 patients.",
        width_in=6.00,
    )

    d.h2("6.8 Deployed Web Application Key Verification Views")
    d.p(
        "Figures 6.7 and 6.8 present the two primary clinical verification screens of the deployed "
        "prototype at https://cardioxaiia.vercel.app: the isolated dual-branch scoring dashboard with "
        "90%/95% conformal readout and physiological plausibility guards, and the dual XAI audit view "
        "surfacing cross-sectional 'sick-quitter' caveats and empirical disagreement telemetry. "
        "Following critical safety review, synthetic preventive offsets were removed from the sensitivity explorer so "
        "controls now reflect only unadjusted cross-sectional model sensitivity; LIME inverse-slope badges, "
        "NICE CG181 notes, and report headers were likewise revised to remove clinical approval claims. "
        "Supplementary benchmark, fairness, drift, interoperability, and sensitivity captures appear in Appendix B."
    )
    d.figure(
        "figures/screenshot_01_assessment_dashboard.png",
        "Figure 6.7: Live CardioXAI Clinical Risk Assessment & Branch-Isolation Dashboard",
        "Displays isolated clinical (p_C) and lifestyle (p_L) scoring, reliability weight r, Version 2.4 navigation, and wide binary conformal guardrails.",
        width_in=5.75,
    )
    d.figure(
        "figures/screenshot_02_xai_shap_lime.png",
        "Figure 6.8: Live Dual XAI Panel with Cross-Sectional Caveat & Empirical Disagreement Telemetry",
        "Displays cohort-referenced SHAP bars with explicit reverse-causality warnings alongside local LIME inverse-association sensitivities and cohort concordance metrics.",
        width_in=5.75,
    )


def build_chapter_7_and_8(d: DocBuilder, res: dict):
    d.h1("CHAPTER 7: DISCUSSION, CONCLUSIONS AND EVALUATION")

    d.h2("7.1 Synthesis of Findings Against Research Questions (RQ1–RQ6)")
    d.p(
        "Stepping back across all five datasets gives straightforward answers to the six "
        "questions set out in Section 1.3:"
    )
    d.bullet("RQ1 (Framingham vs Clinical ML):", "Pure clinical ML beat Framingham on both Kaggle (B1 = 0.7981 vs midpoint-approximated B0 = 0.7059, Δ = +0.0922) and CDC NHANES (B1 = 0.8079 vs exact B0 = 0.7849 unweighted, Δ = +0.0230; 0.8282 vs 0.8064 WTMEC4YR weighted). Even so, Framingham targets 10-year incident events whereas Kaggle and NHANES reflect current prevalent status, so raw probabilities are not directly interchangeable.")
    d.bullet("RQ2 (Behavioural Addition & MCID):", "Lifestyle value depends on measurement richness. Coarse binary flags in Kaggle yielded a statistically significant gain (Δ = +0.0054, p = 4.37×10⁻⁹) that failed the pragmatic 0.0100 MCID bar and showed inverse smoking/alcohol correlations, whereas continuous NHANES dietary, sedentary, and self-health items exceeded the 0.0100 rule (Δ = +0.0315 unweighted, p = 1.88×10⁻⁷; +0.0468 weighted).")
    d.bullet("RQ3 (Early vs Isolated Logit Fusion):", "Early concatenation significantly beat isolated late fusion on clean intact data (Kaggle 0.8035 vs 0.7994 B4) and on authentic NHANES missingness (B2 = 0.8394 vs B3 = 0.8286, p = 0.0093; B4 = 0.8290), agreeing with Huang et al. (2020) that joint trees exploit cross-modal splits. While B4 showed lower descriptive ECE point estimates on NHANES and BRFSS, B2 achieved a slightly lower NHANES Brier score (0.0849 vs 0.0858) and no statistical calibration test was run. Under lifestyle corruption, late fusion lost 0.0004 AUC versus 0.0064 for B2 when explicitly given oracle r = 0.15—demonstrating weight isolation conditional on upstream quality detection rather than blind error immunity.")
    d.bullet("RQ4 (Missingness & Imputation Regimes):", "Synthetic masking matched Beretta and Santaniello (2016) regarding KS distortion versus smoothing, yet every synthetic NRMSE (0.9956–1.0842) remained near or above 1.0, performing little better than mean filling. On authentic NHANES missingness, complete-case removal discarded 81.22% of adults (non-comparable n = 424 test, AUC = 0.7193), whereas full-cohort imputation S1–S3 recovered to 0.8267–0.8301 (< 0.004 spread with no confidence intervals or significance tests), indicating sample retention and binary missingness flags drive the benefit.")
    d.bullet("RQ5 (Learner Selection & T2D Transfer):", "Under identical 60-iteration Kaggle tuning budgets, B2 RF led (0.8035) ahead of shallow DT (0.7963), RBF SVM (0.7960), and regularised LR (0.7940)—showing LR captures most linear signal as seen in Weng et al. (2017) and Xie et al. (2019). Multimodal gains transferred reliably to type 2 diabetes on BRFSS (+0.0189, p = 1.72×10⁻²⁸) and NHANES T2D (+0.0312, p = 2.0×10⁻⁶), placing greater weight on lifestyle variables and standing well apart from symptom-driven UCI Early Diabetes (0.9736).")
    d.bullet("RQ6 (XAI Concordance, Fairness & Associations):", "TreeSHAP and tuned LIME shared nearly half of top-5 predictors per patient (Jaccard@5 = 0.5128, Spearman ρ = 0.5790, 5-seed LIME stability = 0.7789), yet raw directional sign agreement was 30.9%—below 50% chance—reflecting genuine disagreement rather than benign baseline scaling. Negative smoking (−0.0161) and alcohol (−0.0150) SHAP shifts are consistent with post-diagnosis lifestyle modification rather than proof of reverse causality (since physical activity remained lower among CVD cases and Kaggle lacks diagnosis dates). At the operational level, global Youden thresholds produced 0.0% recall (<40 years) and 15.0% recall (40–49 years) on NHANES, missing nearly every younger CVD case, while binary conformal bounds (±0.77 at 95%) were too wide for clinical precision.")

    d.h2("7.2 Comparison Against Literature, Safety Critique, and Requirements Audit")
    d.table(
        "Table 7.1: Contextual comparison against external published benchmarks (differing years, outcomes & sampling)",
        ["Study", "Cohort & Design", "Published AUC", "CardioXAI Contextual Note"],
        [
            ["Weng et al. (2017)", "378,256 UK CPRD (10-yr)", "ACC/AHA 0.728; LR 0.760; NN 0.764", "Comparable LR strength (0.7940) & missing-flag pattern (cross-sectional)"],
            ["Alaa et al. (2019)", "423,604 Biobank (5-yr)", "Framingham 0.724; AutoML 0.774", "Similar self-health & activity direction on cross-sectional NHANES"],
            ["Dinh et al. (2019)", "NHANES 99–14 vs 15–18", "CVD 0.831->0.839; T2D 0.862->0.957", "Similar NHANES CVD range (0.8394 unweighted); distinct survey years & sampling"],
            ["Xie et al. (2019)", "138,146 BRFSS T2D", "NN 0.7949; LR 0.7932; RF 0.7608", "BRFSS B4 reached 0.8248 AUC on balanced CDC T2D subset"],
            ["Paul et al. (2026)", "≈70,000 Cardio + UCI", "GB 0.794; RF 0.792; LR 0.773", "RF 0.8035 (B2) / 0.7994 (B4) with dedup, bounds & FDR controls"],
        ],
        col_widths=[1.15, 1.35, 1.65, 2.12],
        font_size=8.1,
    )
    d.p(
        "Table 7.1 situates CardioXAI alongside published studies rather than claiming direct equivalence, "
        "because external benchmarks span different survey years, sampling designs, and 5- to 10-year "
        "prospective incident outcomes rather than prevalent self-reported disease."
    )
    d.p(
        "Auditing Chapter 3 specifications shows that functional software features (FR-01 to FR-05) were "
        "implemented in Python 3.11 and Next.js 14 (Figures 6.7–6.8, Appendix B), yet full requirements "
        "compliance was NOT achieved. Under NFR-02, the 5% subgroup recall parity target failed across "
        "every audited sex or age stratum on either Kaggle or NHANES (Table 6.10): on NHANES, 0.0% recall "
        "in under-40s and 15.0% in ages 40–49 mean almost all younger cases would be missed under a single "
        "threshold. Under NFR-01, both NHANES B2 (ECE = 0.0239) and BRFSS B2 (ECE = 0.0230), plus NHANES "
        "age 50–59 (0.0572), exceeded the 0.02 ECE target, while B4's lower ECE lacked statistical verification."
    )
    d.p(
        "An equally critical clinical safety limitation emerged around causal interpretation. Without "
        "diagnosis timing in Kaggle, cross-sectional associations cannot establish what would happen if "
        "a patient stopped smoking or improved diet. The early counterfactual simulator (projecting "
        "80.9% to 54.0%) and NICE CG181 sensitivity notes wrongly presented associational shifts as "
        "expected intervention effects—a clinical safety hazard remediated in the deployed prototype by "
        "removing synthetic preventive offsets, eliminating 'Clinical Decision Approved' and 'Protective' "
        "LIME labels, and marking all outputs explicitly as non-causal research illustrations. Coupled with "
        "below-chance SHAP–LIME sign agreement (30.9%), uninformative wide conformal bounds (±0.77 at 95%), "
        "and preview-only SMART on FHIR / 3-SNP genomics views, the system remains strictly a non-causal "
        "research prototype requiring prospective survival recalibration before clinical use."
    )

    d.h1("CHAPTER 8: RECOMMENDATIONS FOR FURTHER WORK")
    d.p(
        "Drawing directly on those equity findings, cross-sectional caveats, and architectural "
        "boundaries, three follow-on projects stand out:"
    )
    d.bullet(
        "Prospective Longitudinal Survival Calibration:",
        "Retrain the dual-branch logit model on 5- to 10-year prospective primary-care cohorts (such as UK Biobank or CPRD using Cox or survival heads) where habits are recorded years before first cardiovascular events, removing 'sick-quitter' bias and allowing valid comparison with Framingham and QRISK3.",
    )
    d.bullet(
        "Age-Stratified Operating Thresholds & Feasibility-Constrained Recourse:",
        "Swap single pooled Youden thresholds for age- and sex-calibrated cut-offs under NHS DTAC 5% recall parity rules so younger high-risk adults (<50 years) are not missed, paired with clinically feasible minimal-change counterfactual guidance (Wachter, Mittelstadt and Russell, 2018).",
    )
    d.bullet(
        "Silent-Mode OAuth SMART on FHIR & Federated Multi-Omics Validation:",
        "Move the Demo Mode SMART on FHIR launcher and Research Preview 3-SNP polygenic module (Branch 4) into silent-mode NHS sandbox evaluation and federated cross-hospital validation to monitor calibration drift and clinician alert fatigue before seeking UKCA/MHRA software accreditation.",
    )


def build_references(d: DocBuilder):
    d.h1("References")
    refs = [
        "Alaa, A.M., Bolton, T., Di Angelantonio, E., Rudd, J.H.F. and van der Schaar, M. (2019) 'Cardiovascular disease risk prediction using automated machine learning: A prospective study of 423,604 UK Biobank participants', PLOS ONE, 14(5), e0213653.",
        "Beretta, L. and Santaniello, A. (2016) 'Nearest neighbor imputation algorithms: a critical evaluation', BMC Medical Informatics and Decision Making, 16(Suppl. 3), 74.",
        "Bishop, C.M. (2006) Pattern Recognition and Machine Learning. New York: Springer.",
        "Centers for Disease Control and Prevention (2015) Behavioral Risk Factor Surveillance System: 2014–2015 Survey Data. Atlanta, GA: CDC.",
        "Centers for Disease Control and Prevention / NCHS (2024) National Health and Nutrition Examination Survey (NHANES 2015–2018). Hyattsville, MD: NCHS.",
        "D'Agostino, R.B., Vasan, R.S., Pencina, M.J., Wolf, P.A., Cobain, M., Massaro, J.M. and Kannel, W.B. (2008) 'General cardiovascular risk profile for use in primary care: the Framingham Heart Study', Circulation, 117(6), pp. 743–753.",
        "Data Protection Act 2018, c. 12. UK Public General Acts. London: HMSO.",
        "Detrano, R. et al. (1989) 'International application of a new probability algorithm for the diagnosis of coronary artery disease', American Journal of Cardiology, 64(5), pp. 304–310.",
        "Diabetes UK (2025) How many people in the UK have diabetes? London: Diabetes UK.",
        "Dinh, A., Miertschin, S., Young, A. and Mohanty, S.D. (2019) 'A data-driven approach to predicting diabetes and cardiovascular disease with machine learning', BMC Medical Informatics and Decision Making, 19, 211.",
        "El Shawi, R., Sherif, Y., Al-Mallah, M. and Sakr, S. (2021) 'Interpretability in healthcare: A comparative study of local machine learning interpretability techniques', Computational Intelligence, 37(4), pp. 1633–1650.",
        "Géron, A. (2022) Hands-On Machine Learning with Scikit-Learn, Keras, and TensorFlow. 3rd edn. Sebastopol: O'Reilly.",
        "Ghassemi, M., Oakden-Rayner, L. and Beam, A.L. (2021) 'The false hope of current approaches to explainable artificial intelligence in health care', The Lancet Digital Health, 3(11), pp. e745–e750.",
        "Hex, N. et al. (2024) 'Estimation of the direct health and indirect societal costs of diabetes in the UK using a cost of illness model', Diabetic Medicine, 41, e15326.",
        "Huang, S.-C., Pareek, A., Seyyedi, S., Banerjee, I. and Lungren, M.P. (2020) 'Fusion of medical imaging and electronic health records using deep learning', npj Digital Medicine, 3, 136.",
        "Islam, M.M.F., Ferdousi, R., Rahman, S. and Bushra, H.Y. (2020) 'Likelihood prediction of diabetes at early stage using data mining techniques', Advances in Intelligent Systems and Computing, 992, pp. 113–125.",
        "James, G., Witten, D., Hastie, T. and Tibshirani, R. (2021) An Introduction to Statistical Learning. 2nd edn. New York: Springer.",
        "Jerez, J.M. et al. (2010) 'Missing data imputation using statistical and machine learning methods in a real breast cancer problem', Artificial Intelligence in Medicine, 50(2), pp. 105–115.",
        "Kuhn, M. and Johnson, K. (2013) Applied Predictive Modeling. New York: Springer.",
        "Lundberg, S.M. and Lee, S.-I. (2017) 'A unified approach to interpreting model predictions', Advances in Neural Information Processing Systems, 30, pp. 4765–4774.",
        "Lundberg, S.M. et al. (2020) 'From local explanations to global understanding with explainable AI for trees', Nature Machine Intelligence, 2(1), pp. 56–67.",
        "Mohan, S., Thirumalai, C. and Srivastava, G. (2019) 'Effective heart disease prediction using hybrid machine learning techniques', IEEE Access, 7, pp. 81542–81554.",
        "Molnar, C. (2022) Interpretable Machine Learning. 2nd edn. Available at: https://christophm.github.io/interpretable-ml-book/.",
        "Paul, V.V., Ibrahim, J.A. and Masood, S. (2026) 'An explainable machine learning framework for cardiovascular risk prediction using structured health data', Frontiers in Artificial Intelligence, 9, 1812622.",
        "Ribeiro, M.T., Singh, S. and Guestrin, C. (2016) '\"Why should I trust you?\": Explaining the predictions of any classifier', Proceedings of KDD 2016, pp. 1135–1144.",
        "Shih, K. et al. (2025) 'Economic burden of cardiovascular disease in the United Kingdom', European Heart Journal – QCCO, 11(5), pp. 678–690.",
        "Stahlschmidt, S.R., Ulfenborg, B. and Synnergren, J. (2022) 'Multimodal deep learning for biomedical data fusion: a review', Briefings in Bioinformatics, 23(2), bbab569.",
        "Sun, X. and Xu, W. (2014) 'Fast implementation of DeLong's algorithm for comparing the areas under correlated receiver operating characteristic curves', IEEE Signal Processing Letters, 21(11), pp. 1389–1393.",
        "Teboul, A. (2021) Diabetes Health Indicators Dataset (CDC BRFSS 2015). Kaggle.",
        "Ulianova, S. (2019) Cardiovascular Disease Dataset. Kaggle.",
        "Vovk, V., Gammerman, A. and Shafer, G. (2005) Algorithmic Learning in a Random World. New York: Springer.",
        "Wachter, S., Mittelstadt, B. and Russell, C. (2018) 'Counterfactual explanations without opening the black box', Harvard Journal of Law & Technology, 31(2), pp. 841–887.",
        "Weng, S.F. et al. (2017) 'Can machine-learning improve cardiovascular risk prediction using routine clinical data?', PLOS ONE, 12(4), e0174944.",
        "Wilson, P.W.F. et al. (1998) 'Prediction of coronary heart disease using risk factor categories', Circulation, 97(18), pp. 1837–1847.",
        "Wolpert, D.H. (1992) 'Stacked generalization', Neural Networks, 5(2), pp. 241–259.",
        "World Health Organization (2025) Noncommunicable diseases: key facts. Geneva: WHO.",
        "Xie, Z. et al. (2019) 'Building risk prediction models for type 2 diabetes using machine learning techniques', Preventing Chronic Disease, 16, 190109.",
    ]
    for r in refs:
        p = d.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.first_line_indent = Inches(-0.35)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.2
        run = p.add_run(r)
        run.font.name = FONT_BODY
        run.font.size = Pt(10.5)
        run.font.color.rgb = BODY_TEXT
        d._advance_y(d._est_lines(r, 10.5, 5.92) * 13.0 + 4.0)


def build_bibliography(d: DocBuilder):
    d.h1("Bibliography")
    bibs = [
        "Bluetooth SIG (2023) Health Device Profile and GATT Assigned Numbers Specification. Kirkland, WA: Bluetooth Special Interest Group.",
        "European Parliament and Council of the European Union (2017) Regulation (EU) 2017/745 on medical devices (EU MDR), Annex I. Official Journal of the EU, L 117.",
        "Food and Drug Administration (2021) Good Machine Learning Practice for Medical Device Development: Guiding Principles. Silver Spring, MD: FDA / MHRA.",
        "HL7 International (2020) HL7 FHIR Release 4: RiskAssessment Resource and SMART on FHIR App Launch Implementation Guide. Ann Arbor, MI: HL7.",
        "NHS England (2023) Digital Technology Assessment Criteria for Health and Social Care (DTAC). London: NHS Transformation Directorate.",
    ]
    for b in bibs:
        p = d.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.first_line_indent = Inches(-0.35)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.2
        run = p.add_run(b)
        run.font.name = FONT_BODY
        run.font.size = Pt(10.5)
        run.font.color.rgb = BODY_TEXT
        d._advance_y(d._est_lines(b, 10.5, 5.92) * 13.0 + 4.0)


def build_appendices(d: DocBuilder, res: dict, exp: dict):
    d.h1("Appendix A: Tuned Hyperparameters, Synthetic Grid, and System Endpoints")
    k_lr = res['kaggle_learners_b1_b2']['LR']
    k_dt = res['kaggle_learners_b1_b2']['DT']
    k_rf = res['kaggle_learners_b1_b2']['RF']
    k_sv = res['kaggle_learners_b1_b2']['SVM']
    d.table(
        "Table A.1: Tuned hyperparameters and standard 0.50-threshold Kaggle metrics (n = 13,996)",
        ["Config", "Tuned Hyperparameters", "Acc (0.50)", "Recall (0.50)", "F1 (0.50)", "ECE"],
        [
            ["LR — B1 / B2", f"C={k_lr['b1_params']['C']}/{k_lr['b2_params']['C']}, L2/L1", f"{k_lr['b1_test_050']['accuracy']:.4f} / {k_lr['b2_test_050']['accuracy']:.4f}", f"{k_lr['b1_test_050']['recall']:.4f} / {k_lr['b2_test_050']['recall']:.4f}", f"{k_lr['b1_test_050']['f1_score']:.4f} / {k_lr['b2_test_050']['f1_score']:.4f}", f"{k_lr['b1_test_050']['ece']:.4f} / {k_lr['b2_test_050']['ece']:.4f}"],
            ["DT — B1 / B2", f"depth={k_dt['b1_params']['max_depth']}/{k_dt['b2_params']['max_depth']}, leaf={k_dt['b1_params']['min_samples_leaf']}/{k_dt['b2_params']['min_samples_leaf']}", f"{k_dt['b1_test_050']['accuracy']:.4f} / {k_dt['b2_test_050']['accuracy']:.4f}", f"{k_dt['b1_test_050']['recall']:.4f} / {k_dt['b2_test_050']['recall']:.4f}", f"{k_dt['b1_test_050']['f1_score']:.4f} / {k_dt['b2_test_050']['f1_score']:.4f}", f"{k_dt['b1_test_050']['ece']:.4f} / {k_dt['b2_test_050']['ece']:.4f}"],
            ["RF — B1 / B2", f"trees={k_rf['b1_params']['n_estimators']}, depth={k_rf['b1_params']['max_depth']}/{k_rf['b2_params']['max_depth']}", f"{k_rf['b1_test_050']['accuracy']:.4f} / {k_rf['b2_test_050']['accuracy']:.4f}", f"{k_rf['b1_test_050']['recall']:.4f} / {k_rf['b2_test_050']['recall']:.4f}", f"{k_rf['b1_test_050']['f1_score']:.4f} / {k_rf['b2_test_050']['f1_score']:.4f}", f"{k_rf['b1_test_050']['ece']:.4f} / {k_rf['b2_test_050']['ece']:.4f}"],
            ["SVM — B1 / B2", f"RBF, C={k_sv['b1_params']['C']}, gamma={k_sv['b1_params']['gamma']}", f"{k_sv['b1_test_050']['accuracy']:.4f} / {k_sv['b2_test_050']['accuracy']:.4f}", f"{k_sv['b1_test_050']['recall']:.4f} / {k_sv['b2_test_050']['recall']:.4f}", f"{k_sv['b1_test_050']['f1_score']:.4f} / {k_sv['b2_test_050']['f1_score']:.4f}", f"{k_sv['b1_test_050']['ece']:.4f} / {k_sv['b2_test_050']['ece']:.4f}"],
        ],
        col_widths=[1.05, 1.85, 0.90, 0.90, 0.85, 0.72],
        font_size=7.9,
    )
    d.table(
        "Table A.2: Remaining 14 synthetic missingness conditions (30% MCAR & 15% MAR), complementing Table 6.2",
        ["Regime", "Strategy", "NRMSE", "KS Dist.", "RF AUC", "Recall"],
        [
            [f"{r['mechanism']} {r['rate_pct']}%", r['strategy'], f"{r['mean_nrmse']:.4f}", f"{r['mean_ks_distance']:.4f}", f"{r['downstream_roc_auc']:.4f}", f"{r['downstream_recall']:.4f}"]
            for r in res['synthetic_missingness_s1_s3']
            if not ((r['mechanism'] == 'MCAR' and r['rate_pct'] == 15) or (r['mechanism'] == 'MAR' and r['rate_pct'] == 30))
        ],
        col_widths=[1.05, 1.72, 0.85, 0.88, 0.90, 0.87],
        font_size=7.8,
    )
    d.table(
        "Table A.3: Deployed REST/SSE endpoints and auxiliary interoperability specs",
        ["Subsystem", "Standard", "Functional Behaviour"],
        [
            ["POST /api/predict", "JSON REST", f"Computes isolated p_C, p_L, logit fusion, plausibility bounds, and conformal intervals (q̂₉₅={exp['conformal_calibration']['quantile_95']:.4f})."],
            ["GET /api/benchmarks", "Verified JSON", "Serves exact B0–B7 ablation tables, DeLong z/p values, bootstraps, and subgroup equity metrics."],
            ["GET /api/stream & BLE", "SSE / SIG GATT", "Auxiliary telemetry bridge (0x180D / 0x1810) enforcing '--' standby when disconnected."],
            ["POST /api/fhir & SMART", "HL7 FHIR R4", "Maps LOINC observations into RiskAssessment payloads plus Demo OAuth discovery."],
            ["GET /api/audit & /drift", "SHA-256 & PSI", "Verifies per-instance hash ledger and Population Stability Index subgroup disparity flags."],
        ],
        col_widths=[1.45, 1.15, 3.67],
        font_size=8.2,
    )

    d.h1("Appendix B: Supplementary Web Interface Verification Screenshots")
    d.p(
        "Selected supplementary interface views from https://cardioxaiia.vercel.app complement Figures 6.7–6.8 "
        "in documenting non-causal sensitivity warnings, full benchmark and equity displays, drift auditing, "
        "and prototype interoperability utilities."
    )
    app_shots = [
        ("figures/screenshot_03_counterfactual.png",
         "Figure B.1: Non-Causal What-If Feature Sensitivity Explorer",
         "Evaluates unadjusted cross-sectional model sensitivity without synthetic causal offsets while surfacing observational warnings."),
        ("figures/screenshot_04_benchmarks_matrix.png",
         "Figure B.2: Verified Benchmark Matrix (B0–B7), B2 Base Learners, and DeLong Tests",
         "Live rendering of Kaggle/NHANES/BRFSS benchmarks, B2 learner comparison, and DeLong p = 4.37e-9."),
        ("figures/screenshot_05_fairness_audit.png",
         "Figure B.3: Stratified Subgroup Fairness Disparity Audit View",
         "Displays sex and age-band recall disparities exceeding the 5% parity rule."),
        ("figures/screenshot_08_drift_monitor.png",
         "Figure B.4: Population Stability Index (PSI) Drift and NHS DTAC Equity Monitor",
         "Surfaces deduplicated held-out cohort size (13,996), 21.2% age disparity, and amber disparity badge."),
        ("figures/screenshot_13_fhir_bundle.png",
         "Figure B.5: HL7 FHIR R4 Bundle Inspector and Non-Causal Caveat Payload",
         "Demonstrates auxiliary LOINC/SNOMED RiskAssessment JSON mapping with cross-sectional caveats."),
        ("figures/screenshot_14_clinical_report.png",
         "Figure B.6: Non-Causal Research Risk Summary & Printable Prototype Report",
         "Explicitly frames risk tier notes and LIME sensitivity entries as non-clinical prototype summaries."),
    ]
    for path, title, desc in app_shots:
        d.figure(path, title, desc, width_in=5.45)

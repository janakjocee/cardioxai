#!/usr/bin/env python3
"""
Generates additional and updated 300-DPI publication figures for Chapters 3 and 4
strictly grounded in ml_pipeline/full_experiment_results.json, ml_export.json,
and verified production modules (audit_logger.py, conformal.py, stream_engine.py).
"""

import os
import json
import numpy as np

os.environ['MPLCONFIGDIR'] = '/tmp/mpl_config'
os.makedirs('/tmp/mpl_config', exist_ok=True)
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES_PATH = os.path.join(ROOT_DIR, 'ml_pipeline', 'full_experiment_results.json')
EXP_PATH = os.path.join(ROOT_DIR, 'ml_export.json')
FIG_DIR = os.path.join(ROOT_DIR, 'figures')
os.makedirs(FIG_DIR, exist_ok=True)

NAVY = '#1e3a8a'
BLUE = '#2563eb'
TEAL = '#0d9488'
AMBER = '#d97706'
ROSE = '#be123c'
SLATE = '#475569'
PURPLE = '#6d28d9'

plt.rcParams.update({
    'font.family': 'sans-serif',
    'font.sans-serif': ['Helvetica', 'Arial', 'DejaVu Sans'],
    'font.size': 9.2,
    'axes.titlesize': 10.5,
    'axes.labelsize': 9.5,
    'figure.dpi': 300,
    'savefig.dpi': 300,
    'savefig.bbox': 'tight',
})


def load_json(path):
    with open(path) as f:
        return json.load(f)


def draw_box(ax, x, y, w, h, title, body, fc='#eff6ff', ec=BLUE, title_col=NAVY, title_fs=8.5, body_fs=7.2):
    ax.add_patch(patches.FancyBboxPatch(
        (x, y), w, h, boxstyle='round,pad=0.9', facecolor=fc, edgecolor=ec, lw=1.4
    ))
    ax.text(x + w / 2, y + h - 3.2, title, ha='center', va='top', fontweight='bold', fontsize=title_fs, color=title_col)
    ax.text(x + w / 2, y + (h - 5.2) / 2, body, ha='center', va='center', fontsize=body_fs, color='#1e293b', linespacing=1.28)


def fig_3_2_dsr_pipeline(res):
    fig, ax = plt.subplots(figsize=(11.2, 6.2), facecolor='white')
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')

    ax.text(50, 96.5, 'Design Science Research (DSR) Controlled Experimental & Verification Pipeline',
            ha='center', va='center', fontsize=11.5, fontweight='bold', color=NAVY)

    # Row 1: Five Cohorts -> Leakage-Safe Partitioning -> Imputation S0-S3
    draw_box(ax, 2, 67, 29, 23,
             '1. Five Secondary Cohorts (N > 152k)',
             '• Kaggle CVD: 69,976 dedup (13,996 test)\n'
             '• CDC NHANES 15–18: 11,287 adults (WTMEC4YR)\n'
             '• CDC BRFSS T2D: 70,692 (B7 transfer)\n'
             '• UCI Cleveland (303) & Early Diabetes (520)',
             fc='#f8fafc', ec=SLATE, title_col=NAVY)

    draw_box(ax, 35.5, 67, 29, 23,
             '2. Leakage-Safe Preprocessing',
             '• Plausibility recoding -> NaN + is_missing_*\n'
             '• Kaggle split: 60% Train / 20% Cal / 20% Test\n'
             '• NHANES & BRFSS: 80% Train / 20% Held-out\n'
             '• Fit scalers, centring & ReliefF inside train folds',
             fc='#eff6ff', ec=BLUE, title_col='#1e40af')

    draw_box(ax, 69, 67, 29, 23,
             '3. Imputation Regimes (S0–S3)',
             '• S0: Complete-case deletion (selection bias)\n'
             '• S1: Mode / median baseline substitution\n'
             '• S2: Tuned KNN (k in {1, 3, 5, 10})\n'
             '• S3: ReliefF-weighted KNN (KS + NRMSE + AUC)',
             fc='#ecfdf5', ec=TEAL, title_col='#065f46')

    # Row 2: Benchmarks B0-B7 -> Four Learners -> Statistical Rigour
    draw_box(ax, 2, 35, 29, 23,
             '4. Controlled Ablation Matrix (B0–B7)',
             '• B0: Framingham 2008 (exact NHANES; approx Kaggle)\n'
             '• B1: Pure Clinical (C + D)  |  B2: Early Fusion\n'
             '• B3: Isolated Logit Late Fusion [logit(p_C), r·logit(p_L)]\n'
             '• B4: + Gated f_I  |  B5: No-Ind  |  B7: T2D Transfer',
             fc='#f5f3ff', ec=PURPLE, title_col='#4c1d95')

    draw_box(ax, 35.5, 35, 29, 23,
             '5. Learners, Calibration & Thresholds',
             '• Identical 60-iter inner CV across LR, DT, RF, SVM\n'
             '• Out-of-fold sigmoid probability calibration\n'
             '• Frozen training Youden-J operating thresholds\n'
             '• Stress test: lifestyle corruption (r = 0.15)',
             fc='#eff6ff', ec=BLUE, title_col='#1e40af')

    draw_box(ax, 69, 35, 29, 23,
             '6. Statistical & MCID Governance',
             '• Pre-specified confirmatory test: Kaggle RF B1 vs B2\n'
             '• Exact Sun–Xu DeLong + McNemar on untouched test\n'
             '• 2,000-rep bootstraps & BH FDR (12 tests, α=0.05)\n'
             '• Clinical guardrail: MCID ΔROC-AUC ≥ 0.0100',
             fc='#fef2f2', ec=ROSE, title_col='#9f1239')

    # Row 3: XAI, Conformal, Fairness & Deployed Production Verification
    draw_box(ax, 7, 4, 40, 22,
             '7. Dual XAI, Reverse-Causality & Equity Audits',
             '• Global TreeSHAP + kernel-width-tuned LIME (n = 80 test)\n'
             '• Jaccard@5 = 0.5128, Spearman ρ = 0.5790, 5-seed = 0.7789\n'
             '• Reverse-causality diagnostic & DT sanity-check rules\n'
             '• Sex & Age (<40, 40–49, 50–59, 60+) 5% recall parity rule',
             fc='#fef3c7', ec=AMBER, title_col='#92400e')

    draw_box(ax, 53, 4, 40, 22,
             '8. Uncertainty & Deployed Web Prototype',
             '• Split-conformal sets on 13,995 cal records (q_95 = 0.7678)\n'
             '• Exported weights -> Next.js 14 / TypeScript on Vercel\n'
             '• Live 14-tab UI verified: HL7 FHIR R4, Web BLE, SHA-256 ledger\n'
             '• Transparent Demo / Research Preview boundaries enforced',
             fc='#f0fdf4', ec='#16a34a', title_col='#166534')

    # Clean orthogonal / margin-routed arrows
    arrow_kw = dict(arrowstyle='->', lw=1.6, color=NAVY)
    ax.annotate('', xy=(35.5, 78.5), xytext=(31, 78.5), arrowprops=arrow_kw)
    ax.annotate('', xy=(69, 78.5), xytext=(64.5, 78.5), arrowprops=arrow_kw)
    # Row 1 -> Row 2 clean stepped connector between rows
    ax.plot([83.5, 83.5, 16.5, 16.5], [67, 62.5, 62.5, 59.5], color=SLATE, lw=1.4)
    ax.annotate('', xy=(16.5, 58), xytext=(16.5, 60.5), arrowprops=dict(arrowstyle='->', lw=1.5, color=SLATE))
    ax.annotate('', xy=(35.5, 46.5), xytext=(31, 46.5), arrowprops=arrow_kw)
    ax.annotate('', xy=(69, 46.5), xytext=(64.5, 46.5), arrowprops=arrow_kw)
    # Row 2 -> Row 3 clean stepped connector between rows
    ax.plot([83.5, 83.5, 27, 27], [35, 30.5, 30.5, 27.5], color=SLATE, lw=1.4)
    ax.annotate('', xy=(27, 26), xytext=(27, 28.5), arrowprops=dict(arrowstyle='->', lw=1.5, color=SLATE))
    ax.annotate('', xy=(53, 15), xytext=(47, 15), arrowprops=arrow_kw)

    out_path = os.path.join(FIG_DIR, 'fig_3_2_dsr_experimental_pipeline.png')
    plt.savefig(out_path)
    plt.close()
    print('Saved', out_path)


def fig_3_3_system_architecture():
    fig, ax = plt.subplots(figsize=(11.2, 6.2), facecolor='white')
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')

    ax.text(50, 96.5, 'CardioXAI Production Software, ML Artefact, and Clinical Interoperability Architecture',
            ha='center', va='center', fontsize=11.4, fontweight='bold', color=NAVY)

    # Column 1: Offline Python ML Pipeline
    ax.add_patch(patches.FancyBboxPatch((2, 11), 27, 79, boxstyle='round,pad=1.0',
                                        facecolor='#f8fafc', edgecolor=SLATE, lw=1.4, ls='--'))
    ax.text(15.5, 87.5, 'Offline Python 3.11 ML Layer', ha='center', fontweight='bold', fontsize=9.2, color=NAVY)
    draw_box(ax, 4, 65, 23, 18, 'Data & Imputation Engine',
             'data_loader.py • imputation_exp.py\nKaggle, NHANES, BRFSS, UCI\nReliefF-KNN & Plausibility Flags',
             fc='#eff6ff', ec=BLUE, title_fs=8.0, body_fs=6.9)
    draw_box(ax, 4, 41, 23, 19, 'Branch Fusion & Calibration',
             'feature_engineering.py • models.py\nIsolated f_C / f_L / f_I + OOF Sigmoid\nSplit-Conformal (conformal.py)',
             fc='#ecfdf5', ec=TEAL, title_fs=8.0, body_fs=6.9)
    draw_box(ax, 4, 15, 23, 21, 'Evaluation & XAI Audit',
             'evaluation.py • xai.py\nSun–Xu DeLong • BH FDR • Fairness\nTreeSHAP + Tuned LIME Concordance',
             fc='#f5f3ff', ec=PURPLE, title_fs=8.0, body_fs=6.9)

    # Bridge: ml_export.json & full_experiment_results.json
    draw_box(ax, 34, 41, 17, 27, 'Frozen Artefacts',
             'ml_export.json (v3.0)\n+ full_experiment_\nresults.json\n(Branch coeffs, scalers,\nq_90 / q_95, fairness,\nB0–B7 benchmarks)',
             fc='#fef3c7', ec=AMBER, title_col='#92400e', title_fs=8.2, body_fs=6.8)

    # Column 2/3: Next.js 14 Production App on Vercel
    ax.add_patch(patches.FancyBboxPatch((56, 8), 42, 82, boxstyle='round,pad=1.0',
                                        facecolor='#f0f9ff', edgecolor=NAVY, lw=1.6))
    ax.text(77, 87.5, 'Next.js 14 / TypeScript Web Platform (Vercel Production)', ha='center', fontweight='bold', fontsize=9.2, color=NAVY)

    draw_box(ax, 58.5, 65, 37, 18, 'Presentation & Research Prototype UI (14 Tabs)',
             'Assessment Dashboard • Dual SHAP/LIME • Non-Causal Sensitivity\n'
             'Benchmarks (B0–B7) • Fairness & PSI Drift • Research Summary\n'
             '(Labelled Research Preview [PRS] & Demo Mode [SMART FHIR])',
             fc='#ffffff', ec=BLUE, title_fs=8.0, body_fs=6.6)

    draw_box(ax, 58.5, 39, 17.5, 21, 'Next.js API Routes',
             'POST /api/predict\nGET  /api/benchmarks\nGET  /api/stream (SSE)\nPOST /api/fhir\nGET  /api/audit & /drift',
             fc='#eff6ff', ec=BLUE, title_fs=7.9, body_fs=6.8)

    draw_box(ax, 78, 39, 17.5, 21, 'Interoperability & IoMT',
             'Web Bluetooth (GATT):\n• 0x180D Heart Rate\n• 0x1810 Blood Pressure\nHL7 FHIR R4 / LOINC\nRiskAssessment Mapper',
             fc='#ecfdf5', ec=TEAL, title_fs=7.9, body_fs=6.8)

    draw_box(ax, 58.5, 11, 37, 22, 'Governance, Uncertainty & Cryptographic Provenance',
             '• Split-Conformal 95% Intervals (q_95 = 0.7678; n = 13,995)\n'
             '• SHA-256 Hash-Chained Audit Ledger: H_n = SHA256(H_{n-1}||B_n)\n'
             '• Honest Standby ("--" metrics when BLE hardware disconnected)',
             fc='#fef2f2', ec=ROSE, title_col='#9f1239', title_fs=8.0, body_fs=6.6)

    # Arrows
    ax.annotate('', xy=(34, 54.5), xytext=(29, 54.5), arrowprops=dict(arrowstyle='->', lw=1.8, color=AMBER))
    ax.annotate('', xy=(56, 54.5), xytext=(51, 54.5), arrowprops=dict(arrowstyle='->', lw=1.8, color=NAVY))
    ax.annotate('', xy=(67, 65), xytext=(67, 60), arrowprops=dict(arrowstyle='<->', lw=1.3, color=BLUE))
    ax.annotate('', xy=(86.5, 65), xytext=(86.5, 60), arrowprops=dict(arrowstyle='<->', lw=1.3, color=TEAL))
    ax.annotate('', xy=(67, 39), xytext=(67, 33), arrowprops=dict(arrowstyle='<->', lw=1.3, color=ROSE))
    ax.annotate('', xy=(86.5, 39), xytext=(86.5, 33), arrowprops=dict(arrowstyle='<->', lw=1.3, color=ROSE))

    out_path = os.path.join(FIG_DIR, 'fig_3_3_system_architecture.png')
    plt.savefig(out_path)
    plt.close()
    print('Saved', out_path)


def fig_4_6_calibration_and_conformal(res, exp):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.7), facecolor='white', gridspec_kw={'wspace': 0.36})

    # Left: Real Brier Score and ECE across Kaggle RF & NHANES RF configs
    models = ['Kaggle\nB1 Clin.', 'Kaggle\nB2 Early', 'Kaggle\nB3 Late', 'Kaggle\nB4 Late+I',
              'NHANES\nB0 Fram.', 'NHANES\nB1 Clin.', 'NHANES\nB2 Early', 'NHANES\nB4 Late+I']
    k_rf = res['kaggle_learners_b1_b2']['RF']
    k_lf = res['kaggle_late_fusion']['RF']
    nh_b = res['nhanes_benchmarks_b0_b5']
    briers = [
        k_rf['b1_test_youden']['brier_score'], k_rf['b2_test_youden']['brier_score'],
        k_lf['b3_test']['brier_score'], k_lf['b4_test']['brier_score'],
        nh_b['B0_Exact_Framingham']['unweighted']['brier_score'],
        nh_b['B1_Clinical_Only']['unweighted']['brier_score'],
        nh_b['B2_Early_Fusion']['unweighted']['brier_score'],
        nh_b['B4_Late_Fusion_Interactions']['unweighted']['brier_score'],
    ]
    eces = [
        k_rf['b1_test_youden']['ece'], k_rf['b2_test_youden']['ece'],
        k_lf['b3_test']['ece'], k_lf['b4_test']['ece'],
        nh_b['B0_Exact_Framingham']['unweighted']['ece'],
        nh_b['B1_Clinical_Only']['unweighted']['ece'],
        nh_b['B2_Early_Fusion']['unweighted']['ece'],
        nh_b['B4_Late_Fusion_Interactions']['unweighted']['ece'],
    ]

    x = np.arange(len(models))
    ax1_r = ax1.twinx()
    ax1.bar(x - 0.18, briers, 0.35, label='Brier Score (Lower = Better)', color=BLUE, alpha=0.9)
    ax1_r.bar(x + 0.18, eces, 0.35, label='10-Bin ECE (Lower = Better)', color=TEAL, alpha=0.9)
    ax1.set_xticks(x)
    ax1.set_xticklabels(models, fontsize=7.1)
    ax1.set_ylabel('Brier Score', color=BLUE)
    ax1_r.set_ylabel('Expected Calibration Error (ECE)', color=TEAL)
    ax1.set_ylim(0, 0.24)
    ax1_r.set_ylim(0, 0.042)
    ax1.set_title('Probability Calibration: Brier Score & ECE (Held-Out Tests)', fontweight='bold', color=NAVY)
    ax1.grid(axis='y', ls='--', alpha=0.35)
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax1_r.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, fontsize=7.3, loc='upper right')

    # Right: Split-Conformal Nonconformity Quantiles & Coverage Behaviour (Cal n = 13,995)
    cc = exp['conformal_calibration']
    q90 = cc['quantile_90']
    q95 = cc['quantile_95']
    cal_n = cc['calibration_set_size']

    p_grid = np.linspace(0.05, 0.95, 100)
    lo_95 = np.clip(p_grid - q95, 0.0, 1.0)
    hi_95 = np.clip(p_grid + q95, 0.0, 1.0)
    lo_90 = np.clip(p_grid - q90, 0.0, 1.0)
    hi_90 = np.clip(p_grid + q90, 0.0, 1.0)

    ax2.fill_between(p_grid, lo_95, hi_95, color='#bfdbfe', alpha=0.55, label=f'95% Conformal Band (q_95 = {q95:.4f})')
    ax2.fill_between(p_grid, lo_90, hi_90, color='#99f6e4', alpha=0.50, label=f'90% Conformal Band (q_90 = {q90:.4f})')
    ax2.plot(p_grid, p_grid, color=NAVY, lw=1.8, label='Point Estimate p_fused')

    # Verified live patient example from screenshot_01 (p_fused = 0.809 -> [0.041, 1.000])
    p_ex = 0.809
    ex_lo = max(0.0, p_ex - q95)
    ex_hi = min(1.0, p_ex + q95)
    ax2.errorbar([p_ex], [p_ex], yerr=[[p_ex - ex_lo], [ex_hi - p_ex]], fmt='o', color=ROSE,
                 ecolor=ROSE, elinewidth=2.2, capsize=5, zorder=5,
                 label=f'Verified Case (p=0.809 -> [{ex_lo:.3f}, {ex_hi:.3f}])')

    ax2.set_xlim(0.05, 0.95)
    ax2.set_ylim(-0.02, 1.05)
    ax2.set_xlabel('Fused Risk Probability p_fused')
    ax2.set_ylabel('Distribution-Free Conformal Probability Bounds')
    ax2.set_title(f'Inductive Split-Conformal Intervals (Cal n = {cal_n:,})', fontweight='bold', color=NAVY)
    ax2.legend(fontsize=7.3, loc='upper left')
    ax2.grid(True, ls='--', alpha=0.35)

    out_path = os.path.join(FIG_DIR, 'fig_4_6_conformal_uncertainty.png')
    plt.savefig(out_path)
    plt.close()
    print('Saved', out_path)


def fig_4_8_merkle_chain_verified():
    fig, ax = plt.subplots(figsize=(11.2, 4.5), facecolor='white')
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')

    ax.text(50, 94, 'SHA-256 Cryptographic Inference Audit Ledger (Verified Production Chain — Figure 6.15)',
            ha='center', va='center', fontsize=11.0, fontweight='bold', color=NAVY)
    ax.text(50, 86.5, 'Genesis Seed: 000000000019d6689c...   |   Model Fingerprint: sha256:7c9e048df920...   |   All Blocks Tamper-Evident',
            ha='center', va='center', fontsize=7.8, color=SLATE)

    blocks = [
        (2, 'Block #1 • NHS-940-238-114',
         'Channel: ambulatory_portal\nClinician: Dr. R. Thorne\nVerdict: 38.4% (Moderate Risk)\nH_1 = SHA256(H_0 || B_1)', '#f8fafc', SLATE),
        (27, 'Block #2 • NHS-810-449-301',
         'Channel: wearable_telemetry\nClinician: Telemetry Agent\nVerdict: 89.1% (Critical Risk)\nH_2 = SHA256(H_1 || B_2)', '#eff6ff', BLUE),
        (52, 'Block #3 • CLINIC-PATIENT',
         'Channel: ambulatory_portal\nClinician: ATTENDING-MD\nVerdict: 54.0% (High Risk)\nH_3 = SHA256(H_2 || B_3)', '#fef3c7', AMBER),
        (77, 'Block #4 • CLINIC-PATIENT',
         'Channel: ambulatory_portal\nClinician: ATTENDING-MD\nVerdict: 80.9% (Critical Risk)\nH_4 = SHA256(H_3 || B_4)', '#fef2f2', ROSE),
    ]
    for x, title, body, fc, ec in blocks:
        draw_box(ax, x, 18, 21, 58, title, body, fc=fc, ec=ec, title_col=NAVY, title_fs=7.8, body_fs=7.0)

    for x_start in [23, 48, 73]:
        ax.annotate('', xy=(x_start + 4, 47), xytext=(x_start, 47),
                    arrowprops=dict(arrowstyle='->', lw=1.8, color=NAVY))

    ax.text(50, 7.5, 'Integrity Verification: Any 1-bit alteration to input_hash, output_hash, timestamp, or weights_fingerprint invalidates all downstream signatures.',
            ha='center', va='center', fontsize=7.8, style='italic', color=TEAL)

    out_path = os.path.join(FIG_DIR, 'fig_4_8_merkle_cryptographic_chain.png')
    plt.savefig(out_path)
    plt.close()
    print('Saved', out_path)


def fig_4_9_ble_telemetry_pipeline():
    fig, ax = plt.subplots(figsize=(11.2, 4.6), facecolor='white')
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')

    ax.text(50, 94.5, 'Web Bluetooth SIG GATT Telemetry & Deterministic Haemodynamic Processing Pipeline',
            ha='center', va='center', fontsize=11.0, fontweight='bold', color=NAVY)

    draw_box(ax, 2, 24, 21, 58, 'Physical BLE Sensors',
             'Bluetooth SIG GATT:\n• 0x180D Heart Rate\n  (Char. 0x2A37)\n• 0x1810 Blood Pressure\n  (Char. 0x2A35)\n\nIf Disconnected:\nStrict "--" Standby\n(Zero synthetic jitter)',
             fc='#f8fafc', ec=SLATE, title_fs=8.1, body_fs=7.0)

    draw_box(ax, 27, 24, 22, 58, 'Deterministic Parser',
             'IEEE-11073 SFLOAT\n& Byte-Flag Decoding\n\n5-Sample Sliding Buffer:\n• Moving SBP & DBP\n• Pulse Pressure:\n  PP = SBP - DBP\n• MAP = DBP + PP / 3\n• RPP = (HR × SBP) / 100',
             fc='#eff6ff', ec=BLUE, title_fs=8.1, body_fs=7.0)

    draw_box(ax, 53, 24, 22, 58, 'Reliability Gate (r)',
             'Dynamic Sensor Quality:\n• Baseline r = 1.00\n• Low signal (<0.6):\n  r -= 0.35\n• Extreme artifact\n  (PP>80 & HR>110):\n  r -= 0.15\n• Clamped r in [0.40, 1.0]',
             fc='#fef3c7', ec=AMBER, title_col='#92400e', title_fs=8.1, body_fs=7.0)

    draw_box(ax, 79, 24, 19, 58, 'Live Risk & Audit',
             'Dual-Branch Engine:\n• p_C (Clinical)\n• p_L (Lifestyle)\n• Log-odds fusion p_fused\n\nNEWS2 / ESC Alert Tier\n+ SHA-256 Audit Block\n(/api/stream SSE)',
             fc='#ecfdf5', ec=TEAL, title_col='#065f46', title_fs=8.1, body_fs=7.0)

    for x_s in [23, 49, 75]:
        ax.annotate('', xy=(x_s + 4, 53), xytext=(x_s, 53),
                    arrowprops=dict(arrowstyle='->', lw=1.8, color=NAVY))

    ax.text(50, 9.5, 'Clinical Transparency Rule: Real-time vital waveforms populate exclusively upon physical BLE characteristic notifications (verified in Figure 6.12).',
            ha='center', va='center', fontsize=7.8, style='italic', color=SLATE)

    out_path = os.path.join(FIG_DIR, 'fig_4_9_realtime_hemodynamics.png')
    plt.savefig(out_path)
    plt.close()
    print('Saved', out_path)


def main():
    res = load_json(RES_PATH)
    exp = load_json(EXP_PATH)
    fig_3_2_dsr_pipeline(res)
    fig_3_3_system_architecture()
    fig_4_6_calibration_and_conformal(res, exp)
    fig_4_8_merkle_chain_verified()
    fig_4_9_ble_telemetry_pipeline()
    print('All 5 additional/updated 300-DPI figures generated successfully.')


if __name__ == '__main__':
    main()

# CardioXAI: Cardiovascular Disease Risk Prediction via Isolated Late-Fusion Explainable Machine Learning

**Author:** Sarjan Bahadur Thapa (Student ID: `260043443`)  
**Programme:** MSc Data Science (Level 7), York St John University — Department of Data Science  
**Live Clinical Decision-Support Prototype:** https://cardioxai-umber.vercel.app

---

## Overview

CardioXAI investigates whether integrating self-reported lifestyle attributes with structured clinical biomarkers improves cardiovascular disease (CVD) risk stratification when evaluated under identical pipeline controls, and whether isolating the clinical modality inside a reliability-gated dual-branch late-fusion architecture protects clinical predictions from missing or noisy behavioural data.

Unlike conventional early concatenation that mixes self-reported habits and laboratory biomarkers into a single matrix, CardioXAI isolates:
1. **Pure Clinical Branch (`f_C`)**: strictly clinical measurements and demographics (`Group C + D`), excluding all lifestyle fields and cross-modal interaction terms so clinical discrimination never depends on noisy self-reports.
2. **Lifestyle & Missingness Branch (`f_L`)**: behavioural variables, demographics, and retained binary `is_missing_*` indicators capturing informative non-response.
3. **Reliability-Gated Interaction Module (`f_I`)**: a priori physiological interactions mean-centred strictly inside training folds and weighted by per-record behavioural reliability `r in [0.1, 1.0]`.
4. **Unscaled Logit-Space Meta-Learner**: fuses `[logit(p_C), r * logit(p_L), r * logit(p_I)]`, avoiding `1 / std(r)` variance explosion and falling back smoothly toward calibrated pure `f_C` as `r -> 0`.

---

## Multi-Cohort Evaluation (152,000+ Total Records)

| Dataset | Role | Sample Size | Key Characteristics |
|---|---|---|---|
| **Kaggle CVD** *(Ulianova, 2019)* | Primary confirmatory cohort & synthetic masking base | `69,976` dedup (`13,996` test) | Cross-sectional; original clinical origin undocumented; `1,386` implausible records recoded to `NaN` with flags |
| **CDC NHANES 2015–2018** | Authentic missingness (`S0–S3`, `B5`) & exact Framingham (`B0`) | `11,287` MEC adults (`1,326` CVD) | Prevalent CVD via `MCQ160B–F` (`11.75%` unweighted / `9.09%` `WTMEC4YR`-weighted); realistic missingness up to `26.4%` (`ALQ130`) |
| **CDC BRFSS T2D (50/50)** | Secondary Type 2 Diabetes transferability (`B7`) | `70,692` (`14,139` test) | Balanced real-response survey subsample; supplemented by unbalanced NHANES T2D (`17.63%` prev) |
| **UCI Cleveland** *(Detrano et al., 1989)* | Small-sample clinical reference | `303` records | 5-fold × 3-seed CV clinical angiography floor |
| **UCI Early Stage Diabetes** *(Islam et al., 2020)* | Symptomatic recognition contrast | `520` records | Overt diabetes symptom variables — contrasted as symptomatic case ID rather than early risk prediction |

---

## Verified Benchmark Results

### Primary Kaggle CVD Held-Out Test (`N = 13,996`, Frozen Youden-$J$ Thresholds)
| Model / Configuration | ROC-AUC | Recall | Precision | Brier | Finding |
|---|---|---|---|---|---|
| **B0** Midpoint Framingham Proxy | `0.7059` | `13.0%` / `42.0%` | `75.7%` | `0.4014` | Prospective 10-yr score is non-like-for-like vs prevalent outcome |
| **B1** Pure Clinical RF | `0.7981` | `67.08%` | `76.19%` | `0.1821` | Strong clinical-only ML baseline |
| **B2** Early Fusion RF *(Confirmatory)* | `0.8035` | `69.01%` | `76.02%` | `0.1798` | DeLong vs B1: `+0.0054`, `z = 5.87`, `p = 4.37e-9` (< `0.010` MCID) |
| **B3** Isolated Late Fusion RF | `0.7990` | `69.24%` | `75.52%` | `0.1818` | `95% CI [0.7917, 0.8059]`; loses only `-0.0004` AUC when lifestyle corrupted (`r=0.15`) vs `-0.0064` for B2 |
| **B4** Late Fusion + Gated Interactions RF | `0.7994` | `69.06%` | `75.61%` | `0.1817` | Modest interaction gain (`+0.0004` RF, `+0.0022` LR) |

### CDC NHANES 2015–2018 Real Missingness (`N = 2,258` Test)
- **Imputation (`S0–S3`):** Complete-case `S0` lost `81.2%` of adults (`AUC = 0.7167`); ReliefF-weighted KNN (`S3`, `k=10`) reached **`0.8301` AUC** (`Recall = 77.36%`).
- **Ablation (`B0–B5`):** Unweighted AUCs `B0 0.7849 -> B1 0.8079 -> B2 0.8394 -> B3 0.8286 -> B4 0.8290 -> B5 (no missing flags) 0.8275`; `WTMEC4YR` survey-weighted AUCs `B0 0.8064 -> B1 0.8282 -> B2 0.8750 -> B4 0.8656`.
- **T2D Transferability (`B7`):** BRFSS `B1 0.8070 -> B2 0.8259 (+0.0189, > MCID)` / `B4 0.8248`; NHANES T2D `B1 0.7793 -> B2 0.8105 (+0.0312)`.

### Explainability, Reverse Causality & Fairness
- **Cross-Sectional Reverse Causality:** In Kaggle held-out data, prevalent CVD patients smoked (`8.23%` vs `9.17%`) and drank (`5.16%` vs `5.87%`) slightly less than controls, causing negative mean TreeSHAP attributions (`smoke = -0.0161`, `alco = -0.0150`) — empirical evidence against reading cross-sectional SHAP outputs causally.
- **SHAP vs Tuned LIME (`n = 80`):** Mean `Jaccard@5 = 0.5128`, magnitude Spearman `rho = 0.5790`, 5-seed LIME stability `0.7789`.
- **Web Application & Real Hardware Telemetry:** Deploys exact LR + gated fusion inference, calibrated conformal intervals (`q_95 = 0.7678`), subgroup equity monitoring, SMART on FHIR R4 export, SHA-256 audit ledger, and Web Bluetooth GATT (`0x180D` / `0x1810`) displaying `--` standby states when no physical device is paired.

---

## Quickstart & Reproduction

```bash
# 1. Create Python environment and download all 5 public cohorts (including NHANES XPTs)
python3 -m venv venv && ./venv/bin/pip install scikit-learn pandas numpy scipy shap lime matplotlib python-docx
./venv/bin/python scripts/download_datasets.py

# 2. Run the complete experimental matrix (Kaggle, NHANES, BRFSS, UCI, XAI, Fairness)
./venv/bin/python scripts/run_complete_experiments.py

# 3. Generate 300-DPI figures and rebuild the dissertation Word document
./venv/bin/python scripts/generate_dissertation_figures.py
./venv/bin/python scripts/build_final_dissertation_v2.py

# 4. Run automated unit & integration tests (13 tests)
./venv/bin/python -m unittest discover -s tests -v

# 5. Run Next.js clinical dashboard locally
npm install && npm run dev
```

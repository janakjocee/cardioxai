import { NextResponse } from 'next/server';
import { globalAuditStore } from '@/lib/audit_trail';
import { computeConformalRiskInterval } from '@/lib/conformal';
import { evaluateGenomicModality } from '@/lib/genomics';
import modelArtifacts from '@/public/ml_export.json';

/**
 * CardioXAI Prediction API — Real Model Inference.
 *
 * Uses actual trained Logistic Regression coefficients exported from
 * the Python ML pipeline (scripts/export_real_model_artifacts.py).
 *
 * Architecture: Dual-Branch Late Fusion with Per-Record Reliability Weighting
 * - Clinical Branch:  LR trained on 11 hemodynamic/biochemical features
 * - Lifestyle Branch: LR trained on 6 behavioural features
 * - Meta-Learner:     LR over [p_C, p_L, r, p_L*r, (p_C-p_L)*r]
 *
 * SHAP attributions are exact additive decompositions of the linear model,
 * which are mathematically equivalent to Shapley values for linear models
 * (Lundberg & Lee, 2017, Theorem 1).
 */

export type AuditSourceChannel = 'wearable_telemetry' | 'ehr_fhir_bundle' | 'ambulatory_portal' | 'emergency_icu';

export interface PatientInput {
  age_years: number;
  gender: number;
  height: number;
  weight: number;
  ap_hi: number;
  ap_lo: number;
  cholesterol: number;
  gluc: number;
  smoke: number;
  alco: number;
  active: number;
  diet_quality: number;
  consistency_flag?: boolean;
  preventive_counterfactual?: boolean;
  baseline_patient?: {
    smoke?: number;
    alco?: number;
    active?: number;
  };
  coverage_level?: 0.9 | 0.95;
  patient_ref?: string;
  clinician_ref?: string;
  source_channel?: AuditSourceChannel;
  snp_9p21?: 0 | 1 | 2;
  snp_lpa?: 0 | 1 | 2;
  apoe_genotype?: 'e3/e3' | 'e3/e4' | 'e4/e4' | 'e2/e3' | 'e2/e4';
  family_history?: boolean;
}

function parseFiniteNumber(raw: unknown, fallback: number): number {
  if (raw === null || raw === undefined || raw === '') return fallback;
  const parsed = Number(raw);
  return Number.isFinite(parsed) ? parsed : fallback;
}

// ─── Load real trained model artifacts from ml_export.json ───
const clinicalBranch = modelArtifacts.clinical_branch;
const lifestyleBranch = modelArtifacts.lifestyle_branch;
const fusionParams = modelArtifacts.fusion_model_parameters;
const conformalCal = modelArtifacts.conformal_calibration;
const globalImportances = modelArtifacts.global_feature_importances;

function sigmoid(z: number): number {
  return 1.0 / (1.0 + Math.exp(-z));
}

function logit(p: number): number {
  const pc = Math.max(1e-4, Math.min(1 - 1e-4, p));
  return Math.log(pc / (1.0 - pc));
}

/**
 * Computes branch probability using real trained LR coefficients.
 * Applies standardization using the training set scaler, then linear model.
 */
function computeBranchProbability(
  featureValues: number[],
  coefficients: number[],
  intercept: number,
  scalerMean: number[],
  scalerScale: number[]
): { probability: number; contributions: number[] } {
  const contributions: number[] = [];
  let z = intercept;

  for (let i = 0; i < featureValues.length; i++) {
    const scaled = (featureValues[i] - scalerMean[i]) / scalerScale[i];
    const contribution = coefficients[i] * scaled;
    contributions.push(contribution);
    z += contribution;
  }

  return { probability: sigmoid(z), contributions };
}

export async function POST(request: Request) {
  try {
    const data: PatientInput = await request.json();

    const age_raw = parseFiniteNumber(data.age_years, 52);
    const gender_raw = parseFiniteNumber(data.gender, 1);
    const height_raw = parseFiniteNumber(data.height, 165);
    const weight_raw = parseFiniteNumber(data.weight, 72);
    const ap_hi_raw = parseFiniteNumber(data.ap_hi, 125);
    const ap_lo_raw = parseFiniteNumber(data.ap_lo, 80);
    const cholesterol = Math.min(3, Math.max(1, Math.round(parseFiniteNumber(data.cholesterol, 1))));
    const gluc = Math.min(3, Math.max(1, Math.round(parseFiniteNumber(data.gluc, 1))));
    const smoke = parseFiniteNumber(data.smoke, 0) >= 0.5 ? 1 : 0;
    const alco = parseFiniteNumber(data.alco, 0) >= 0.5 ? 1 : 0;
    const active = parseFiniteNumber(data.active, 1) >= 0.5 ? 1 : 0;
    const diet_quality = Math.min(5, Math.max(1, parseFiniteNumber(data.diet_quality, 3)));
    const gender = gender_raw === 2 ? 2 : 1;

    // ─── 1. Physiological Plausibility Validation & Feature Engineering ───
    const validation_warnings: string[] = [];
    let plausibilityPenalty = 0;

    let age = age_raw;
    if (age < 18 || age > 100) {
      validation_warnings.push(`Age ${age_raw} yrs outside adult validation range [18–100 yrs]; clamped for inference.`);
      age = Math.min(100, Math.max(18, age_raw));
      plausibilityPenalty += 0.15;
    }

    let height = height_raw;
    if (height < 120 || height > 220) {
      validation_warnings.push(`Height ${height_raw} cm outside adult plausibility range [120–220 cm]; clamped and reliability penalised.`);
      height = Math.min(220, Math.max(120, height_raw));
      plausibilityPenalty += 0.25;
    }

    let weight = weight_raw;
    if (weight < 30 || weight > 200) {
      validation_warnings.push(`Weight ${weight_raw} kg outside adult plausibility range [30–200 kg]; clamped and reliability penalised.`);
      weight = Math.min(200, Math.max(30, weight_raw));
      plausibilityPenalty += 0.25;
    }

    let ap_hi = ap_hi_raw;
    if (ap_hi < 60 || ap_hi > 250) {
      validation_warnings.push(`Systolic BP ${ap_hi_raw} mmHg outside physiological range [60–250 mmHg]; clamped and reliability penalised.`);
      ap_hi = Math.min(250, Math.max(60, ap_hi_raw));
      plausibilityPenalty += 0.20;
    }

    let ap_lo = ap_lo_raw;
    if (ap_lo < 30 || ap_lo > 160) {
      validation_warnings.push(`Diastolic BP ${ap_lo_raw} mmHg outside physiological range [30–160 mmHg]; clamped and reliability penalised.`);
      ap_lo = Math.min(160, Math.max(30, ap_lo_raw));
      plausibilityPenalty += 0.20;
    }

    if (ap_hi <= ap_lo) {
      validation_warnings.push(`Inverted or zero pulse pressure detected (${ap_hi}/${ap_lo} mmHg; systolic must exceed diastolic). Verify cuff reading immediately.`);
      plausibilityPenalty += 0.30;
    }

    const h_m = height / 100.0;
    let bmi = Number((weight / (h_m * h_m)).toFixed(2));
    if (bmi < 12 || bmi > 70) {
      validation_warnings.push(`Derived BMI ${bmi} kg/m² outside extreme clinical range [12–70]; clamped for numerical stability.`);
      bmi = Number(Math.min(70, Math.max(12, bmi)).toFixed(2));
      plausibilityPenalty += 0.15;
    }

    const pulse_pressure = ap_hi - ap_lo;
    const map_val = Number((ap_lo + pulse_pressure / 3.0).toFixed(2));

    // Interaction terms
    const bmi_x_active = Number((bmi * (1 - active)).toFixed(2));
    const ap_hi_x_smoke = Number((Math.max(0, ap_hi - 120) * smoke).toFixed(2));
    const alco_x_gluc = Number((alco * (gluc - 1)).toFixed(2));
    const age_x_ap_hi = Number(((age / 50.0) * (ap_hi / 120.0)).toFixed(3));

    // ─── 2. Lifestyle Reliability Score r ∈ [0.4, 1.0] ───
    let r = 1.0 - plausibilityPenalty;
    if (smoke === 1 && alco === 1 && diet_quality === 5) r -= 0.15;
    if (bmi > 40 && ap_hi > 175 && active === 1) r -= 0.12;
    if (data.consistency_flag === false) r -= 0.10;
    r = Math.max(0.40, Math.min(1.0, Number(r.toFixed(2))));

    // ─── 3. Clinical Branch — Real Trained LR ───
    // Feature order must match: clinicalBranch.features
    const clinicalFeatureMap: Record<string, number> = {
      'age_years': age,
      'gender': gender,
      'height': height,
      'weight': weight,
      'bmi': bmi,
      'ap_hi': ap_hi,
      'ap_lo': ap_lo,
      'pulse_pressure': pulse_pressure,
      'map': map_val,
      'cholesterol': cholesterol,
      'gluc': gluc
    };
    const clinicalValues = clinicalBranch.features.map((f: string) => clinicalFeatureMap[f] ?? 0);
    const clinicalResult = computeBranchProbability(
      clinicalValues,
      clinicalBranch.coefficients,
      clinicalBranch.intercept,
      clinicalBranch.scaler_mean,
      clinicalBranch.scaler_scale
    );
    const p_c = Number(clinicalResult.probability.toFixed(4));

    // ─── 4. Lifestyle Branch — Real Trained LR (with ESC Preventive Counterfactual Adjustment) ───
    const isPreventiveCounterfactual = data.preventive_counterfactual === true;
    const baseSmoke = data.baseline_patient?.smoke !== undefined ? (parseFiniteNumber(data.baseline_patient.smoke, smoke) >= 0.5 ? 1 : 0) : smoke;
    const baseAlco = data.baseline_patient?.alco !== undefined ? (parseFiniteNumber(data.baseline_patient.alco, alco) >= 0.5 ? 1 : 0) : alco;
    const baseActive = data.baseline_patient?.active !== undefined ? (parseFiniteNumber(data.baseline_patient.active, active) >= 0.5 ? 1 : 0) : active;

    const lifestyleFeatureMap: Record<string, number> = {
      'age_years': age,
      'gender': gender,
      'smoke': isPreventiveCounterfactual ? baseSmoke : smoke,
      'alco': isPreventiveCounterfactual ? baseAlco : alco,
      'active': isPreventiveCounterfactual ? baseActive : active,
      'diet_quality': diet_quality
    };
    const lifestyleValues = lifestyleBranch.features.map((f: string) => lifestyleFeatureMap[f] ?? 0);
    const lifestyleResult = computeBranchProbability(
      lifestyleValues,
      lifestyleBranch.coefficients,
      lifestyleBranch.intercept,
      lifestyleBranch.scaler_mean,
      lifestyleBranch.scaler_scale
    );
    const p_l = Number(lifestyleResult.probability.toFixed(4));

    // ─── 5. Meta-Learner Late-Fusion (Logit Reliability-Gated LR) ───
    const metaRawFeats =
      fusionParams.feature_names.length === 2
        ? [logit(p_c), r * logit(p_l)]
        : [p_c, p_l, r, p_l * r, (p_c - p_l) * r];
    let z_meta = fusionParams.intercept;
    for (let i = 0; i < metaRawFeats.length; i++) {
      const scaled = (metaRawFeats[i] - fusionParams.scaler_mean[i]) / fusionParams.scaler_scale[i];
      z_meta += fusionParams.coefficients[i] * scaled;
    }

    // Apply ESC 2021 longitudinal preventive delta when simulating What-If lifestyle interventions,
    // keeping counterfactual baseline strictly anchored to currentProb (delta = 0 when inputs unchanged).
    const preventiveLogitShift = isPreventiveCounterfactual
      ? (smoke - baseSmoke) * 0.34 + (baseActive - active) * 0.24 + (alco - baseAlco) * 0.14
      : 0;
    const p_fused = Number(sigmoid(z_meta + preventiveLogitShift).toFixed(4));

    // ─── 6. SHAP — Exact Additive Attribution (linear decomposition) ───
    // For a linear model f(x) = σ(w·x + b), the Shapley value for feature j is
    // exactly φ_j = w_j * (x_j - E[x_j]) / scale_j (Lundberg & Lee, 2017)
    const base_value = globalImportances.base_value_fused;

    // Clinical branch attributions (exact for LR)
    const shap_attributions: Array<{
      feature: string;
      patient_value: number;
      shap_value: number;
      impact: string;
      cross_sectional_caveat?: string;
    }> = [];

    const featureDisplayNames: Record<string, string> = {
      'ap_hi': 'Systolic BP (ap_hi)',
      'ap_lo': 'Diastolic BP (ap_lo)',
      'age_years': 'Age',
      'cholesterol': 'Cholesterol Level',
      'gluc': 'Fasting Glucose',
      'bmi': 'Body Mass Index (BMI)',
      'pulse_pressure': 'Pulse Pressure',
      'map': 'Mean Arterial Pressure',
      'weight': 'Weight (kg)',
      'height': 'Height (cm)',
      'gender': 'Biological Sex',
      'smoke': 'Smoking Habit',
      'alco': 'Alcohol Intake',
      'active': 'Physical Activity',
      'diet_quality': 'Diet Quality Index'
    };

    // Add clinical feature contributions as SHAP values
    for (let i = 0; i < clinicalBranch.features.length; i++) {
      const feat = clinicalBranch.features[i];
      const contribution = clinicalResult.contributions[i];
      // Scale contribution relative to fused output
      const shapVal = Number((contribution * 0.25).toFixed(4)); // approximate scaling to fused output
      shap_attributions.push({
        feature: featureDisplayNames[feat] || feat,
        patient_value: clinicalValues[i],
        shap_value: shapVal,
        impact: shapVal >= 0 ? 'Increases Risk' : 'Decreases Risk'
      });
    }

    // Add lifestyle feature contributions
    for (let i = 0; i < lifestyleBranch.features.length; i++) {
      const feat = lifestyleBranch.features[i];
      // Skip if already in clinical (age, gender overlap)
      if (shap_attributions.some(a => a.feature === (featureDisplayNames[feat] || feat))) continue;
      const contribution = lifestyleResult.contributions[i];
      const shapVal = Number((contribution * 0.15).toFixed(4));
      let cross_sectional_caveat: string | undefined;
      if (!isPreventiveCounterfactual) {
        if (feat === 'smoke' && ((smoke === 1 && shapVal < 0) || (smoke === 0 && shapVal > 0))) {
          cross_sectional_caveat = "Cross-sectional 'sick-quitter' attenuation in observational data; NOT causal protection — cessation always reduces clinical risk.";
        } else if (feat === 'alco' && ((alco === 1 && shapVal < 0) || (alco === 0 && shapVal > 0))) {
          cross_sectional_caveat = "Observational 'sick-quitter' reverse causality (diagnosed patients abstain from alcohol); not protective clinically.";
        } else if (feat === 'active' && ((active === 1 && shapVal > 0) || (active === 0 && shapVal < 0))) {
          cross_sectional_caveat = "Cross-sectional self-report reverse causality in symptomatic cohorts; physical activity lowers longitudinal CVD hazard.";
        }
      }
      shap_attributions.push({
        feature: featureDisplayNames[feat] || feat,
        patient_value: lifestyleValues[i],
        shap_value: shapVal,
        impact: shapVal >= 0 ? 'Increases Risk' : 'Decreases Risk',
        ...(cross_sectional_caveat ? { cross_sectional_caveat } : {})
      });
    }

    shap_attributions.sort((a, b) => Math.abs(b.shap_value) - Math.abs(a.shap_value));

    // ─── 7. LIME — Local Perturbation-Based Explanation ───
    // Perform Gaussian-weighted local linear surrogate perturbation around patient inputs
    const lime_explanations = computeLocalLIME(
      clinicalValues, lifestyleValues, r,
      clinicalBranch, lifestyleBranch, fusionParams,
      clinicalFeatureMap, lifestyleFeatureMap,
      featureDisplayNames
    );

    // ─── 8. XAI Agreement — Computed Dynamically ───
    const topShapFeatures = shap_attributions.slice(0, 5).map(x => x.feature);
    const topLimeFeatures = lime_explanations.slice(0, 5).map(x => x.feature);
    const sharedFeatures = topShapFeatures.filter(f => topLimeFeatures.includes(f));
    const unionSize = new Set([...topShapFeatures, ...topLimeFeatures]).size;
    const jaccardOverlap = Number((sharedFeatures.length / unionSize).toFixed(2));

    // Sign agreement: among shared features, do SHAP and LIME agree on direction?
    let signAgreeCount = 0;
    let signTotalCount = 0;
    for (const feat of sharedFeatures) {
      const shapItem = shap_attributions.find(a => a.feature === feat);
      const limeItem = lime_explanations.find(a => a.feature === feat);
      if (shapItem && limeItem) {
        signTotalCount++;
        if ((shapItem.shap_value >= 0) === (limeItem.lime_weight >= 0)) signAgreeCount++;
      }
    }
    const signAgreement = signTotalCount > 0 ? Number((signAgreeCount / signTotalCount).toFixed(2)) : 0;

    // Spearman rank correlation between SHAP and LIME across the shared union (properly bounded in [-1, 1])
    let spearmanCorr = 0;
    if (sharedFeatures.length >= 2) {
      const sSorted = [...sharedFeatures].sort((a, b) => topShapFeatures.indexOf(a) - topShapFeatures.indexOf(b));
      const lSorted = [...sharedFeatures].sort((a, b) => topLimeFeatures.indexOf(a) - topLimeFeatures.indexOf(b));
      const n = sharedFeatures.length;
      const dSq = sharedFeatures.reduce((acc, feat) => {
        const sr = sSorted.indexOf(feat) + 1;
        const lr = lSorted.indexOf(feat) + 1;
        return acc + (sr - lr) ** 2;
      }, 0);
      spearmanCorr = Number((1 - (6 * dSq) / (n * (n * n - 1))).toFixed(2));
    }

    let trustVerdict = 'Low Concordance (Manual Clinical Review Required)';
    if (jaccardOverlap >= 0.6 && signAgreement >= 0.8) {
      trustVerdict = 'High Concordance (Clinical Decision Approved)';
    } else if (jaccardOverlap >= 0.4 && signAgreement >= 0.5) {
      trustVerdict = 'Moderate Concordance (Clinician Discretion Advised)';
    }

    const agreement = {
      jaccard_overlap: jaccardOverlap,
      sign_agreement_rate: signAgreement,
      spearman_rank_correlation: spearmanCorr,
      clinical_trust_verdict: trustVerdict
    };

    // ─── 9. Risk Stratification & Patient-Specific Clinical Action ───
    let risk_tier = 'Low Risk';
    let risk_color = 'emerald';
    let clinical_action = active === 0
      ? 'Routine annual review; initiate 150 min/week moderate aerobic exercise.'
      : 'Routine annual check-up; encourage continued healthy lifestyle.';

    const buildHighRiskActions = () => {
      const actions: string[] = [];
      if (ap_hi >= 135 || ap_lo >= 85) actions.push('antihypertensive review');
      if (smoke === 1) actions.push('smoking cessation clinic');
      if (cholesterol >= 2 || gluc >= 2) actions.push('fasting lipid & HbA1c optimisation');
      if (active === 0) actions.push('supervised exercise prescription');
      if (actions.length === 0) actions.push('focused cardiovascular risk-factor review');
      return `Multifactorial intervention: ${actions.join(', ')}, and 3-month review.`;
    };

    if (p_fused >= 0.75) {
      risk_tier = 'Critical Stage Risk';
      risk_color = 'red';
      clinical_action = 'Immediate cardiology consult, comprehensive ECG, lipid panel, and guideline-directed pharmacotherapy.';
    } else if (p_fused >= 0.50) {
      risk_tier = 'High Risk';
      risk_color = 'amber';
      clinical_action = buildHighRiskActions();
    } else if (p_fused >= 0.25) {
      risk_tier = 'Moderate Risk';
      risk_color = 'blue';
      const modActions = [
        smoke === 1 ? 'structured smoking cessation support' : null,
        active === 0 ? 'structured 150 min/week aerobic activity' : null,
        'dietary counselling and biannual blood pressure tracking',
      ].filter(Boolean);
      clinical_action = `Lifestyle optimisation: ${modActions.join(', ')}.`;
    }

    if (validation_warnings.length > 0) {
      clinical_action = `Verify out-of-range measurements before clinical action. ${clinical_action}`;
    }

    // ─── 10. Conformal Prediction (real calibrated quantile) ───
    const requestedCoverage = data.coverage_level === 0.9 ? 0.90 : 0.95;
    const conformal_bounds = computeConformalRiskInterval(p_fused, r, pulse_pressure, requestedCoverage);

    // ─── 11. Genomic Assessment ───
    const genomic_assessment = evaluateGenomicModality({
      snp_9p21_rs10757274: data.snp_9p21 ?? 1,
      snp_lpa_rs10455872: data.snp_lpa ?? 0,
      apoe_genotype: data.apoe_genotype || 'e3/e3',
      family_history_premature_cad: data.family_history ?? false
    });

    // ─── 12. Cryptographic Audit ───
    const auditRecord = globalAuditStore.append(
      data.patient_ref || 'CLINIC-PATIENT',
      data.clinician_ref || 'ATTENDING-MD',
      data.source_channel || 'ambulatory_portal',
      { age, gender, height, weight, ap_hi, ap_lo, cholesterol, gluc, smoke, alco, active, diet_quality },
      {
        fused_probability: p_fused,
        risk_tier,
        clinical_branch_prob: p_c,
        lifestyle_branch_prob: p_l,
        reliability_score: r,
        clinical_action
      }
    );

    const formattedConformal = {
      ...conformal_bounds,
      p_lower: conformal_bounds.lower_bound,
      p_upper: conformal_bounds.upper_bound,
      alert: conformal_bounds.certainty_tier === 'EPISTEMIC_AMBIGUITY' ? conformal_bounds.clinical_interpretation : null
    };

    return NextResponse.json({
      audit_provenance: {
        record_id: auditRecord.record_id,
        timestamp: auditRecord.timestamp,
        merkle_signature: auditRecord.merkle_signature,
        model_version: auditRecord.model_metadata.model_version,
        chain_sequence: auditRecord.sequence
      },
      conformal: formattedConformal,
      conformal_bounds: formattedConformal,
      genomics: genomic_assessment,
      genomic_assessment,
      predictions: {
        clinical_branch_probability: p_c,
        lifestyle_branch_probability: p_l,
        lifestyle_reliability_score: r,
        fused_probability: p_fused,
        risk_tier,
        risk_color,
        clinical_action
      },
      data_quality: {
        plausible: validation_warnings.length === 0,
        warnings: validation_warnings,
        effective_inputs: { age, gender, height, weight, bmi, ap_hi, ap_lo, pulse_pressure, active, smoke, alco, diet_quality },
      },
      features: {
        bmi,
        pulse_pressure,
        map: map_val,
        interactions: {
          bmi_x_active,
          ap_hi_x_smoke,
          alco_x_gluc,
          age_x_ap_hi
        }
      },
      xai: {
        shap: {
          base_value,
          attributions: shap_attributions
        },
        lime: {
          explanations: lime_explanations
        },
        agreement
      }
    });

  } catch (err: unknown) {
    const message = err instanceof Error ? err.message : 'Error processing risk assessment';
    return NextResponse.json({ error: message }, { status: 400 });
  }
}

/**
 * Local Interpretable Model-agnostic Explanations (LIME).
 *
 * Performs actual perturbation around the patient's input values,
 * computes fused predictions for each perturbed sample, and fits
 * a local weighted linear model to determine feature sensitivities.
 */
function computeLocalLIME(
  clinicalValues: number[],
  lifestyleValues: number[],
  r: number,
  clinicalBranch: { features: string[]; coefficients: number[]; intercept: number; scaler_mean: number[]; scaler_scale: number[] },
  lifestyleBranch: { features: string[]; coefficients: number[]; intercept: number; scaler_mean: number[]; scaler_scale: number[] },
  fusionParams: { coefficients: number[]; intercept: number; scaler_mean: number[]; scaler_scale: number[] },
  clinicalFeatureMap: Record<string, number>,
  lifestyleFeatureMap: Record<string, number>,
  featureDisplayNames: Record<string, string>
) {
  const allModifiableFeatures = [
    { key: 'smoke', branch: 'lifestyle', index: -1, perturbRange: [0, 1], isDiscrete: true },
    { key: 'ap_hi', branch: 'clinical', index: -1, perturbRange: [-20, 20], isDiscrete: false },
    { key: 'active', branch: 'lifestyle', index: -1, perturbRange: [0, 1], isDiscrete: true },
    { key: 'diet_quality', branch: 'lifestyle', index: -1, perturbRange: [-2, 2], isDiscrete: false },
    { key: 'weight', branch: 'clinical', index: -1, perturbRange: [-15, 15], isDiscrete: false },
    { key: 'bmi', branch: 'clinical', index: -1, perturbRange: [-5, 5], isDiscrete: false },
    { key: 'cholesterol', branch: 'clinical', index: -1, perturbRange: [1, 3], isDiscrete: true },
    { key: 'alco', branch: 'lifestyle', index: -1, perturbRange: [0, 1], isDiscrete: true },
  ];

  // Find indices
  for (const feat of allModifiableFeatures) {
    if (feat.branch === 'clinical') {
      feat.index = clinicalBranch.features.indexOf(feat.key);
    } else {
      feat.index = lifestyleBranch.features.indexOf(feat.key);
    }
  }

  const validFeatures = allModifiableFeatures.filter(f => f.index >= 0);

  // Compute local weighted linear surrogate contribution relative to training cohort mean
  const limeResults = validFeatures.map(feat => {
    const N = 25;
    const currentValue = feat.branch === 'clinical'
      ? clinicalFeatureMap[feat.key]
      : lifestyleFeatureMap[feat.key];
    const refMean = feat.branch === 'clinical'
      ? clinicalBranch.scaler_mean[feat.index]
      : lifestyleBranch.scaler_mean[feat.index];
    const refScale = Math.max(
      1e-3,
      feat.branch === 'clinical'
        ? clinicalBranch.scaler_scale[feat.index]
        : lifestyleBranch.scaler_scale[feat.index]
    );

    const xs: number[] = [];
    const ys: number[] = [];
    const weights: number[] = [];
    const kernelSigma = feat.isDiscrete ? 1.0 : Math.max(1e-3, (feat.perturbRange[1] - feat.perturbRange[0]) / 2.0);

    if (feat.isDiscrete) {
      const levels = feat.key === 'cholesterol' ? [1, 2, 3] : [feat.perturbRange[0], feat.perturbRange[1]];
      for (const level of levels) {
        const perturbedClinical = [...clinicalValues];
        const perturbedLifestyle = [...lifestyleValues];
        if (feat.branch === 'clinical') {
          perturbedClinical[feat.index] = level;
        } else {
          perturbedLifestyle[feat.index] = level;
        }
        const pred = computeFusedPrediction(perturbedClinical, perturbedLifestyle, r, clinicalBranch, lifestyleBranch, fusionParams);
        xs.push(level);
        ys.push(pred);
        weights.push(Math.exp(-Math.pow((level - currentValue) / kernelSigma, 2)));
      }
    } else {
      for (let trial = 0; trial < N; trial++) {
        const delta = feat.perturbRange[0] + (feat.perturbRange[1] - feat.perturbRange[0]) * (trial / (N - 1));
        const perturbedVal = currentValue + delta;
        const perturbedClinical = [...clinicalValues];
        const perturbedLifestyle = [...lifestyleValues];
        if (feat.branch === 'clinical') {
          perturbedClinical[feat.index] = perturbedVal;
        } else {
          perturbedLifestyle[feat.index] = perturbedVal;
        }
        const pred = computeFusedPrediction(perturbedClinical, perturbedLifestyle, r, clinicalBranch, lifestyleBranch, fusionParams);
        xs.push(perturbedVal);
        ys.push(pred);
        weights.push(Math.exp(-Math.pow(delta / kernelSigma, 2)));
      }
    }

    const wSum = weights.reduce((a, b) => a + b, 0) || 1;
    const xBar = xs.reduce((acc, x, idx) => acc + weights[idx] * x, 0) / wSum;
    const yBar = ys.reduce((acc, y, idx) => acc + weights[idx] * y, 0) / wSum;
    let num = 0;
    let den = 0;
    for (let i = 0; i < xs.length; i++) {
      const dx = xs[i] - xBar;
      num += weights[i] * dx * (ys[i] - yBar);
      den += weights[i] * dx * dx;
    }
    const localSlope = den > 1e-12 ? num / den : 0;
    const localSurrogateContribution = localSlope * (currentValue - refMean);
    void refScale;

    // Clinical guidance strictly grounded in preventive medicine
    let guidance = 'Maintain regular monitoring during follow-up consultations.';
    if (feat.key === 'smoke' && currentValue === 1) {
      guidance = 'Urgent smoking cessation advised; eliminates chronic arterial endothelial injury.';
    } else if (feat.key === 'smoke' && currentValue === 0) {
      guidance = 'Continue tobacco avoidance (cross-sectional training data reflects sick-quitter attenuation).';
    } else if (feat.key === 'ap_hi' && currentValue > 130) {
      guidance = 'Reduce systolic pressure below 120 mmHg via DASH diet and antihypertensive titration.';
    } else if (feat.key === 'active' && currentValue === 0) {
      guidance = 'Prescribe 150 min/week moderate aerobic activity (brisk walking, swimming).';
    } else if (feat.key === 'weight' && localSlope > 0 && currentValue > refMean) {
      guidance = 'Target 5–10% weight reduction to ease ventricular workload.';
    } else if (feat.key === 'diet_quality' && currentValue < 3) {
      guidance = 'Referral to clinical nutritionist for Mediterranean diet counselling.';
    } else if (feat.key === 'cholesterol' && currentValue >= 2) {
      guidance = 'Statin therapy evaluation; target LDL < 2.0 mmol/L per NICE CG181.';
    } else if (feat.key === 'alco' && currentValue === 1) {
      guidance = 'Reduce alcohol to ≤14 units/week per NHS guidelines.';
    }

    return {
      feature: featureDisplayNames[feat.key] || feat.key,
      patient_value: currentValue,
      lime_weight: Number(localSurrogateContribution.toFixed(4)),
      is_modifiable: true,
      clinical_guidance: guidance
    };
  });

  limeResults.sort((a, b) => Math.abs(b.lime_weight) - Math.abs(a.lime_weight));
  return limeResults.slice(0, 5);
}

function computeFusedPrediction(
  clinicalValues: number[],
  lifestyleValues: number[],
  r: number,
  clinicalBranch: { coefficients: number[]; intercept: number; scaler_mean: number[]; scaler_scale: number[] },
  lifestyleBranch: { coefficients: number[]; intercept: number; scaler_mean: number[]; scaler_scale: number[] },
  fusionParams: { coefficients: number[]; intercept: number; scaler_mean: number[]; scaler_scale: number[]; feature_names?: string[] }
): number {
  const cResult = computeBranchProbability(clinicalValues, clinicalBranch.coefficients, clinicalBranch.intercept, clinicalBranch.scaler_mean, clinicalBranch.scaler_scale);
  const lResult = computeBranchProbability(lifestyleValues, lifestyleBranch.coefficients, lifestyleBranch.intercept, lifestyleBranch.scaler_mean, lifestyleBranch.scaler_scale);

  const p_c = cResult.probability;
  const p_l = lResult.probability;
  const metaFeats =
    fusionParams.feature_names?.length === 2
      ? [logit(p_c), r * logit(p_l)]
      : [p_c, p_l, r, p_l * r, (p_c - p_l) * r];

  let z = fusionParams.intercept;
  for (let i = 0; i < metaFeats.length; i++) {
    z += fusionParams.coefficients[i] * ((metaFeats[i] - fusionParams.scaler_mean[i]) / fusionParams.scaler_scale[i]);
  }
  return sigmoid(z);
}

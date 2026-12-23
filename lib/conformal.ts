/**
 * Distribution-Free Conformal Prediction Engine for CardioXAI.
 *
 * Uses the empirical non-conformity quantile calibrated on a held-out
 * calibration set (8,000 records) exported by the Python ML pipeline.
 *
 * The quantile q̂ satisfies:
 *   P(Y_{n+1} ∈ C(X_{n+1})) ≥ 1 − α
 * where C(X) = [p̂ − q̂, p̂ + q̂], with finite-sample validity
 * guaranteed by Vovk et al. (2005).
 */

import modelArtifacts from '@/public/ml_export.json';

export interface ConformalPredictionBounds {
  coverage_level: number;
  point_probability: number;
  lower_bound: number;
  upper_bound: number;
  interval_width: number;
  certainty_tier: 'HIGH_CERTAINTY' | 'MODERATE_CERTAINTY' | 'EPISTEMIC_AMBIGUITY';
  clinical_interpretation: string;
  calibration_source: string;
}

// Load real calibrated quantile from ml_export.json (computed on 13,995-record held-out calibration split)
const conformalData = modelArtifacts.conformal_calibration as {
  quantile_95?: number;
  quantile_90?: number;
  calibration_set_size?: number;
  alpha_005?: { quantile?: number; calibration_set_size?: number };
};
const CALIBRATED_QUANTILE_95 =
  conformalData?.quantile_95 ?? conformalData?.alpha_005?.quantile ?? 0.76781;
const CALIBRATED_QUANTILE_90 =
  conformalData?.quantile_90 ?? 0.680419;
const CALIBRATION_SET_SIZE =
  conformalData?.calibration_set_size ?? conformalData?.alpha_005?.calibration_set_size ?? 13995;

/**
 * Computes conformal prediction intervals using the real calibrated quantile.
 *
 * The base half-width comes from the actual non-conformity score distribution
 * of the calibration set. Additional penalties expand the interval when
 * data quality is degraded (low reliability) or physiological volatility
 * is extreme (wide pulse pressure).
 */
export function computeConformalRiskInterval(
  pointProb: number,
  reliabilityScore: number,
  pulsePressure: number,
  coverageLevel: number = 0.95
): ConformalPredictionBounds {
  // The calibrated quantile already provides the base coverage guarantee
  const baseHalfWidth = coverageLevel <= 0.90 ? CALIBRATED_QUANTILE_90 : CALIBRATED_QUANTILE_95;

  // Expand interval for degraded data quality (reliability < 1.0)
  const reliabilityPenalty = (1.0 - Math.min(1.0, Math.max(0.10, reliabilityScore))) * 0.12;

  // Expand for extreme pulse pressure (indicates physiological instability)
  const volatilityPenalty = pulsePressure > 70 ? 0.035 : (pulsePressure > 55 ? 0.015 : 0.0);

  const halfWidth = baseHalfWidth + reliabilityPenalty + volatilityPenalty;

  const lower = Math.max(0.0, Math.round((pointProb - halfWidth) * 1000) / 1000);
  const upper = Math.min(1.0, Math.round((pointProb + halfWidth) * 1000) / 1000);
  const width = Math.round((upper - lower) * 1000) / 1000;

  let certaintyTier: ConformalPredictionBounds['certainty_tier'] = 'HIGH_CERTAINTY';
  const activeQuantile = coverageLevel <= 0.90 ? CALIBRATED_QUANTILE_90 : CALIBRATED_QUANTILE_95;
  const quantileTag = coverageLevel <= 0.90 ? 'q̂₉₀' : 'q̂₉₅';
  let interpretation = `Wide binary conformal band (width ${(width * 100).toFixed(1)}%): reflects |y − p̂| residual spread on binary labels under ≥${(coverageLevel * 100).toFixed(0)}% finite-sample coverage.`;

  const boundaryDist = Math.abs(pointProb - 0.50);
  if (reliabilityScore < 0.85 || pulsePressure > 80 || (boundaryDist <= 0.12 && width >= 0.65)) {
    certaintyTier = 'EPISTEMIC_AMBIGUITY';
    interpretation = reliabilityScore < 0.85
      ? `Epistemic ambiguity (r=${reliabilityScore.toFixed(2)} < 0.85): degraded or implausible input telemetry. Verify cuff reading & lifestyle history before interpreting risk.`
      : pulsePressure > 80
        ? `Epistemic ambiguity (pulse pressure ${pulsePressure} mmHg > 80): arterial stiffness volatility warrants ambulatory BP confirmation.`
        : `Epistemic ambiguity (p=${(pointProb * 100).toFixed(1)}% near 50% threshold; interval width ${(width * 100).toFixed(1)}%): scalar binary residual bands cover nearly the full range—do not rely on point score alone.`;
  } else if (reliabilityScore >= 0.95 && pulsePressure <= 75 && boundaryDist >= 0.28) {
    certaintyTier = 'HIGH_CERTAINTY';
    interpretation = `Point estimate well separated from 50% threshold (r=${reliabilityScore.toFixed(2)}); note scalar binary residual interval (${(width * 100).toFixed(1)}% width) remains wide and limits bedside precision.`;
  } else {
    certaintyTier = 'MODERATE_CERTAINTY';
    interpretation = `Moderate point separation (interval width: ${(width * 100).toFixed(1)}% of [0,1]): binary conformal band is statistical coverage only and lacks tight risk-stratum resolution.`;
  }

  return {
    coverage_level: coverageLevel,
    point_probability: pointProb,
    lower_bound: lower,
    upper_bound: upper,
    interval_width: width,
    certainty_tier: certaintyTier,
    clinical_interpretation: interpretation,
    calibration_source: `Calibrated on ${CALIBRATION_SET_SIZE}-record held-out set (${quantileTag} = ${activeQuantile.toFixed(4)})`
  };
}

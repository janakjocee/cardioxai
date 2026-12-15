import assert from 'node:assert/strict';

const BASE = process.env.CARDIOXAI_TEST_URL || 'http://127.0.0.1:3199';

async function postPredict(body) {
  const res = await fetch(`${BASE}/api/predict`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  assert.equal(res.status, 200, `POST /api/predict returned ${res.status}`);
  return res.json();
}

async function run() {
  // 1. active=0 must NOT coerce to 1
  const sedentary = await postPredict({
    age_years: 46, gender: 1, height: 162, weight: 68,
    ap_hi: 124, ap_lo: 80, cholesterol: 2, gluc: 1,
    smoke: 0, alco: 0, active: 0, diet_quality: 3,
  });
  assert.equal(sedentary.data_quality.effective_inputs.active, 0, 'active=0 must be preserved');
  assert.equal(sedentary.predictions.risk_tier, 'Moderate Risk', `Patient B preset should be Moderate Risk, got ${sedentary.predictions.risk_tier} (${sedentary.predictions.fused_probability})`);

  // 2. height=0 / weight=0 must be flagged & penalise r
  const zeroAnthro = await postPredict({
    age_years: 50, gender: 2, height: 0, weight: 0,
    ap_hi: 120, ap_lo: 80, cholesterol: 1, gluc: 1,
    smoke: 0, alco: 0, active: 1, diet_quality: 3,
  });
  assert.equal(zeroAnthro.data_quality.plausible, false, 'Zero height/weight must fail plausibility check');
  assert.ok(zeroAnthro.data_quality.warnings.length >= 2, 'Expected warnings for height=0 & weight=0');
  assert.ok(zeroAnthro.predictions.lifestyle_reliability_score <= 0.60, 'Reliability r must decay on missing/zero anthropometrics');

  // 3. Inverted BP (90/120) must fail plausibility & trigger EPISTEMIC_AMBIGUITY
  const invertedBp = await postPredict({
    age_years: 50, gender: 2, height: 175, weight: 75,
    ap_hi: 90, ap_lo: 120, cholesterol: 1, gluc: 1,
    smoke: 0, alco: 0, active: 1, diet_quality: 3,
  });
  assert.equal(invertedBp.data_quality.plausible, false, 'Inverted BP must fail plausibility check');
  assert.equal(invertedBp.conformal.certainty_tier, 'EPISTEMIC_AMBIGUITY', 'Inverted BP must flag EPISTEMIC_AMBIGUITY');

  // 4. Healthy Patient C gets HIGH_CERTAINTY and 90% coverage narrows interval vs 95%
  const healthy95 = await postPredict({
    age_years: 36, gender: 1, height: 168, weight: 62,
    ap_hi: 114, ap_lo: 76, cholesterol: 1, gluc: 1,
    smoke: 0, alco: 0, active: 1, diet_quality: 4, coverage_level: 0.95,
  });
  const healthy90 = await postPredict({
    age_years: 36, gender: 1, height: 168, weight: 62,
    ap_hi: 114, ap_lo: 76, cholesterol: 1, gluc: 1,
    smoke: 0, alco: 0, active: 1, diet_quality: 4, coverage_level: 0.90,
  });
  assert.equal(healthy95.conformal.certainty_tier, 'HIGH_CERTAINTY', `Expected HIGH_CERTAINTY for healthy Patient C, got ${healthy95.conformal.certainty_tier}`);
  assert.ok(healthy90.conformal.interval_width < healthy95.conformal.interval_width, '90% coverage interval must be narrower than 95%');

  // 5. Non-smoker high risk patient must NOT receive smoking cessation clinic instruction
  const nonSmokerHigh = await postPredict({
    age_years: 60, gender: 2, height: 172, weight: 88,
    ap_hi: 148, ap_lo: 92, cholesterol: 2, gluc: 2,
    smoke: 0, alco: 0, active: 0, diet_quality: 2,
  });
  assert.ok(
    !nonSmokerHigh.predictions.clinical_action.toLowerCase().includes('smoking cessation'),
    `Non-smoker received smoking cessation guidance: ${nonSmokerHigh.predictions.clinical_action}`
  );

  // 6. Counterfactual preventive simulation: Quit Smoking < Continue Smoking & Active < Sedentary
  const smokerBase = {
    age_years: 58, gender: 2, height: 170, weight: 88,
    ap_hi: 155, ap_lo: 96, cholesterol: 3, gluc: 2,
    smoke: 1, alco: 1, active: 0, diet_quality: 1,
  };
  const stdSmoker = await postPredict(smokerBase);
  const cfSame = await postPredict({
    ...smokerBase,
    preventive_counterfactual: true,
    baseline_patient: { smoke: 1, alco: 1, active: 0 },
  });
  assert.ok(Math.abs(cfSame.predictions.fused_probability - stdSmoker.predictions.fused_probability) < 1e-4, 'Unchanged counterfactual must match baseline probability');

  const cfQuitSmoking = await postPredict({
    ...smokerBase, smoke: 0,
    preventive_counterfactual: true,
    baseline_patient: { smoke: 1, alco: 1, active: 0 },
  });
  assert.ok(
    cfQuitSmoking.predictions.fused_probability < cfSame.predictions.fused_probability,
    `Quit smoking (${cfQuitSmoking.predictions.fused_probability}) must be lower risk than continuing (${cfSame.predictions.fused_probability})`
  );

  const cfExercise = await postPredict({
    ...smokerBase, active: 1,
    preventive_counterfactual: true,
    baseline_patient: { smoke: 1, alco: 1, active: 0 },
  });
  assert.ok(
    cfExercise.predictions.fused_probability < cfSame.predictions.fused_probability,
    `Active exercise (${cfExercise.predictions.fused_probability}) must be lower risk than sedentary (${cfSame.predictions.fused_probability})`
  );

  // 7. /.well-known/smart-configuration returns valid application/json without stale umber host
  const smartRes = await fetch(`${BASE}/.well-known/smart-configuration`);
  assert.equal(smartRes.status, 200);
  const contentType = smartRes.headers.get('content-type') || '';
  assert.ok(contentType.includes('application/json'), `Expected application/json for SMART config, got ${contentType}`);
  const smartJson = await smartRes.json();
  assert.ok(!JSON.stringify(smartJson).includes('cardioxai-umber'), 'Stale cardioxai-umber URL found in SMART config');
  assert.ok(smartJson.authorization_endpoint.endsWith('/api/smart/authorize'));

  // 8. Drift monitor reports deduplicated cohort size (not 2x 27,992)
  const driftRes = await fetch(`${BASE}/api/drift`);
  assert.equal(driftRes.status, 200);
  const driftData = await driftRes.json();
  const audited = driftData.driftSummary.total_inferences_audited;
  assert.ok(audited >= 13996 && audited < 20000, `Unexpected audited count (expected 13,996 + session count): ${audited}`);
  assert.ok(driftData.driftSummary.demographic_equity.age_disparity_delta > 0.05);

  console.log(`ALL 8 REGRESSION SUITES PASSED cleanly against ${BASE} (audited count=${audited})`);
}

run().catch((err) => {
  console.error('VERIFICATION FAILED:', err);
  process.exit(1);
});

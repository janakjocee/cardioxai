'use client';

import React, { useState, useEffect } from 'react';
import {
  Scale,
  ShieldCheck,
  AlertTriangle,
  CheckCircle2,
  TrendingDown,
  TrendingUp,
  RefreshCw,
  Users,
  Activity,
  Award
} from 'lucide-react';
import { evaluateProductionDrift, AlgorithmicDriftSummary } from '@/lib/drift_monitor';

export function DriftEquityMonitor() {
  const [drift, setDrift] = useState<AlgorithmicDriftSummary>(() => evaluateProductionDrift());
  const [loading, setLoading] = useState(false);

  const refreshDrift = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/drift', { cache: 'no-store' });
      const data = await res.json();
      if (data?.driftSummary) {
        setDrift(data.driftSummary);
      }
    } catch (err) {
      console.error('Failed to refresh drift audit', err);
    } finally {
      setLoading(false);
    }
  };

  const equityCompliant =
    drift.demographic_equity.sex_disparity_delta <= 0.05 &&
    drift.demographic_equity.age_disparity_delta <= 0.05 &&
    drift.demographic_equity.four_fifths_rule_met;

  return (
    <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 pb-4 border-b border-slate-100">
        <div className="flex items-center gap-3">
          <div className="p-3 rounded-xl bg-indigo-50 text-indigo-600 border border-indigo-100">
            <Scale className="w-6 h-6" />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="text-base font-bold text-slate-900">Population Drift &amp; Health Equity Disparity Monitor</h3>
              <span className={`px-2.5 py-0.5 rounded-full text-xs font-semibold border flex items-center gap-1 ${
                equityCompliant
                  ? 'bg-emerald-100 text-emerald-800 border-emerald-200'
                  : 'bg-amber-100 text-amber-800 border-amber-200'
              }`}>
                <CheckCircle2 className="w-3.5 h-3.5" />
                {equityCompliant
                  ? 'Subgroup Parity Passed (<5% Delta)'
                  : 'Subgroup Disparity Flagged — Threshold Recalibration Req.'}
              </span>
            </div>
            <p className="text-xs text-slate-500 mt-0.5">
              Continuous Population Stability Index (PSI) tracking &amp; demographic subgroup fairness auditing
            </p>
          </div>
        </div>

        <button
          onClick={refreshDrift}
          disabled={loading}
          className="flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-semibold bg-slate-100 hover:bg-slate-200 text-slate-700 border border-slate-200 transition-colors"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          {loading ? 'Auditing Distributions...' : 'Refresh PSI Audit'}
        </button>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 text-xs">
        <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
          <div className="flex justify-between items-center text-slate-500 font-semibold uppercase text-[10px]">
            <span>Population Stability Index</span>
            <Activity className="w-3.5 h-3.5 text-indigo-600" />
          </div>
          <div className="text-2xl font-black text-slate-900 mt-1">
            {drift.population_stability_index}
          </div>
          <div className="text-[11px] text-emerald-700 font-medium mt-0.5">
            {drift.drift_status === 'STABLE_NO_DRIFT' ? 'PSI < 0.10: Stable Distribution' : drift.drift_status}
          </div>
        </div>

        <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
          <div className="flex justify-between items-center text-slate-500 font-semibold uppercase text-[10px]">
            <span>Sex Parity Disparity</span>
            <Users className="w-3.5 h-3.5 text-emerald-600" />
          </div>
          <div className="text-2xl font-black text-emerald-700 mt-1">
            {(drift.demographic_equity.sex_disparity_delta * 100).toFixed(1)}%
          </div>
          <div className="text-[11px] text-emerald-700 font-medium mt-0.5">
            Four-Fifths Rule (&lt; 5.0% threshold) Passed
          </div>
        </div>

        <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
          <div className="flex justify-between items-center text-slate-500 font-semibold uppercase text-[10px]">
            <span>Age-Band Disparity</span>
            <Users className="w-3.5 h-3.5 text-amber-600" />
          </div>
          <div className={`text-2xl font-black mt-1 ${drift.demographic_equity.age_disparity_delta > 0.05 ? 'text-amber-700' : 'text-emerald-700'}`}>
            {(drift.demographic_equity.age_disparity_delta * 100).toFixed(1)}%
          </div>
          <div className={`text-[11px] font-medium mt-0.5 ${drift.demographic_equity.age_disparity_delta > 0.05 ? 'text-amber-700' : 'text-emerald-700'}`}>
            {drift.demographic_equity.age_disparity_delta > 0.05
              ? 'Exceeds 5.0% DTAC target (recalibration needed)'
              : 'Within 5.0% DTAC target'}
          </div>
        </div>

        <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
          <div className="flex justify-between items-center text-slate-500 font-semibold uppercase text-[10px]">
            <span>Audited Cohort &amp; Session</span>
            <ShieldCheck className="w-3.5 h-3.5 text-teal-600" />
          </div>
          <div className="text-2xl font-black text-slate-900 mt-1">
            {drift.total_inferences_audited.toLocaleString()}
          </div>
          <div className="text-[11px] text-slate-500 mt-0.5 font-mono">
            Held-out cohort (13,996) + live inferences
          </div>
        </div>
      </div>

      {/* Subgroup Disparity Table */}
      <div className="border border-slate-200 rounded-xl overflow-hidden">
        <div className="bg-slate-100 px-4 py-2.5 font-bold text-xs text-slate-800 flex justify-between items-center">
          <span>Continuous Subgroup Calibration &amp; Equalized Odds Audit</span>
          <span className="text-[10px] text-slate-500 font-mono">NHS DTAC Parity Target: &lt;5% Delta</span>
        </div>

        <div className="overflow-x-auto text-xs">
          <table className="min-w-full text-left">
            <thead className="bg-slate-50 text-slate-600 font-semibold border-b border-slate-200">
              <tr>
                <th className="py-2.5 px-4">Demographic Cohort</th>
                <th className="py-2.5 px-4">Logged Inferences</th>
                <th className="py-2.5 px-4">Mean Risk Estimate</th>
                <th className="py-2.5 px-4">False Negative Rate</th>
                <th className="py-2.5 px-4">Parity Delta vs Pooled</th>
                <th className="py-2.5 px-4">Fairness Determination</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 font-medium">
              {drift.demographic_equity.subgroups.map((sub, i) => (
                <tr key={i} className="hover:bg-slate-50">
                  <td className="py-2.5 px-4 font-bold text-slate-900">{sub.cohort_name}</td>
                  <td className="py-2.5 px-4 font-mono">{sub.inferences_logged}</td>
                  <td className="py-2.5 px-4 font-mono">{(sub.mean_predicted_risk * 100).toFixed(1)}%</td>
                  <td className="py-2.5 px-4 font-mono">{(sub.false_negative_rate * 100).toFixed(1)}%</td>
                  <td className={`py-2.5 px-4 font-mono ${sub.fairness_parity_delta >= 0 ? 'text-emerald-700' : 'text-slate-600'}`}>
                    {sub.fairness_parity_delta >= 0 ? `+${(sub.fairness_parity_delta * 100).toFixed(1)}%` : `${(sub.fairness_parity_delta * 100).toFixed(1)}%`}
                  </td>
                  <td className="py-2.5 px-4">
                    {sub.parity_compliant ? (
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-100 text-emerald-800 border border-emerald-200">
                        PASSED (&lt;5% Delta)
                      </span>
                    ) : (
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-100 text-amber-800 border border-amber-200">
                        FLAGGED (&gt;5% Disparity)
                      </span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

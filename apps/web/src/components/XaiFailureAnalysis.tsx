import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { get } from '../api/client'
import { jsonObject } from '../api/contracts'
import { Badge, Empty, Panel, QueryState, Stat } from './ui'

interface PatternRow {
  condition: string
  sample_count: number
  sufficient_sample: boolean
  failure_rate_pct: number | null
  ci_95_low_pct: number | null
  ci_95_high_pct: number | null
  mean_net_return_pct: number | null
}

export function XaiFailureAnalysis() {
  const [horizon, setHorizon] = useState<number>(1)

  const xaiQuery = useQuery({
    queryKey: ['xai-failure-analysis'],
    retry: false,
    refetchInterval: 60_000,
    queryFn: ({ signal }) => get('/nse-market/xai-failure-analysis', jsonObject, signal),
  })

  const doc = (xaiQuery.data?.data ?? {}) as Record<string, any>
  const horizons = (doc.horizons ?? {}) as Record<string, any>
  const hBucket = (horizons[`Horizon_${horizon}`] ?? {}) as Record<string, any>
  const explanations = Array.isArray(hBucket.explanations) ? hBucket.explanations : []
  const diagnoses = Array.isArray(hBucket.diagnoses) ? hBucket.diagnoses : []
  const patterns = Array.isArray(doc.failure_pattern_analysis)
    ? (doc.failure_pattern_analysis as PatternRow[])
    : []
  const catDist = (doc.failure_category_distribution ?? {}) as Record<string, number>
  const permImportance = ((doc.model_comparison_oos?.explainability ?? {})[`H${horizon}`]?.histgb_clf_perm_auc ?? []) as Array<Record<string, any>>
  const modelsOos = (doc.model_comparison_oos?.models_oos ?? []) as Array<Record<string, any>>
  const hModels = modelsOos.filter((m) => Number(m.horizon) === horizon)

  return (
    <section id="xai-failure-analysis">
      <Panel
        title="Explainable AI (XAI) & Prediction Failure Diagnosis"
        subtitle="Point-in-time feature attributions across 20 models, failure hypotheses, and confidence-bounded pattern analysis"
      >
        <div className="cohort-controls">
          <Badge tone="accent">DIAGNOSTIC XAI LAYER — PRODUCTION MODELS FROZEN</Badge>
          <Badge tone="warning">HYPOTHESES ONLY — NOT ESTABLISHED CAUSATION</Badge>
        </div>

        <div className="cohort-controls">
          <label>
            Horizon
            <select
              aria-label="XAI Analysis Horizon"
              value={horizon}
              onChange={(e) => setHorizon(Number(e.target.value))}
            >
              <option value={1}>H=1 (1 Session)</option>
              <option value={5}>H=5 (5 Sessions)</option>
              <option value={10}>H=10 (10 Sessions)</option>
              <option value={20}>H=20 (20 Sessions)</option>
            </select>
          </label>
        </div>

        <QueryState query={xaiQuery} label="Loading XAI and failure diagnostics">
          {doc.models_loaded ? (
            <>
              <div className="stat-grid">
                <Stat label="Models Explained" value={String(doc.models_loaded ?? 0)} />
                <Stat label="Matured Evaluated" value={String(doc.matured_evaluated_count ?? 0)} />
                <Stat label="Matured Losing" value={String(doc.matured_losing_count ?? 0)} />
                <Stat
                  label="Top Failure Category"
                  value={
                    Object.keys(catDist).length > 0
                      ? Object.entries(catDist).sort((a, b) => b[1] - a[1])[0].join(': ')
                      : 'None matured'
                  }
                />
              </div>

              {permImportance.length > 0 && (
                <div className="table-scroll">
                  <table className="candidate-table" aria-label="Global Permutation Feature Importance">
                    <thead>
                      <tr>
                        <th>Feature (H={horizon})</th>
                        <th>HistGB Permutation AUC Importance</th>
                        <th>Std</th>
                      </tr>
                    </thead>
                    <tbody>
                      {permImportance.slice(0, 6).map((f) => (
                        <tr key={String(f.feature)}>
                          <td><code>{String(f.feature)}</code></td>
                          <td>{Number(f.importance_mean).toFixed(6)}</td>
                          <td>±{Number(f.importance_std).toFixed(6)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              {hModels.length > 0 && (
                <div className="table-scroll">
                  <table className="candidate-table" aria-label="Model-Wise OOS Comparison">
                    <thead>
                      <tr>
                        <th>Model (H={horizon})</th>
                        <th>Task</th>
                        <th>AUC / R²</th>
                        <th>Brier / MAE</th>
                        <th>Rank IC</th>
                      </tr>
                    </thead>
                    <tbody>
                      {hModels.map((m) => (
                        <tr key={`${m.model}-${m.task}`}>
                          <td><strong>{String(m.model)}</strong></td>
                          <td>{String(m.task)}</td>
                          <td>{m.task === 'classification' ? m.roc_auc : m.r2}</td>
                          <td>{m.task === 'classification' ? m.brier_score : m.mae}</td>
                          <td>{m.rank_ic}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              {patterns.length > 0 && (
                <div className="table-scroll">
                  <table className="candidate-table" aria-label="Failure Pattern Analysis">
                    <thead>
                      <tr>
                        <th>Condition</th>
                        <th>Sample (n)</th>
                        <th>Failure Rate (95% Wilson CI)</th>
                        <th>Mean Net Return</th>
                      </tr>
                    </thead>
                    <tbody>
                      {patterns.map((p) => (
                        <tr key={p.condition}>
                          <td>{p.condition}</td>
                          <td>
                            {p.sample_count}{' '}
                            {!p.sufficient_sample && (
                              <Badge tone="warning">INSUFFICIENT SAMPLE (&lt;5)</Badge>
                            )}
                          </td>
                          <td>
                            {p.failure_rate_pct !== null
                              ? `${p.failure_rate_pct.toFixed(1)}% [${p.ci_95_low_pct}%, ${p.ci_95_high_pct}%]`
                              : 'N/A'}
                          </td>
                          <td>
                            {p.mean_net_return_pct !== null
                              ? `${p.mean_net_return_pct >= 0 ? '+' : ''}${p.mean_net_return_pct.toFixed(2)}%`
                              : 'N/A'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              {diagnoses.length > 0 ? (
                <div className="table-scroll">
                  <table className="candidate-table" aria-label="Losing Prediction Diagnoses">
                    <thead>
                      <tr>
                        <th>Security</th>
                        <th>Actual Net</th>
                        <th>Disagreement</th>
                        <th>Hypothesis Category</th>
                        <th>Supporting Evidence & Top Attributions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {diagnoses.slice(0, 10).map((d: Record<string, any>) => (
                        <tr key={`${d.instrument_key}-${d.signal_session}`}>
                          <td><strong>{String(d.symbol ?? d.instrument_key)}</strong></td>
                          <td>{Number(d.actual_net_return_pct).toFixed(2)}%</td>
                          <td>{Number(d.model_disagreement).toFixed(2)}</td>
                          <td><Badge tone="negative">{String(d.potential_failure_category)}</Badge></td>
                          <td>
                            <span>{(d.evidence ?? []).join(' ')}</span>
                            <span className="cell-secondary">
                              Neg:{' '}
                              {(d.largest_negative_contributions ?? [])
                                .map((c: Record<string, any>) => `${c.feature} (${c.contribution})`)
                                .join(', ') || 'None'}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <Empty title={`No matured losing predictions for H=${horizon}`}>
                  {explanations.length > 0
                    ? 'Predictions for this horizon are currently PENDING maturity.'
                    : 'No explanations recorded yet.'}
                </Empty>
              )}
            </>
          ) : (
            <Empty title="XAI analysis not yet generated">
              Run the isolated XAI engine after forward snapshots mature.
            </Empty>
          )}
        </QueryState>
      </Panel>
    </section>
  )
}

import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { get } from '../api/client'
import { jsonObject } from '../api/contracts'
import { Badge, Empty, Panel, QueryState, Stat } from './ui'

interface ExplanationItem {
  feature: string
  value: number
  impact_bps: number
  direction: string
}

interface RankedOpportunity {
  instrument_key: string
  symbol?: string
  session: string
  horizon_sessions: number
  latest_close: number
  recommendation_state?: string
  gate_reason?: string | null
  direction_probability: number
  net_positive_probability?: number
  expected_return: number
  net_expected_return?: number
  expected_return_pct: string
  net_expected_return_pct?: string
  risk_adjusted_net_score?: number
  model_agreement?: number
  models_agreeing?: string
  market_regime?: string
  annualized_volatility_pct?: number
  risk_classification?: string
  entry_reference?: number
  stop_loss?: number
  target_1?: number
  target_2?: number
  risk_reward_ratio?: number
  roundtrip_cost_bps?: number
  explanations?: ExplanationItem[]
}

const chartUrl = (key: string) => '/stocks/' + encodeURIComponent('upstox:' + key)

function stateTone(state?: string): 'positive' | 'warning' | 'negative' | 'accent' {
  if (state === 'BUY CANDIDATE') return 'positive'
  if (state === 'WATCH') return 'warning'
  if (state === 'AVOID') return 'negative'
  return 'accent'
}

export function AiRecommendations() {
  const [horizon, setHorizon] = useState<number>(5)
  const [listSize, setListSize] = useState<number>(5)
  const [stateFilter, setStateFilter] = useState<string>('ALL')

  const rankingsQuery = useQuery({
    queryKey: ['ai-model-rankings', horizon],
    retry: false,
    refetchInterval: 60_000,
    queryFn: ({ signal }) =>
      get(`/nse-market/models/rankings?horizon=${horizon}`, jsonObject, signal),
  })

  const modelsQuery = useQuery({
    queryKey: ['ai-model-metrics'],
    retry: false,
    queryFn: ({ signal }) => get('/nse-market/models', jsonObject, signal),
  })

  const payload = (rankingsQuery.data?.data ?? {}) as Record<string, any>
  const listKey = listSize === 5 ? 'top_5' : listSize === 10 ? 'top_10' : 'top_20'
  const baseRows: RankedOpportunity[] = Array.isArray(payload[listKey]) ? payload[listKey] : []
  const rawRows: RankedOpportunity[] = listSize === 15 ? baseRows.slice(0, 15) : baseRows
  const rows = stateFilter === 'ALL'
    ? rawRows
    : rawRows.filter((r) => (r.recommendation_state ?? 'WATCH') === stateFilter)

  const regime = payload.market_regime as Record<string, any> | undefined
  const stateCounts = payload.state_counts as Record<string, number> | undefined
  const metricsList = Array.isArray(modelsQuery.data?.data) ? (modelsQuery.data?.data as Record<string, any>[]) : []
  const horizonMetrics = metricsList.filter((m) => Number(m.horizon) === horizon)

  return (
    <section id="ai-recommendations">
      <Panel
        title="AI/ML Multi-Horizon Opportunity Rankings (Top 5 / 10 / 20)"
        subtitle="Ensemble predictions across 20 trained models, net of transaction costs, regime-aware & risk-adjusted"
      >
        <div className="cohort-controls">
          <Badge tone="warning">EXPERIMENTAL RESEARCH — NOT PROVEN PROFIT</Badge>
          {payload.is_stale && (
            <Badge tone="negative">
              STALE DATA ({String(payload.staleness_days ?? '?')}d old) — BUY CANDIDATES GATED
            </Badge>
          )}
        </div>

        <div className="cohort-controls">
          <label>
            Prediction Horizon
            <select
              aria-label="AI Prediction Horizon"
              value={horizon}
              onChange={(e) => setHorizon(Number(e.target.value))}
            >
              <option value={1}>1 Session (H=1)</option>
              <option value={5}>5 Sessions (H=5)</option>
              <option value={10}>10 Sessions (H=10)</option>
              <option value={20}>20 Sessions (H=20)</option>
            </select>
          </label>

          <label>
            Shortlist Size
            <select
              aria-label="AI Shortlist Size"
              value={listSize}
              onChange={(e) => setListSize(Number(e.target.value))}
            >
              <option value={5}>Top 5 Opportunities</option>
              <option value={10}>Top 10 Opportunities</option>
              <option value={15}>Top 15 Opportunities</option>
              <option value={20}>Top 20 Opportunities</option>
            </select>
          </label>

          <label>
            Decision State
            <select
              aria-label="Recommendation State Filter"
              value={stateFilter}
              onChange={(e) => setStateFilter(e.target.value)}
            >
              <option value="ALL">All States</option>
              <option value="BUY CANDIDATE">BUY CANDIDATE</option>
              <option value="WATCH">WATCH</option>
              <option value="AVOID">AVOID</option>
              <option value="INSUFFICIENT DATA">INSUFFICIENT DATA</option>
            </select>
          </label>
        </div>

        <div className="stat-grid">
          <Stat label="As-of Session" value={String(payload.as_of_session ?? 'Unavailable')} />
          <Stat label="Market Regime" value={String(regime?.regime ?? 'Unavailable')} />
          <Stat label="Scored Equities" value={String(payload.total_scored_securities ?? 0)} />
          <Stat
            label="BUY / WATCH / AVOID"
            value={
              stateCounts
                ? `${stateCounts['BUY CANDIDATE'] ?? 0} / ${stateCounts.WATCH ?? 0} / ${stateCounts.AVOID ?? 0}`
                : 'N/A'
            }
          />
        </div>

        <QueryState query={rankingsQuery} label="Loading AI/ML rankings">
          {rows.length > 0 ? (
            <div className="table-scroll">
              <table className="candidate-table" aria-label="AI/ML Top Ranked Opportunities">
                <thead>
                  <tr>
                    <th>Rank / Security</th>
                    <th>State</th>
                    <th>Net Return (Cost-Adj.)</th>
                    <th>Net Prob. / Agreement</th>
                    <th>Risk & Volatility</th>
                    <th>Entry / Stop / Targets</th>
                    <th>Why Selected (Top Features)</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((row, idx) => (
                    <tr key={row.instrument_key}>
                      <td>
                        <strong>
                          {idx + 1}.{' '}
                          <Link to={chartUrl(row.instrument_key)}>
                            {row.symbol ?? row.instrument_key.split('|').pop()}
                          </Link>
                        </strong>
                        <span className="cell-secondary">{row.instrument_key}</span>
                        <span className="cell-secondary">
                          Close ₹{row.latest_close} ({row.session})
                        </span>
                      </td>
                      <td>
                        <Badge tone={stateTone(row.recommendation_state)}>
                          {row.recommendation_state ?? 'WATCH'}
                        </Badge>
                        {row.gate_reason && (
                          <span className="cell-secondary">{row.gate_reason}</span>
                        )}
                      </td>
                      <td>
                        <strong>{row.net_expected_return_pct ?? row.expected_return_pct}</strong>
                        <span className="cell-secondary">
                          Gross: {row.expected_return_pct}
                        </span>
                        <span className="cell-secondary">
                          Cost: {row.roundtrip_cost_bps ?? 0} bps
                        </span>
                      </td>
                      <td>
                        <strong>
                          {((row.net_positive_probability ?? row.direction_probability) * 100).toFixed(1)}%
                        </strong>
                        <span className="cell-secondary">
                          Raw Dir: {(row.direction_probability * 100).toFixed(1)}%
                        </span>
                        <span className="cell-secondary">
                          Agreement: {row.models_agreeing ?? 'N/A'}
                        </span>
                      </td>
                      <td>
                        <Badge tone={row.risk_classification === 'HIGH' ? 'negative' : 'accent'}>
                          {row.risk_classification ?? 'MODERATE'}
                        </Badge>
                        <span className="cell-secondary">
                          Ann Vol: {row.annualized_volatility_pct ?? 'N/A'}%
                        </span>
                        <span className="cell-secondary">
                          Regime: {row.market_regime ?? 'N/A'}
                        </span>
                      </td>
                      <td>
                        <span>Entry: ₹{row.entry_reference ?? row.latest_close}</span>
                        <span className="cell-secondary">Stop: ₹{row.stop_loss ?? 'N/A'}</span>
                        <span className="cell-secondary">
                          T1: ₹{row.target_1 ?? 'N/A'} · T2: ₹{row.target_2 ?? 'N/A'}
                        </span>
                      </td>
                      <td>
                        {Array.isArray(row.explanations) && row.explanations.length > 0 ? (
                          row.explanations.map((ex) => (
                            <span className="cell-secondary" key={ex.feature}>
                              {ex.feature}: {ex.impact_bps >= 0 ? '+' : ''}
                              {ex.impact_bps} bps ({ex.direction})
                            </span>
                          ))
                        ) : (
                          <span className="cell-secondary">No attribution available</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <Empty title="No opportunities match this filter">
              Adjust the horizon or decision state filter, or run the daily pipeline after data catch-up.
            </Empty>
          )}
        </QueryState>

        {horizonMetrics.length > 0 && (
          <details>
            <summary>
              Model Performance for H={horizon} ({String(regime?.regime ?? 'Current Regime')})
            </summary>
            <div className="table-scroll">
              <table aria-label="Out-of-sample model metrics">
                <thead>
                  <tr>
                    <th>Model</th>
                    <th>Task</th>
                    <th>Dir / Balanced Acc</th>
                    <th>Rank IC</th>
                    <th>ROC AUC / RMSE</th>
                  </tr>
                </thead>
                <tbody>
                  {horizonMetrics.map((m, i) => (
                    <tr key={i}>
                      <td>{String(m.model)}</td>
                      <td>{String(m.task)}</td>
                      <td>
                        {m.balanced_accuracy !== undefined
                          ? `${(Number(m.balanced_accuracy) * 100).toFixed(2)}%`
                          : `${(Number(m.directional_accuracy ?? 0) * 100).toFixed(2)}%`}
                      </td>
                      <td>{Number(m.rank_ic ?? 0).toFixed(4)}</td>
                      <td>
                        {m.roc_auc !== undefined
                          ? `AUC ${Number(m.roc_auc).toFixed(4)}`
                          : `RMSE ${Number(m.rmse ?? 0).toFixed(4)}`}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        )}
      </Panel>
    </section>
  )
}

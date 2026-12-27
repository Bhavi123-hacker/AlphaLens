import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { get } from '../api/client'
import { jsonObject } from '../api/contracts'
import { Badge, Empty, Panel, QueryState, Stat } from './ui'

interface PortfolioBucket {
  top_k: number
  selected_count: number
  valid_count: number
  pending_count: number
  unavailable_count: number
  avg_gross_return_pct: number | null
  avg_net_return_pct: number | null
  median_net_return_pct: number | null
  hit_rate_pct: number | null
  net_portfolio_return_pct: number | null
  benchmark_net_return_pct: number | null
  excess_return_pct: number | null
}

interface ForwardOutcomeRow {
  rank?: number
  instrument_key: string
  symbol?: string
  recommendation_state?: string
  signal_session?: string
  exit_session?: string | null
  entry_close?: number | null
  exit_close?: number | null
  gross_return_pct?: number | null
  net_return_pct?: number | null
  outperformed_benchmark?: boolean | null
  status: string
  reason?: string | null
}

const chartUrl = (key: string) => '/stocks/' + encodeURIComponent('upstox:' + key)

function fmtPct(v: number | null | undefined): string {
  if (v === null || v === undefined) return 'Pending'
  return `${v >= 0 ? '+' : ''}${v.toFixed(2)}%`
}

export function ForwardPerformance() {
  const [horizon, setHorizon] = useState<number>(1)
  const [viewMode, setViewMode] = useState<'research_candidates' | 'buy_only'>('research_candidates')

  const perfQuery = useQuery({
    queryKey: ['forward-performance'],
    retry: false,
    refetchInterval: 60_000,
    queryFn: ({ signal }) => get('/nse-market/forward-performance', jsonObject, signal),
  })

  const doc = (perfQuery.data?.data ?? {}) as Record<string, any>
  const horizons = (doc.horizons ?? {}) as Record<string, any>
  const hBucket = (horizons[`Horizon_${horizon}`] ?? {}) as Record<string, any>
  const latest = (hBucket.latest_evaluation ?? null) as Record<string, any> | null
  const viewData = latest ? ((latest[viewMode] ?? {}) as Record<string, any>) : {}
  const portfolios = (viewData.portfolios ?? {}) as Record<string, PortfolioBucket>
  const outcomes = Array.isArray(viewData.outcomes) ? (viewData.outcomes as ForwardOutcomeRow[]) : []
  const bench = (latest?.benchmark ?? {}) as Record<string, any>
  const history = Array.isArray(hBucket.sequential_history) ? hBucket.sequential_history : []

  return (
    <section id="forward-performance">
      <Panel
        title="Daily Forward Recommendation Performance"
        subtitle="Immutable snapshot evaluation against authentic NSE closes, transaction costs, and equal-weighted universe benchmark"
      >
        <div className="cohort-controls">
          <Badge tone="warning">DIAGNOSTIC TRACKER — SINGLE-DAY RESULTS DO NOT PROVE PROFIT</Badge>
          <Badge tone="accent">SEPARATE FROM 126-DATE MODEL ACCEPTANCE</Badge>
        </div>

        <div className="cohort-controls">
          <label>
            Horizon
            <select
              aria-label="Forward Performance Horizon"
              value={horizon}
              onChange={(e) => setHorizon(Number(e.target.value))}
            >
              <option value={1}>H=1 (1 Session)</option>
              <option value={5}>H=5 (5 Sessions)</option>
              <option value={10}>H=10 (10 Sessions)</option>
              <option value={20}>H=20 (20 Sessions)</option>
            </select>
          </label>

          <label>
            Portfolio View
            <select
              aria-label="Forward Portfolio View"
              value={viewMode}
              onChange={(e) => setViewMode(e.target.value as 'research_candidates' | 'buy_only')}
            >
              <option value="research_candidates">Top-Ranked Research Candidates</option>
              <option value="buy_only">Actual BUY-Only Recommendations</option>
            </select>
          </label>
        </div>

        <QueryState query={perfQuery} label="Loading forward performance">
          {latest ? (
            <>
              <div className="stat-grid">
                <Stat label="Signal Session" value={String(latest.signal_session ?? 'N/A')} />
                <Stat label="Exit Session" value={String(latest.exit_session ?? 'Pending')} />
                <Stat
                  label="Evaluated Sessions"
                  value={String(hBucket.evaluated_sessions_count ?? 0)}
                />
                <Stat
                  label="Benchmark Net (Univ.)"
                  value={
                    bench.net_return_pct !== null && bench.net_return_pct !== undefined
                      ? `${fmtPct(bench.net_return_pct)} (${bench.universe_count ?? 0} stocks)`
                      : 'Pending'
                  }
                />
              </div>

              <div className="table-scroll">
                <table className="candidate-table" aria-label="Top 5 10 15 Forward Portfolio Comparison">
                  <thead>
                    <tr>
                      <th>Portfolio</th>
                      <th>Valid / Selected</th>
                      <th>Avg Net Return</th>
                      <th>Median Net</th>
                      <th>Hit Rate</th>
                      <th>Benchmark Net</th>
                      <th>Excess vs Bench</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(['top_5', 'top_10', 'top_15'] as const).map((k) => {
                      const b = portfolios[k]
                      if (!b) return null
                      return (
                        <tr key={k}>
                          <td><strong>{k.replace('_', ' ').toUpperCase()}</strong></td>
                          <td>
                            {b.valid_count} / {b.selected_count}
                            {b.pending_count > 0 && ` (${b.pending_count} pending)`}
                            {b.unavailable_count > 0 && ` (${b.unavailable_count} unavail.)`}
                          </td>
                          <td><strong>{fmtPct(b.avg_net_return_pct)}</strong></td>
                          <td>{fmtPct(b.median_net_return_pct)}</td>
                          <td>{b.hit_rate_pct !== null ? `${b.hit_rate_pct.toFixed(1)}%` : 'Pending'}</td>
                          <td>{fmtPct(b.benchmark_net_return_pct)}</td>
                          <td><strong>{fmtPct(b.excess_return_pct)}</strong></td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>

              {outcomes.length > 0 ? (
                <div className="table-scroll">
                  <table className="candidate-table" aria-label="Individual Forward Stock Outcomes">
                    <thead>
                      <tr>
                        <th>Rank / Stock</th>
                        <th>State</th>
                        <th>Entry → Exit</th>
                        <th>Gross / Net</th>
                        <th>Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {outcomes.map((row) => (
                        <tr key={`${row.instrument_key}-${row.rank ?? 0}`}>
                          <td>
                            <strong>
                              {row.rank ? `${row.rank}. ` : ''}
                              <Link to={chartUrl(row.instrument_key)}>
                                {row.symbol ?? row.instrument_key}
                              </Link>
                            </strong>
                            <span className="cell-secondary">{row.instrument_key}</span>
                          </td>
                          <td>{row.recommendation_state ?? 'N/A'}</td>
                          <td>
                            ₹{row.entry_close ?? 'N/A'} → {row.exit_close ? `₹${row.exit_close}` : 'Pending'}
                          </td>
                          <td>
                            {fmtPct(row.gross_return_pct)} / <strong>{fmtPct(row.net_return_pct)}</strong>
                          </td>
                          <td>
                            <Badge
                              tone={
                                row.status === 'EVALUATED'
                                  ? row.outperformed_benchmark
                                    ? 'positive'
                                    : 'accent'
                                  : 'warning'
                              }
                            >
                              {row.status}
                            </Badge>
                            {row.reason && <span className="cell-secondary">{row.reason}</span>}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <Empty title="No candidates in this view">
                  {viewMode === 'buy_only'
                    ? 'Zero BUY CANDIDATE signals were issued for this horizon/session; Top K is never padded with AVOID stocks.'
                    : 'No ranked candidates available.'}
                </Empty>
              )}

              {history.length > 1 && (
                <p className="cell-secondary">
                  Sequential evaluated sessions: {history.length} · Max Drawdown Top 5:{' '}
                  {hBucket.max_drawdown_pct?.top_5 ?? 'N/A'}%
                </p>
              )}
            </>
          ) : (
            <Empty title="No forward snapshots evaluated yet">
              Snapshots are created automatically after valid complete NSE sessions.
            </Empty>
          )}
        </QueryState>
      </Panel>
    </section>
  )
}

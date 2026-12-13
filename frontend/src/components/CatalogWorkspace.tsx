import { useCallback, useEffect, useMemo, useState } from 'react'
import { api } from '../lib/api'
import type {
  ComparisonView,
  Hypothesis,
  Incident,
  MetricDefinition,
  MetricValue,
  ValueType,
} from '../lib/catalogTypes'
import { fmtMoney, fmtNum, fmtPct } from '../lib/format'

type CatalogTab = 'incidents' | 'metrics' | 'compare' | 'hypotheses'

function formatCell(v: unknown, type?: string): string {
  if (v === null || v === undefined) return '—'
  if (typeof v === 'boolean') return v ? 'yes' : 'no'
  if (type === 'currency' && typeof v === 'number') return fmtMoney(v)
  if (type === 'percent' && typeof v === 'number') return fmtPct(v)
  if (typeof v === 'number') return fmtNum(v, 4)
  if (Array.isArray(v)) return v.join(', ')
  return String(v)
}

function statusTone(s?: string): string {
  if (s === 'confirmed') return 'text-terminal-up'
  if (s === 'estimate') return 'text-terminal-warn'
  if (s === 'hypothesis') return 'text-terminal-accent'
  return 'text-terminal-muted'
}

export function CatalogWorkspace() {
  const [tab, setTab] = useState<CatalogTab>('incidents')
  const [metrics, setMetrics] = useState<MetricDefinition[]>([])
  const [incidents, setIncidents] = useState<Incident[]>([])
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [detail, setDetail] = useState<Incident | null>(null)
  const [views, setViews] = useState<ComparisonView[]>([])
  const [hypotheses, setHypotheses] = useState<Hypothesis[]>([])
  const [compareKeys, setCompareKeys] = useState<string[]>([])
  const [compareIds, setCompareIds] = useState<number[]>([])
  const [compareRows, setCompareRows] = useState<
    { incident: Incident; values: Record<string, unknown>; meta: Record<string, { verification_status?: string }> }[]
  >([])
  const [error, setError] = useState<string | null>(null)
  const [metricForm, setMetricForm] = useState<{
    key: string
    name: string
    value_type: ValueType
    category: string
    description: string
    unit: string
    formula: string
    source: string
  }>({
    key: '',
    name: '',
    value_type: 'number',
    category: 'custom',
    description: '',
    unit: '',
    formula: '',
    source: '',
  })
  const [hypForm, setHypForm] = useState({
    title: '',
    body: '',
    analysis_mode: 'retrospective' as 'retrospective' | 'out_of_sample',
  })

  const reload = useCallback(async () => {
    setError(null)
    try {
      const [m, i, v, h] = await Promise.all([
        api.catalog.metrics(true),
        api.catalog.incidents(),
        api.catalog.views(),
        api.catalog.hypotheses(),
      ])
      setMetrics(m)
      setIncidents(i)
      setViews(v)
      setHypotheses(h)
      if (!selectedId && i[0]) setSelectedId(i[0].id)
      if (!compareKeys.length) {
        const def = v[0]?.metric_keys
        setCompareKeys(
          def?.length
            ? def
            : m
                .filter((x) =>
                  [
                    'ticker',
                    'baseline_price',
                    'peak_close',
                    'pct_appreciation',
                    'paper_entry_price',
                    'paper_exit_price',
                    'paper_unrealized_return_pct',
                    'manipulation_assessment',
                  ].includes(x.key),
                )
                .map((x) => x.key),
        )
      }
      if (!compareIds.length && i.length) setCompareIds(i.map((x) => x.id))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load catalog')
    }
  }, [selectedId, compareKeys.length, compareIds.length])

  useEffect(() => {
    void reload()
  }, [reload])

  useEffect(() => {
    if (!selectedId) {
      setDetail(null)
      return
    }
    void api.catalog.incident(selectedId).then(setDetail).catch((e) => setError(String(e)))
  }, [selectedId])

  const runCompare = async () => {
    const res = await api.catalog.compare(compareIds, compareKeys)
    setCompareRows(res.rows)
  }

  useEffect(() => {
    if (tab === 'compare' && compareIds.length && compareKeys.length) {
      void runCompare().catch((e) => setError(String(e)))
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tab, compareIds.join(','), compareKeys.join(',')])

  const metricsByCategory = useMemo(() => {
    const map = new Map<string, MetricDefinition[]>()
    for (const m of metrics.filter((x) => !x.archived)) {
      const list = map.get(m.category) || []
      list.push(m)
      map.set(m.category, list)
    }
    return [...map.entries()]
  }, [metrics])

  const activeMetrics = metrics.filter((m) => !m.archived)

  return (
    <div className="app-shell flex min-h-0 flex-1 flex-col">
      <div className="panel-surface flex items-center gap-1 border-b border-terminal-border px-3">
        {(
          [
            ['incidents', 'Incidents'],
            ['metrics', 'Metrics'],
            ['compare', 'Compare'],
            ['hypotheses', 'Hypotheses'],
          ] as const
        ).map(([id, label]) => (
          <button
            key={id}
            type="button"
            onClick={() => setTab(id)}
            className={`relative px-3 py-2.5 text-xs font-semibold tracking-wide ${
              tab === id
                ? 'text-terminal-accent'
                : 'text-terminal-muted hover:text-terminal-fg'
            }`}
          >
            {label}
            <span
              className={`absolute inset-x-2 bottom-0 h-[2px] origin-left bg-terminal-accent transition-transform duration-300 ${
                tab === id ? 'scale-x-100' : 'scale-x-0'
              }`}
            />
          </button>
        ))}
        <span className="ml-auto text-[10px] text-terminal-muted">
          Extensible EAV catalog · null ≠ 0 · no auto-manipulation labels
        </span>
      </div>

      {error && (
        <div className="border-b border-terminal-down/30 bg-terminal-down/10 px-3 py-1.5 text-xs text-terminal-down">
          {error}
        </div>
      )}

      {tab === 'incidents' && (
        <div className="grid min-h-0 flex-1 grid-cols-[280px_1fr]">
          <aside className="panel-surface overflow-y-auto border-r border-terminal-border">
            {incidents.map((inc) => (
              <button
                key={inc.id}
                type="button"
                onClick={() => setSelectedId(inc.id)}
                className={`block w-full border-b border-terminal-border/50 px-3 py-2.5 text-left hover:bg-terminal-elevated ${
                  selectedId === inc.id ? 'row-active bg-terminal-elevated' : ''
                }`}
              >
                <div className="font-display text-sm font-bold tracking-wide">{inc.ticker}</div>
                <div className="truncate text-[11px] text-terminal-muted">{inc.title}</div>
                <div className="mt-0.5 text-[10px] uppercase tracking-[0.12em] text-terminal-warn">
                  {inc.status}
                </div>
              </button>
            ))}
          </aside>

          <div className="min-h-0 overflow-y-auto bg-terminal-elevated/35 p-5">
            {!detail ? (
              <p className="text-sm text-terminal-muted">Select an incident</p>
            ) : (
              <>
                <div className="mb-5">
                  <h2 className="font-display text-xl font-extrabold tracking-tight">{detail.title}</h2>
                  <p className="text-xs text-terminal-muted">
                    {detail.company_name} · {detail.spike_start || '?'} → {detail.spike_end || '?'}
                  </p>
                  <p className="mt-2 max-w-3xl text-sm leading-relaxed text-terminal-fg/85">
                    {detail.notes}
                  </p>
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {(detail.tags || []).map((t) => (
                      <span
                        key={t}
                        className="border border-terminal-border bg-terminal-panel px-1.5 py-0.5 text-[10px] text-terminal-muted"
                      >
                        {t}
                      </span>
                    ))}
                  </div>
                </div>

                {metricsByCategory.map(([cat, list]) => (
                  <section key={cat} className="mb-6">
                    <h3 className="mb-2 font-display text-[11px] font-bold uppercase tracking-[0.14em] text-terminal-muted">
                      {cat.replaceAll('_', ' ')}
                    </h3>
                    <div className="overflow-x-auto border border-terminal-border bg-terminal-panel/80">
                      <table className="w-full text-left text-[13px] leading-snug">
                        <thead className="bg-terminal-elevated text-[11px] uppercase tracking-[0.08em] text-terminal-muted">
                          <tr>
                            <th className="px-2.5 py-2">Metric</th>
                            <th className="px-2.5 py-2">Value</th>
                            <th className="px-2.5 py-2">Status</th>
                            <th className="px-2.5 py-2">Confidence</th>
                            <th className="px-2.5 py-2">Notes / source</th>
                          </tr>
                        </thead>
                        <tbody>
                          {list.map((m) => {
                            const mv: MetricValue | undefined = detail.metrics?.[m.key]
                            return (
                              <tr
                                key={m.key}
                                className="border-t border-terminal-border/50 align-top hover:bg-terminal-elevated/40"
                              >
                                <td className="px-2.5 py-2">
                                  <div className="font-medium text-terminal-fg">{m.name}</div>
                                  <div className="mt-0.5 text-[11px] text-terminal-muted">
                                    {m.key}
                                    {m.value_type === 'calculated' ? ' · calc' : ''}
                                  </div>
                                </td>
                                <td className="table-num px-2.5 py-2 text-[14px] font-semibold text-terminal-fg">
                                  {formatCell(mv?.value, m.value_type)}
                                  {m.unit ? (
                                    <span className="ml-1 text-[12px] font-normal text-terminal-muted">
                                      {m.unit}
                                    </span>
                                  ) : null}
                                </td>
                                <td className={`px-2.5 py-2 text-[12px] ${statusTone(mv?.verification_status)}`}>
                                  {mv?.verification_status || 'missing'}
                                </td>
                                <td className="px-2.5 py-2 text-[12px] text-terminal-muted">
                                  {mv?.confidence || 'unknown'}
                                </td>
                                <td className="px-2.5 py-2 text-[12px] leading-relaxed text-terminal-muted">
                                  <div>{mv?.notes || m.description}</div>
                                  {mv?.source_url ? (
                                    <a
                                      className="text-terminal-accent hover:underline"
                                      href={mv.source_url}
                                      target="_blank"
                                      rel="noreferrer"
                                    >
                                      source
                                    </a>
                                  ) : null}
                                  {mv?.available_at ? (
                                    <div className="text-[10px]">available {mv.available_at}</div>
                                  ) : null}
                                </td>
                              </tr>
                            )
                          })}
                        </tbody>
                      </table>
                    </div>
                  </section>
                ))}
              </>
            )}
          </div>
        </div>
      )}

      {tab === 'metrics' && (
        <div className="grid min-h-0 flex-1 grid-cols-[340px_1fr] overflow-hidden">
          <form
            className="space-y-2 overflow-y-auto border-r border-terminal-border bg-terminal-panel p-3"
            onSubmit={(e) => {
              e.preventDefault()
              void api.catalog
                .createMetric(metricForm)
                .then(() => {
                  setMetricForm({
                    key: '',
                    name: '',
                    value_type: 'number',
                    category: 'custom',
                    description: '',
                    unit: '',
                    formula: '',
                    source: '',
                  })
                  return reload()
                })
                .catch((err) => setError(String(err)))
            }}
          >
            <div className="text-[10px] font-semibold uppercase tracking-wider text-terminal-muted">
              New custom metric
            </div>
            <input
              className="field"
              placeholder="key (snake_case)"
              value={metricForm.key}
              onChange={(e) => setMetricForm({ ...metricForm, key: e.target.value })}
              required
            />
            <input
              className="field"
              placeholder="Display name"
              value={metricForm.name}
              onChange={(e) => setMetricForm({ ...metricForm, name: e.target.value })}
              required
            />
            <select
              className="field"
              value={metricForm.value_type}
              onChange={(e) =>
                setMetricForm({ ...metricForm, value_type: e.target.value as ValueType })
              }
            >
              {(
                [
                  'number',
                  'percent',
                  'currency',
                  'date',
                  'duration',
                  'boolean',
                  'text',
                  'select',
                  'multi_select',
                  'calculated',
                ] as ValueType[]
              ).map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
            <input
              className="field"
              placeholder="category"
              value={metricForm.category}
              onChange={(e) => setMetricForm({ ...metricForm, category: e.target.value })}
            />
            <input
              className="field"
              placeholder="unit"
              value={metricForm.unit}
              onChange={(e) => setMetricForm({ ...metricForm, unit: e.target.value })}
            />
            <textarea
              className="field min-h-16"
              placeholder="description"
              value={metricForm.description}
              onChange={(e) => setMetricForm({ ...metricForm, description: e.target.value })}
            />
            <input
              className="field"
              placeholder="formula e.g. ({a}-{b})/{a}*100"
              value={metricForm.formula}
              onChange={(e) => setMetricForm({ ...metricForm, formula: e.target.value })}
            />
            <input
              className="field"
              placeholder="source"
              value={metricForm.source}
              onChange={(e) => setMetricForm({ ...metricForm, source: e.target.value })}
            />
            <button
              type="submit"
              className="w-full rounded bg-terminal-accent/20 px-2 py-2 text-xs text-terminal-accent hover:bg-terminal-accent/30"
            >
              Add metric (applies to all incidents)
            </button>
            <p className="text-[10px] leading-relaxed text-terminal-muted">
              New definitions appear on every incident. Historical values stay null until filled —
              never auto-zeroed.
            </p>
          </form>

          <div className="overflow-y-auto p-3">
            <table className="w-full text-left text-xs">
              <thead className="sticky top-0 bg-terminal-panel text-[10px] uppercase text-terminal-muted">
                <tr>
                  <th className="px-2 py-1">Order</th>
                  <th className="px-2 py-1">Key</th>
                  <th className="px-2 py-1">Name</th>
                  <th className="px-2 py-1">Type</th>
                  <th className="px-2 py-1">Category</th>
                  <th className="px-2 py-1">Actions</th>
                </tr>
              </thead>
              <tbody>
                {metrics.map((m, idx) => (
                  <tr key={m.id} className="border-t border-terminal-border/50">
                    <td className="px-2 py-1 font-mono text-terminal-muted">{m.sort_order}</td>
                    <td className="px-2 py-1 font-mono">{m.key}</td>
                    <td className="px-2 py-1">
                      {m.name}
                      {m.archived ? (
                        <span className="ml-1 text-terminal-warn">(archived)</span>
                      ) : null}
                    </td>
                    <td className="px-2 py-1">{m.value_type}</td>
                    <td className="px-2 py-1">{m.category}</td>
                    <td className="space-x-2 px-2 py-1">
                      <button
                        type="button"
                        className="text-terminal-muted hover:text-terminal-fg"
                        disabled={idx === 0}
                        onClick={() => {
                          const ids = metrics.map((x) => x.id)
                          ;[ids[idx - 1], ids[idx]] = [ids[idx], ids[idx - 1]]
                          void api.catalog.reorderMetrics(ids).then(setMetrics)
                        }}
                      >
                        ↑
                      </button>
                      <button
                        type="button"
                        className="text-terminal-muted hover:text-terminal-fg"
                        disabled={idx === metrics.length - 1}
                        onClick={() => {
                          const ids = metrics.map((x) => x.id)
                          ;[ids[idx + 1], ids[idx]] = [ids[idx], ids[idx + 1]]
                          void api.catalog.reorderMetrics(ids).then(setMetrics)
                        }}
                      >
                        ↓
                      </button>
                      <button
                        type="button"
                        className="text-terminal-warn hover:underline"
                        onClick={() =>
                          void api.catalog
                            .updateMetric(m.id, { archived: !m.archived })
                            .then(() => reload())
                        }
                      >
                        {m.archived ? 'Restore' : 'Archive'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'compare' && (
        <div className="flex min-h-0 flex-1 flex-col gap-2 overflow-hidden p-3">
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span className="text-terminal-muted">Incidents:</span>
            {incidents.map((inc) => (
              <label key={inc.id} className="inline-flex items-center gap-1">
                <input
                  type="checkbox"
                  checked={compareIds.includes(inc.id)}
                  onChange={(e) =>
                    setCompareIds((prev) =>
                      e.target.checked
                        ? [...prev, inc.id]
                        : prev.filter((x) => x !== inc.id),
                    )
                  }
                />
                <span className="font-mono">{inc.ticker}</span>
              </label>
            ))}
            <button
              type="button"
              className="ml-auto rounded border border-terminal-border px-2 py-1 hover:bg-terminal-elevated"
              onClick={() => {
                const name = window.prompt('View name', 'My comparison')
                if (!name) return
                void api.catalog
                  .saveView({
                    name,
                    metric_keys: compareKeys,
                    incident_ids: compareIds,
                    sort: {},
                    filters: {},
                  })
                  .then(() => reload())
              }}
            >
              Save view
            </button>
            <a
              className="rounded border border-terminal-border px-2 py-1 hover:bg-terminal-elevated"
              href={api.catalog.exportUrl('csv', compareIds, compareKeys)}
            >
              Export CSV
            </a>
            <a
              className="rounded border border-terminal-border px-2 py-1 hover:bg-terminal-elevated"
              href={api.catalog.exportUrl('json', compareIds, compareKeys)}
            >
              Export JSON
            </a>
          </div>

          {views.length > 0 && (
            <div className="flex flex-wrap gap-1 text-[11px]">
              <span className="text-terminal-muted">Saved:</span>
              {views.map((v) => (
                <button
                  key={v.id}
                  type="button"
                  className="rounded bg-terminal-elevated px-2 py-0.5 hover:bg-terminal-border"
                  onClick={() => {
                    setCompareKeys(v.metric_keys)
                    setCompareIds(v.incident_ids.length ? v.incident_ids : incidents.map((i) => i.id))
                  }}
                >
                  {v.name}
                </button>
              ))}
            </div>
          )}

          <div className="flex max-h-24 flex-wrap gap-1 overflow-y-auto text-[11px]">
            {activeMetrics.map((m) => (
              <label
                key={m.key}
                className={`cursor-pointer rounded border px-1.5 py-0.5 ${
                  compareKeys.includes(m.key)
                    ? 'border-terminal-accent/50 bg-terminal-accent/10'
                    : 'border-terminal-border text-terminal-muted'
                }`}
              >
                <input
                  type="checkbox"
                  className="mr-1"
                  checked={compareKeys.includes(m.key)}
                  onChange={(e) =>
                    setCompareKeys((prev) =>
                      e.target.checked
                        ? [...prev, m.key]
                        : prev.filter((k) => k !== m.key),
                    )
                  }
                />
                {m.name}
              </label>
            ))}
          </div>

          <div className="min-h-0 flex-1 overflow-auto rounded border border-terminal-border">
            <table className="w-full text-left text-[13px]">
              <thead className="sticky top-0 bg-terminal-elevated text-[11px] uppercase tracking-[0.06em] text-terminal-muted">
                <tr>
                  <th className="px-2.5 py-2">Incident</th>
                  {compareKeys.map((k) => (
                    <th key={k} className="px-2.5 py-2 font-medium">
                      {k}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {compareRows.map((row) => (
                  <tr key={row.incident.id} className="border-t border-terminal-border/50">
                    <td className="px-2.5 py-2">
                      <div className="font-semibold">{row.incident.ticker}</div>
                      <div className="max-w-[180px] truncate text-[11px] text-terminal-muted">
                        {row.incident.title}
                      </div>
                    </td>
                    {compareKeys.map((k) => {
                      const type = metrics.find((m) => m.key === k)?.value_type
                      return (
                        <td key={k} className="table-num px-2.5 py-2 text-[14px] font-semibold">
                          <span className={statusTone(row.meta[k]?.verification_status)}>
                            {formatCell(row.values[k], type)}
                          </span>
                        </td>
                      )
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="text-[10px] text-terminal-muted">
            Include both winning and losing shorts to reduce selection bias. Missing cells stay empty
            (null), never zero-filled.
          </p>
        </div>
      )}

      {tab === 'hypotheses' && (
        <div className="grid min-h-0 flex-1 grid-cols-[360px_1fr] overflow-hidden">
          <form
            className="space-y-2 overflow-y-auto border-r border-terminal-border bg-terminal-panel p-3"
            onSubmit={(e) => {
              e.preventDefault()
              void api.catalog
                .saveHypothesis({
                  title: hypForm.title,
                  body: hypForm.body,
                  analysis_mode: hypForm.analysis_mode,
                  metric_keys: ['relative_volume', 'return_3d_pct', 'paper_unrealized_return_pct'],
                  conditions: [
                    { metric_key: 'relative_volume', op: '>=', value: 5 },
                  ],
                })
                .then(() => {
                  setHypForm({ title: '', body: '', analysis_mode: 'retrospective' })
                  return reload()
                })
            }}
          >
            <div className="text-[10px] font-semibold uppercase tracking-wider text-terminal-muted">
              New hypothesis
            </div>
            <input
              className="field"
              placeholder="Title"
              value={hypForm.title}
              onChange={(e) => setHypForm({ ...hypForm, title: e.target.value })}
              required
            />
            <textarea
              className="field min-h-24"
              placeholder="Testable claim / protocol notes"
              value={hypForm.body}
              onChange={(e) => setHypForm({ ...hypForm, body: e.target.value })}
            />
            <select
              className="field"
              value={hypForm.analysis_mode}
              onChange={(e) =>
                setHypForm({
                  ...hypForm,
                  analysis_mode: e.target.value as 'retrospective' | 'out_of_sample',
                })
              }
            >
              <option value="retrospective">Retrospective (look-ahead risk)</option>
              <option value="out_of_sample">Out-of-sample</option>
            </select>
            <button
              type="submit"
              className="w-full rounded bg-terminal-accent/20 px-2 py-2 text-xs text-terminal-accent"
            >
              Save hypothesis
            </button>
          </form>

          <div className="space-y-3 overflow-y-auto p-3">
            {hypotheses.map((h) => (
              <article
                key={h.id}
                className="rounded border border-terminal-border bg-terminal-panel p-3"
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="text-sm font-semibold">{h.title}</h3>
                    <p className="text-[10px] uppercase tracking-wider text-terminal-warn">
                      {h.analysis_mode}
                    </p>
                  </div>
                  <button
                    type="button"
                    className="rounded border border-terminal-border px-2 py-1 text-[11px] hover:bg-terminal-elevated"
                    onClick={() =>
                      void api.catalog.evaluateHypothesis(h.id).then(() => reload())
                    }
                  >
                    Evaluate
                  </button>
                </div>
                <p className="mt-1 text-xs text-terminal-muted">{h.body}</p>
                {h.evaluation && Object.keys(h.evaluation).length > 0 && (
                  <div className="mt-2 grid grid-cols-2 gap-2 text-[11px] md:grid-cols-3">
                    <Stat label="Qualifying" value={String(h.evaluation.qualifying_count ?? '—')} />
                    <Stat
                      label="Avg return"
                      value={
                        typeof h.evaluation.avg_return === 'number'
                          ? fmtPct(h.evaluation.avg_return as number)
                          : '—'
                      }
                    />
                    <Stat
                      label="Median"
                      value={
                        typeof h.evaluation.median_return === 'number'
                          ? fmtPct(h.evaluation.median_return as number)
                          : '—'
                      }
                    />
                    <Stat
                      label="Win rate"
                      value={
                        typeof h.evaluation.win_rate === 'number'
                          ? fmtPct((h.evaluation.win_rate as number) * 100)
                          : '—'
                      }
                    />
                    <Stat
                      label="Worst case"
                      value={
                        typeof h.evaluation.worst_case_return === 'number'
                          ? fmtPct(h.evaluation.worst_case_return as number)
                          : '—'
                      }
                    />
                    <Stat
                      label="MAE"
                      value={
                        typeof h.evaluation.max_adverse_excursion === 'number'
                          ? fmtPct(h.evaluation.max_adverse_excursion as number)
                          : '—'
                      }
                    />
                  </div>
                )}
                {typeof h.evaluation?.look_ahead_warning === 'string' && (
                  <p className="mt-2 text-[10px] text-terminal-warn">
                    {h.evaluation.look_ahead_warning}
                  </p>
                )}
              </article>
            ))}
          </div>
        </div>
      )}

      <style>{`
        .field {
          width: 100%;
          border-radius: 0.25rem;
          border: 1px solid #1c2738;
          background: #070b12;
          padding: 0.4rem 0.5rem;
          font-size: 0.75rem;
          color: #d7e0ef;
          outline: none;
        }
        .field:focus { border-color: #3b82f6; }
      `}</style>
    </div>
  )
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded bg-terminal-elevated px-2 py-1.5">
      <div className="text-[10px] uppercase tracking-wider text-terminal-muted">{label}</div>
      <div className="font-mono">{value}</div>
    </div>
  )
}

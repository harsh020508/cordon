import { useEffect, useState, type FormEvent } from 'react'
import { Link, NavLink, useNavigate, useParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { ArrowLeft, Plus, Search, Trash2 } from 'lucide-react'
import { api, errorMessage, queryString } from '../api/client'
import type {
  AdminAnalytics,
  AdminOverview,
  AdminUserRow,
  Category,
  Difficulty,
  Paginated,
  ScenarioAdmin,
  ScenarioFormInput,
} from '../types'
import {
  Alert,
  EmptyState,
  ErrorState,
  Field,
  LoadingState,
  PageHeading,
  StatusDot,
  categoryLabel,
  difficultyLabel,
  formatDate,
  formatShortDate,
} from '../components/UI'

export function AdminNav() {
  return (
    <nav aria-label="Admin sections" className="mb-6 flex flex-wrap gap-1 border-b border-line pb-3 md:hidden">
      {[
        { to: '/admin', label: 'Overview', end: true },
        { to: '/admin/scenarios', label: 'Scenarios' },
        { to: '/admin/analytics', label: 'Analytics' },
        { to: '/admin/users', label: 'Users' },
        { to: '/admin/datasets', label: 'Datasets' },
        { to: '/admin/models', label: 'Models' },
        { to: '/admin/threats', label: 'Threats' },
        { to: '/admin/audit-logs', label: 'Audit' },
      ].map((link) => (
        <NavLink
          key={link.to}
          to={link.to}
          end={link.end}
          className={({ isActive }) =>
            `inline-flex h-8 items-center rounded-control px-3 text-xs font-medium transition-colors ${
              isActive ? 'bg-raised text-accent-ink' : 'text-secondary hover:text-ink'
            }`
          }
        >
          {link.label}
        </NavLink>
      ))}
    </nav>
  )
}

export function AdminOverviewPage() {
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [category, setCategory] = useState('')
  const qs = queryString({ date_from: dateFrom, date_to: dateTo, category })
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['admin', 'overview', qs],
    queryFn: () => api<AdminOverview>(`/admin/overview${qs}`),
  })
  if (isLoading) return <div className="app-shell"><LoadingState label="Loading overview" /></div>
  if (error || !data) return <div className="app-shell"><ErrorState error={error} retry={() => void refetch()} /></div>

  const stats = [
    { label: 'Accounts', value: String(data.user_count), detail: `${data.learner_count} learners · ${data.admin_count} admins` },
    { label: 'Scenarios', value: String(data.scenario_count), detail: `${data.published_count} published · ${data.draft_count} drafts` },
    { label: 'Simulations completed', value: String(data.total_attempts), detail: `${data.deepfake_attempts ?? 0} deepfake drills` },
    {
      label: 'Avg awareness score',
      value: data.overall_accuracy === null ? '—' : `${data.overall_accuracy.toFixed(1)}%`,
      detail: `${data.analyses_saved} saved analyser records`,
    },
  ]

  return (
    <div className="app-shell enter-subtle">
      <PageHeading
        code="admin/overview"
        title="Admin overview"
        description="Aggregate platform telemetry from PostgreSQL/SQLite. Private message text never appears here"
        action={
          <Link to="/admin/scenarios/new" className="btn btn-primary">
            <Plus size={15} strokeWidth={1.5} aria-hidden="true" />
            New scenario
          </Link>
        }
      />
      <AdminNav />

      <div className="panel mb-4 grid gap-4 p-5 sm:grid-cols-3">
        <Field label="Category" id="overview-category">
          <select id="overview-category" className="field h-9 py-0" value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="">All categories</option>
            {['phishing', 'smishing', 'vishing', 'impersonation', 'suspicious_link', 'social_media', 'network_security', 'malware_awareness', 'web_security', 'iot_security', 'identity_access', 'password_security'].map((c) => (
              <option key={c} value={c}>{categoryLabel(c)}</option>
            ))}
          </select>
        </Field>
        <Field label="From date" id="overview-from">
          <input id="overview-from" type="date" className="field h-9 py-0" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} />
        </Field>
        <Field label="To date" id="overview-to">
          <input id="overview-to" type="date" className="field h-9 py-0" value={dateTo} onChange={(e) => setDateTo(e.target.value)} />
        </Field>
      </div>

      <div className="grid grid-cols-1 divide-y divide-line overflow-hidden rounded-card border border-line bg-surface sm:grid-cols-2 sm:divide-x lg:grid-cols-4 lg:divide-y-0">
        {stats.map((s) => (
          <div key={s.label} className="px-6 py-5">
            <p className="text-xs text-muted">{s.label}</p>
            <p className="mt-2 font-mono text-[28px] font-medium leading-none tabular-nums text-ink">{s.value}</p>
            <p className="mt-2 font-mono text-[11px] text-muted">{s.detail}</p>
          </div>
        ))}
      </div>

      <div className="mt-4 grid grid-cols-1 divide-y divide-line overflow-hidden rounded-card border border-line bg-surface sm:grid-cols-2 sm:divide-x lg:grid-cols-5 lg:divide-y-0">
        {[
          { label: 'Datasets', value: String(data.datasets_count ?? 0), detail: `${data.validated_datasets ?? 0} validated` },
          { label: 'Model versions', value: String(data.model_versions_count ?? 0), detail: `${data.active_models ?? 0} active · ${data.failed_training_runs ?? 0} failed runs` },
          { label: 'Detection findings', value: String(data.detection_count ?? 0), detail: `by severity ${Object.entries(data.detections_by_severity ?? {}).map(([k, v]) => `${k}:${v}`).join(' ') || 'none'}` },
          { label: 'Assessments', value: String(data.assessments_count ?? 0), detail: `${data.assessment_attempts ?? 0} attempts · avg ${data.avg_assessment_score === null || data.avg_assessment_score === undefined ? '—' : `${data.avg_assessment_score}%`}` },
          { label: 'Simulation reach', value: data.simulation_completion_rate === null || data.simulation_completion_rate === undefined ? '—' : `${data.simulation_completion_rate}%`, detail: `${data.active_users ?? 0} active · ${data.inactive_users ?? 0} inactive accounts` },
        ].map((s) => (
          <div key={s.label} className="px-5 py-4">
            <p className="text-xs text-muted">{s.label}</p>
            <p className="mt-2 font-mono text-[22px] font-medium leading-none tabular-nums text-ink">{s.value}</p>
            <p className="mt-2 font-mono text-[11px] text-muted">{s.detail}</p>
          </div>
        ))}
      </div>

      {(data.active_model_rows?.length ?? 0) > 0 && (
        <div className="panel mt-4 p-5">
          <h2 className="text-[15px] font-medium text-ink">Active model versions</h2>
          <div className="mt-3 flex flex-wrap gap-2">
            {data.active_model_rows?.map((m) => (
              <span key={m.id} className="tag tag-accent">{m.name} · v{m.version}</span>
            ))}
          </div>
        </div>
      )}

      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        <div className="panel p-5">
          <h2 className="text-[15px] font-medium text-ink">Weak assessment domains</h2>
          <p className="mt-1 text-xs text-muted">Domains with an average assessment score below 65%.</p>
          {(data.weak_domains?.length ?? 0) === 0 ? (
            <p className="mt-3 text-[13px] text-muted">No weak domains in this date range.</p>
          ) : (
            <div className="mt-3 space-y-2">
              {data.weak_domains?.map((w) => (
                <div key={w.domain} className="flex items-center justify-between gap-3 text-[13px]">
                  <span className="text-ink">{categoryLabel(w.domain)}</span>
                  <span className="font-mono text-xs text-warn-ink tabular-nums">{w.average_score}% · {w.attempts} attempt(s)</span>
                </div>
              ))}
            </div>
          )}
        </div>
        <div className="panel p-5">
          <h2 className="text-[15px] font-medium text-ink">Recent admin activity</h2>
          <p className="mt-1 text-xs text-muted">Latest audit-log entries for the selected filters.</p>
          {(data.recent_activity?.length ?? 0) === 0 ? (
            <p className="mt-3 text-[13px] text-muted">No recent activity.</p>
          ) : (
            <div className="mt-3 divide-y divide-line">
              {data.recent_activity?.slice(0, 8).map((entry) => (
                <div key={entry.id} className="flex flex-wrap items-center justify-between gap-2 py-2 text-[12px]">
                  <span className="text-ink">{entry.actor_name} · <span className="font-mono">{entry.action}</span></span>
                  <span className="font-mono text-[11px] text-muted">{formatDate(entry.created_at)}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="panel mt-6 p-6">
        <h2 className="text-[16px] font-medium text-ink">Operations shortcuts</h2>
        <p className="mt-2 max-w-reading text-[13px] leading-relaxed text-secondary">
          Add, edit, publish, archive or delete scenarios, inspect common learner mistakes and analyser usage stats, and manage account roles with audit logging.
        </p>
        <div className="mt-5 flex flex-wrap gap-3">
          <Link to="/admin/scenarios" className="btn btn-secondary">Manage scenarios</Link>
          <Link to="/admin/datasets" className="btn btn-secondary">Datasets</Link>
          <Link to="/admin/models" className="btn btn-secondary">ML models</Link>
          <Link to="/admin/threats" className="btn btn-secondary">Threat intelligence</Link>
          <Link to="/admin/analytics" className="btn btn-ghost">Open analytics</Link>
          <Link to="/admin/users" className="btn btn-ghost">Manage users</Link>
        </div>
      </div>
    </div>
  )
}

export function AdminScenariosPage() {
  const [status, setStatus] = useState('')
  const [category, setCategory] = useState('')
  const [difficulty, setDifficulty] = useState('')
  const [search, setSearch] = useState('')
  const [q, setQ] = useState('')
  const [page, setPage] = useState(1)
  const [confirmDelete, setConfirmDelete] = useState<string | null>(null)
  const [actionError, setActionError] = useState('')
  const queryClient = useQueryClient()

  const qs = queryString({ status, category, difficulty, q, page, page_size: 12 })
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['admin', 'scenarios', qs],
    queryFn: () => api<Paginated<ScenarioAdmin>>(`/admin/scenarios${qs}`),
  })

  const actionMutation = useMutation({
    mutationFn: async (vars: { id: string; verb: 'publish' | 'unpublish' | 'archive' | 'delete' }): Promise<void> => {
      if (vars.verb === 'delete') {
        await api<void>(`/admin/scenarios/${vars.id}`, { method: 'DELETE' })
      } else {
        await api<ScenarioAdmin>(`/admin/scenarios/${vars.id}/${vars.verb}`, { method: 'POST' })
      }
    },
    onSuccess: async () => {
      setActionError('')
      setConfirmDelete(null)
      await queryClient.invalidateQueries({ queryKey: ['admin'] })
      await queryClient.invalidateQueries({ queryKey: ['scenarios'] })
    },
    onError: (err) => setActionError(errorMessage(err)),
  })

  const pageCount = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1

  return (
    <div className="app-shell enter-subtle">
      <PageHeading
        code="admin/scenarios"
        title="Scenario management"
        description="Search, filter, publish, edit and delete training scenarios"
        action={
          <Link to="/admin/scenarios/new" className="btn btn-primary">
            <Plus size={15} strokeWidth={1.5} aria-hidden="true" />
            New scenario
          </Link>
        }
      />
      <AdminNav />

      {actionError && <div className="mb-5"><Alert tone="danger">{actionError}</Alert></div>}

      <div className="panel mb-5 grid gap-3 p-4 md:grid-cols-[1.4fr_1fr_1fr_1fr]">
        <form
          onSubmit={(e) => {
            e.preventDefault()
            setQ(search.trim())
            setPage(1)
          }}
          className="relative"
        >
          <input
            className="field h-9 pl-9"
            placeholder="Search title or description"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <Search size={14} strokeWidth={1.5} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted" aria-hidden="true" />
        </form>
        <select className="field h-9 py-0" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1) }}>
          <option value="">All statuses</option>
          <option value="published">Published</option>
          <option value="draft">Draft</option>
          <option value="archived">Archived</option>
        </select>
        <select className="field h-9 py-0" value={category} onChange={(e) => { setCategory(e.target.value); setPage(1) }}>
          <option value="">All categories</option>
          <option value="phishing">Phishing</option>
          <option value="smishing">Smishing</option>
          <option value="vishing">Vishing</option>
          <option value="impersonation">Impersonation</option>
          <option value="suspicious_link">QR-code scams</option>
          <option value="social_media">Social media scams</option>
        </select>
        <select className="field h-9 py-0" value={difficulty} onChange={(e) => { setDifficulty(e.target.value); setPage(1) }}>
          <option value="">All difficulties</option>
          <option value="beginner">Easy</option>
          <option value="intermediate">Medium</option>
          <option value="advanced">Hard</option>
        </select>
      </div>

      {isLoading && <LoadingState label="Loading scenarios" />}
      {error && <ErrorState error={error} retry={() => void refetch()} />}
      {data && data.items.length === 0 && (
        <EmptyState title="No scenarios found">Adjust your search or filters.</EmptyState>
      )}
      {data && data.items.length > 0 && (
        <>
          <div className="panel divide-y divide-line overflow-hidden">
            {data.items.map((s) => (
              <article key={s.id} className="p-5">
                <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-3 text-xs">
                      <span className="inline-flex items-center gap-1.5 capitalize">
                        <StatusDot tone={s.status === 'published' ? 'positive' : s.status === 'draft' ? 'warn' : 'neutral'} />
                        <span className={s.status === 'published' ? 'text-positive-ink' : s.status === 'draft' ? 'text-warn-ink' : 'text-muted'}>
                          {s.status}
                        </span>
                      </span>
                      <span className="text-secondary">{categoryLabel(s.category)}</span>
                      <span className="font-mono text-muted">{difficultyLabel(s.difficulty)}</span>
                    </div>
                    <h2 className="mt-2 text-[15px] font-medium text-ink">{s.title}</h2>
                    <p className="mt-1 max-w-reading text-[13px] text-secondary">{s.description}</p>
                    <p className="mt-2 font-mono text-[11px] text-muted tabular-nums">
                      {s.options.length} options · {s.indicators.length} signs · updated {formatDate(s.updated_at)}
                    </p>
                  </div>
                  <div className="flex shrink-0 flex-wrap items-center gap-2">
                    {s.status !== 'archived' && (
                      <Link to={`/admin/scenarios/${s.id}/edit`} className="btn btn-secondary btn-sm">Edit</Link>
                    )}
                    {s.status !== 'published' ? (
                      <button
                        type="button"
                        className="btn btn-primary btn-sm"
                        disabled={actionMutation.isPending}
                        onClick={() => actionMutation.mutate({ id: s.id, verb: 'publish' })}
                      >
                        Publish
                      </button>
                    ) : (
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        disabled={actionMutation.isPending}
                        onClick={() => actionMutation.mutate({ id: s.id, verb: 'unpublish' })}
                      >
                        Unpublish
                      </button>
                    )}
                    {confirmDelete === s.id ? (
                      <div className="flex items-center gap-2 rounded-control border border-negative-line bg-negative-soft px-2.5 py-1">
                        <span className="text-xs text-negative-ink">Delete?</span>
                        <button
                          type="button"
                          className="btn btn-danger btn-sm h-7 px-2 text-xs"
                          disabled={actionMutation.isPending}
                          onClick={() => actionMutation.mutate({ id: s.id, verb: 'delete' })}
                        >
                          Confirm
                        </button>
                        <button type="button" className="text-xs text-secondary hover:text-ink" onClick={() => setConfirmDelete(null)}>
                          Cancel
                        </button>
                      </div>
                    ) : (
                      <button type="button" className="btn btn-danger btn-sm" onClick={() => setConfirmDelete(s.id)}>
                        <Trash2 size={13} strokeWidth={1.5} aria-hidden="true" />
                        Delete
                      </button>
                    )}
                  </div>
                </div>
              </article>
            ))}
          </div>

          {pageCount > 1 && (
            <div className="mt-6 flex items-center justify-center gap-3">
              <button type="button" className="btn btn-secondary btn-sm" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
                Previous
              </button>
              <span className="font-mono text-xs text-muted tabular-nums">Page {page} of {pageCount}</span>
              <button type="button" className="btn btn-secondary btn-sm" disabled={page >= pageCount} onClick={() => setPage((p) => p + 1)}>
                Next
              </button>
            </div>
          )}
        </>
      )}
    </div>
  )
}

function emptyForm(): ScenarioFormInput {
  return {
    title: '',
    description: '',
    category: 'phishing',
    difficulty: 'beginner',
    fictional_context: '',
    message_content: '',
    decision_prompt: '',
    recommended_action: '',
    status: 'draft',
    options: [
      { option_key: 'A', option_text: '', is_correct: true, feedback: '', position: 0 },
      { option_key: 'B', option_text: '', is_correct: false, feedback: '', position: 1 },
    ],
    indicators: [
      { indicator_text: '', explanation: '', position: 0 },
      { indicator_text: '', explanation: '', position: 1 },
    ],
  }
}

function formFromScenario(s: ScenarioAdmin): ScenarioFormInput {
  return {
    title: s.title,
    description: s.description,
    category: s.category as Category,
    difficulty: s.difficulty as Difficulty,
    fictional_context: s.fictional_context,
    message_content: s.message_content,
    decision_prompt: s.decision_prompt,
    recommended_action: s.recommended_action,
    status: 'draft',
    options: s.options.map((o, index) => ({
      option_key: o.option_key,
      option_text: o.option_text,
      is_correct: o.is_correct,
      feedback: o.feedback,
      position: index,
    })),
    indicators: s.indicators.map((i, index) => ({
      indicator_text: i.indicator_text,
      explanation: i.explanation,
      position: index,
    })),
  }
}

function validateForm(form: ScenarioFormInput): Record<string, string> {
  const errors: Record<string, string> = {}
  if (form.title.trim().length < 5) errors.title = 'Use at least 5 characters.'
  if (form.description.trim().length < 10) errors.description = 'Use at least 10 characters.'
  if (form.fictional_context.trim().length < 20) errors.fictional_context = 'Use at least 20 characters.'
  if (form.message_content.trim().length < 20) errors.message_content = 'Use at least 20 characters.'
  if (form.decision_prompt.trim().length < 10) errors.decision_prompt = 'Use at least 10 characters.'
  if (form.recommended_action.trim().length < 10) errors.recommended_action = 'Use at least 10 characters.'
  if (form.options.length < 2 || form.options.length > 4) errors.options = 'Provide 2 to 4 options.'
  const keys = form.options.map((o) => o.option_key)
  if (new Set(keys).size !== keys.length) errors.options = 'Option keys must be unique.'
  if (form.options.filter((o) => o.is_correct).length !== 1) errors.options = 'Mark exactly one option as correct.'
  form.options.forEach((o, i) => {
    if (o.option_text.trim().length < 3) errors[`option_text_${i}`] = 'Enter option text.'
    if (o.feedback.trim().length < 5) errors[`feedback_${i}`] = 'Add feedback of at least 5 characters.'
  })
  if (form.indicators.length < 2) errors.indicators = 'Add at least two warning signs.'
  form.indicators.forEach((ind, i) => {
    if (ind.indicator_text.trim().length < 5) errors[`indicator_text_${i}`] = 'Enter a warning sign.'
    if (ind.explanation.trim().length < 5) errors[`indicator_explanation_${i}`] = 'Add a short explanation.'
  })
  return errors
}

export function AdminScenarioFormPage() {
  const { id } = useParams()
  const isEdit = Boolean(id)
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [form, setForm] = useState<ScenarioFormInput>(emptyForm)
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [submitError, setSubmitError] = useState('')

  const existing = useQuery({
    queryKey: ['admin', 'scenario', id],
    queryFn: () => api<ScenarioAdmin>(`/admin/scenarios/${id}`),
    enabled: isEdit,
  })

  useEffect(() => {
    if (existing.data) setForm(formFromScenario(existing.data))
  }, [existing.data])

  const saveMutation = useMutation({
    mutationFn: (payload: ScenarioFormInput) =>
      isEdit
        ? api<ScenarioAdmin>(`/admin/scenarios/${id}`, { method: 'PUT', body: JSON.stringify(payload) })
        : api<ScenarioAdmin>('/admin/scenarios', { method: 'POST', body: JSON.stringify(payload) }),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['admin'] })
      await queryClient.invalidateQueries({ queryKey: ['scenarios'] })
      navigate('/admin/scenarios')
    },
    onError: (err) => setSubmitError(errorMessage(err)),
  })

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    const found = validateForm(form)
    setErrors(found)
    setSubmitError('')
    if (Object.keys(found).length > 0) return
    saveMutation.mutate(form)
  }

  if (isEdit && existing.isLoading) return <div className="app-shell"><LoadingState label="Loading scenario" /></div>
  if (isEdit && existing.error) return <div className="app-shell"><ErrorState error={existing.error} retry={() => void existing.refetch()} /></div>

  const setField = (key: keyof ScenarioFormInput, value: unknown) =>
    setForm((prev) => ({ ...prev, [key]: value }))

  return (
    <div className="app-shell max-w-[920px] enter-subtle">
      <Link to="/admin/scenarios" className="mb-6 inline-flex items-center gap-1.5 text-[13px] text-secondary hover:text-ink">
        <ArrowLeft size={15} strokeWidth={1.5} aria-hidden="true" />
        Back to scenarios
      </Link>
      <PageHeading
        title={isEdit ? 'Edit scenario' : 'New scenario'}
        description="Drafts stay hidden from learners until published from Scenario management"
      />
      <AdminNav />

      <form onSubmit={handleSubmit} className="space-y-6" noValidate>
        {submitError && <Alert tone="danger">{submitError}</Alert>}
        {Object.keys(errors).length > 0 && (
          <Alert tone="danger" title="Check the highlighted fields">
            Fix the errors below before saving this draft.
          </Alert>
        )}

        <section className="panel p-6">
          <h2 className="text-[16px] font-medium text-ink">Basics</h2>
          <div className="mt-5 grid gap-5 sm:grid-cols-2">
            <Field label="Title" id="admin-title" error={errors.title} required>
              <input id="admin-title" className="field" value={form.title} onChange={(e) => setField('title', e.target.value)} aria-invalid={Boolean(errors.title)} />
            </Field>
            <Field label="Short description" id="admin-description" error={errors.description} required>
              <input id="admin-description" className="field" value={form.description} onChange={(e) => setField('description', e.target.value)} aria-invalid={Boolean(errors.description)} />
            </Field>
            <Field label="Category" id="admin-category" required>
              <select id="admin-category" className="field" value={form.category} onChange={(e) => setField('category', e.target.value as Category)}>
                <option value="phishing">Phishing</option>
                <option value="smishing">Smishing</option>
                <option value="vishing">Vishing</option>
                <option value="impersonation">Impersonation</option>
                <option value="suspicious_link">QR-code scams</option>
                <option value="social_media">Social media scams</option>
              </select>
            </Field>
            <Field label="Difficulty" id="admin-difficulty" required>
              <select id="admin-difficulty" className="field" value={form.difficulty} onChange={(e) => setField('difficulty', e.target.value as Difficulty)}>
                <option value="beginner">Easy</option>
                <option value="intermediate">Medium</option>
                <option value="advanced">Hard</option>
              </select>
            </Field>
          </div>
        </section>

        <section className="panel p-6">
          <h2 className="text-[16px] font-medium text-ink">Simulation content</h2>
          <div className="mt-5 space-y-5">
            <Field label="Fictional context" id="admin-context" error={errors.fictional_context} required>
              <textarea id="admin-context" className="field min-h-[84px]" value={form.fictional_context} onChange={(e) => setField('fictional_context', e.target.value)} />
            </Field>
            <Field label="Message content" id="admin-message" error={errors.message_content} required>
              <textarea id="admin-message" className="field min-h-[150px] font-mono text-xs" value={form.message_content} onChange={(e) => setField('message_content', e.target.value)} />
            </Field>
            <Field label="Decision prompt" id="admin-prompt" error={errors.decision_prompt} required>
              <input id="admin-prompt" className="field" value={form.decision_prompt} onChange={(e) => setField('decision_prompt', e.target.value)} />
            </Field>
            <Field label="Recommended safe action" id="admin-action" error={errors.recommended_action} required>
              <textarea id="admin-action" className="field min-h-[84px]" value={form.recommended_action} onChange={(e) => setField('recommended_action', e.target.value)} />
            </Field>
          </div>
        </section>

        <section className="panel p-6">
          <div className="flex items-center justify-between gap-4">
            <h2 className="text-[16px] font-medium text-ink">Answer options</h2>
            {form.options.length < 4 && (
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() =>
                  setForm((prev) => ({
                    ...prev,
                    options: [
                      ...prev.options,
                      {
                        option_key: String.fromCharCode(65 + prev.options.length),
                        option_text: '',
                        is_correct: false,
                        feedback: '',
                        position: prev.options.length,
                      },
                    ],
                  }))
                }
              >
                <Plus size={14} strokeWidth={1.5} aria-hidden="true" />
                Add option
              </button>
            )}
          </div>
          {errors.options && <p role="alert" className="mt-2 text-xs text-negative-ink">{errors.options}</p>}
          <div className="mt-4 space-y-4">
            {form.options.map((opt, index) => (
              <div key={index} className="panel-inset p-4">
                <div className="flex items-center justify-between">
                  <p className="font-mono text-xs text-ink">Option {opt.option_key}</p>
                  <label className="flex cursor-pointer items-center gap-2 text-xs text-secondary">
                    <input
                      type="radio"
                      name="correct_option"
                      checked={opt.is_correct}
                      onChange={() =>
                        setForm((prev) => ({
                          ...prev,
                          options: prev.options.map((o, i) => ({ ...o, is_correct: i === index })),
                        }))
                      }
                      className="h-4 w-4 accent-[var(--accent)]"
                    />
                    Correct answer
                  </label>
                </div>
                <div className="mt-3 space-y-3">
                  <Field label="Option text" id={`opt-text-${index}`} error={errors[`option_text_${index}`]} required>
                    <input
                      id={`opt-text-${index}`}
                      className="field"
                      value={opt.option_text}
                      onChange={(e) =>
                        setForm((prev) => ({
                          ...prev,
                          options: prev.options.map((o, i) => (i === index ? { ...o, option_text: e.target.value } : o)),
                        }))
                      }
                    />
                  </Field>
                  <Field label="Feedback" id={`opt-feedback-${index}`} error={errors[`feedback_${index}`]} required>
                    <input
                      id={`opt-feedback-${index}`}
                      className="field"
                      value={opt.feedback}
                      onChange={(e) =>
                        setForm((prev) => ({
                          ...prev,
                          options: prev.options.map((o, i) => (i === index ? { ...o, feedback: e.target.value } : o)),
                        }))
                      }
                    />
                  </Field>
                </div>
              </div>
            ))}
          </div>
        </section>

        <section className="panel p-6">
          <div className="flex items-center justify-between gap-4">
            <h2 className="text-[16px] font-medium text-ink">Warning signs</h2>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() =>
                setForm((prev) => ({
                  ...prev,
                  indicators: [...prev.indicators, { indicator_text: '', explanation: '', position: prev.indicators.length }],
                }))
              }
            >
              <Plus size={14} strokeWidth={1.5} aria-hidden="true" />
              Add sign
            </button>
          </div>
          {errors.indicators && <p role="alert" className="mt-2 text-xs text-negative-ink">{errors.indicators}</p>}
          <div className="mt-4 space-y-4">
            {form.indicators.map((ind, index) => (
              <div key={index} className="panel-inset grid gap-3 p-4 sm:grid-cols-2">
                <Field label={`Signal ${index + 1}`} id={`ind-text-${index}`} error={errors[`indicator_text_${index}`]} required>
                  <input
                    id={`ind-text-${index}`}
                    className="field"
                    value={ind.indicator_text}
                    onChange={(e) =>
                      setForm((prev) => ({
                        ...prev,
                        indicators: prev.indicators.map((x, i) => (i === index ? { ...x, indicator_text: e.target.value } : x)),
                      }))
                    }
                  />
                </Field>
                <Field label="Why it matters" id={`ind-expl-${index}`} error={errors[`indicator_explanation_${index}`]} required>
                  <input
                    id={`ind-expl-${index}`}
                    className="field"
                    value={ind.explanation}
                    onChange={(e) =>
                      setForm((prev) => ({
                        ...prev,
                        indicators: prev.indicators.map((x, i) => (i === index ? { ...x, explanation: e.target.value } : x)),
                      }))
                    }
                  />
                </Field>
              </div>
            ))}
          </div>
        </section>

        <div className="flex flex-wrap gap-3">
          <button type="submit" disabled={saveMutation.isPending} className="btn btn-primary">
            {saveMutation.isPending ? 'Saving draft' : isEdit ? 'Save changes' : 'Save draft'}
          </button>
          <Link to="/admin/scenarios" className="btn btn-secondary">Cancel</Link>
        </div>
      </form>
    </div>
  )
}

function adminIntegerTicks(max: number): number[] {
  const top = Math.max(1, Math.ceil(max))
  if (top <= 6) return Array.from({ length: top + 1 }, (_, i) => i)
  const step = Math.ceil(top / 5)
  const ticks: number[] = []
  for (let v = 0; v < top; v += step) ticks.push(v)
  if (ticks[ticks.length - 1] !== top) ticks.push(top)
  return ticks
}

export function AdminAnalyticsPage() {
  const [category, setCategory] = useState('')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const qs = queryString({ category, date_from: dateFrom, date_to: dateTo })
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['admin', 'analytics', qs],
    queryFn: () => api<AdminAnalytics>(`/admin/analytics${qs}`),
  })
  const yTicks = adminIntegerTicks(data?.daily.reduce((m, d) => Math.max(m, d.completed, d.correct), 0) ?? 0)

  return (
    <div className="app-shell enter-subtle">
      <PageHeading
        code="admin/analytics"
        title="Platform analytics"
        description="Aggregate trends, popular categories, common mistakes and analyser metadata statistics"
      />
      <AdminNav />

      <div className="panel grid gap-4 p-5 sm:grid-cols-3">
        <Field label="Category" id="analytics-category">
          <select id="analytics-category" className="field h-9 py-0" value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="">All categories</option>
            <option value="phishing">Phishing</option>
            <option value="smishing">Smishing</option>
            <option value="vishing">Vishing</option>
            <option value="impersonation">Impersonation</option>
            <option value="suspicious_link">QR-code scams</option>
            <option value="social_media">Social media scams</option>
            <option value="network_security">Network security</option>
            <option value="malware_awareness">Malware awareness</option>
            <option value="web_security">Web security</option>
            <option value="iot_security">IoT security</option>
            <option value="identity_access">Identity and access</option>
            <option value="password_security">Password security</option>
          </select>
        </Field>
        <Field label="From date" id="analytics-from">
          <input id="analytics-from" type="date" className="field h-9 py-0" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} />
        </Field>
        <Field label="To date" id="analytics-to">
          <input id="analytics-to" type="date" className="field h-9 py-0" value={dateTo} onChange={(e) => setDateTo(e.target.value)} />
        </Field>
      </div>

      {isLoading && <LoadingState label="Loading analytics" />}
      {error && <div className="mt-6"><ErrorState error={error} retry={() => void refetch()} /></div>}

      {data && (
        <div className="mt-6 space-y-6">
          <div className="grid gap-6 lg:grid-cols-[1.6fr_1fr]">
            <section className="panel p-6">
              <h2 className="text-[16px] font-medium text-ink">Improvement trend (14 days)</h2>
              <div className="mt-5 h-[260px]">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.daily} margin={{ top: 8, right: 8, left: -20, bottom: 0 }} barGap={4}>
                    <CartesianGrid stroke="var(--chart-grid)" vertical={false} strokeDasharray="3 3" />
                    <XAxis dataKey="date" tick={{ fill: 'var(--ink-muted)', fontSize: 11, fontFamily: 'IBM Plex Mono, monospace' }} axisLine={{ stroke: 'var(--line)' }} tickLine={false} tickFormatter={formatShortDate} />
                    <YAxis allowDecimals={false} domain={[0, yTicks[yTicks.length - 1]]} ticks={yTicks} tick={{ fill: 'var(--ink-muted)', fontSize: 11, fontFamily: 'IBM Plex Mono, monospace' }} axisLine={false} tickLine={false} />
                    <Tooltip contentStyle={{ background: 'var(--surface)', border: '1px solid var(--line-strong)', borderRadius: 2, fontSize: 12 }} />
                    <Legend wrapperStyle={{ fontSize: 12, paddingTop: 12 }} />
                    <Bar dataKey="completed" name="Completed" fill="var(--chart-completed)" maxBarSize={24} />
                    <Bar dataKey="correct" name="Correct" fill="var(--accent)" maxBarSize={24} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </section>

            <section className="panel p-6">
              <h2 className="text-[16px] font-medium text-ink">AI analyser usage (opt-in metadata)</h2>
              <p className="mt-1 font-mono text-2xl text-accent-ink tabular-nums">
                {data.analysis_stats?.total_saved ?? 0}
              </p>
              <p className="text-xs text-muted">Total saved analysis records</p>
              {data.analysis_stats && (
                <div className="mt-5 space-y-4 border-t border-line pt-4 text-xs">
                  <div>
                    <p className="mb-1.5 text-muted">By risk tier</p>
                    <div className="flex flex-wrap gap-2">
                      {Object.entries(data.analysis_stats.by_risk_level).map(([k, v]) => (
                        <span key={k} className="tag">{k}: {v}</span>
                      ))}
                      {Object.keys(data.analysis_stats.by_risk_level).length === 0 && <span className="text-muted">No data yet</span>}
                    </div>
                  </div>
                  <div>
                    <p className="mb-1.5 text-muted">By model</p>
                    <div className="flex flex-wrap gap-2">
                      {Object.entries(data.analysis_stats.by_model).map(([k, v]) => (
                        <span key={k} className="tag">{k}: {v}</span>
                      ))}
                      {Object.keys(data.analysis_stats.by_model).length === 0 && <span className="text-muted">No data yet</span>}
                    </div>
                  </div>
                </div>
              )}
            </section>
          </div>

          {(data.assessment_by_domain?.length ?? 0) > 0 && (
            <section className="panel overflow-hidden">
              <div className="border-b border-line px-6 py-4">
                <h2 className="text-[16px] font-medium text-ink">Assessment performance by domain</h2>
                <p className="mt-1 text-xs text-muted">Scores from learner assessment attempts in the selected range. Weak domains are below 65%.</p>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-[13px]">
                  <thead className="border-b border-line text-xs text-muted">
                    <tr>
                      <th className="px-6 py-3 font-normal">Domain</th>
                      <th className="px-6 py-3 text-right font-normal">Attempts</th>
                      <th className="px-6 py-3 text-right font-normal">Average score</th>
                      <th className="px-6 py-3 text-right font-normal">Best score</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-line">
                    {data.assessment_by_domain?.map((row) => (
                      <tr key={row.domain} className="hover:bg-row-hover">
                        <td className="px-6 py-3 font-medium text-ink">{categoryLabel(row.domain)}</td>
                        <td className="px-6 py-3 text-right font-mono text-xs tabular-nums">{row.attempts}</td>
                        <td className="px-6 py-3 text-right font-mono text-xs tabular-nums">{row.average_score === null ? '—' : `${row.average_score}%`}</td>
                        <td className="px-6 py-3 text-right font-mono text-xs tabular-nums">{row.best_score === null ? '—' : `${row.best_score}%`}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          {(data.weak_domains?.length ?? 0) > 0 && (
            <section className="panel p-6">
              <h2 className="text-[16px] font-medium text-ink">Weak domains needing attention</h2>
              <div className="mt-3 flex flex-wrap gap-2">
                {data.weak_domains?.map((w) => (
                  <span key={w.domain} className="tag tag-warning">{categoryLabel(w.domain)} · {w.average_score}%</span>
                ))}
              </div>
            </section>
          )}

          {data.common_mistakes && data.common_mistakes.length > 0 && (
            <section className="panel overflow-hidden">
              <div className="border-b border-line px-6 py-4">
                <h2 className="text-[16px] font-medium text-ink">Most commonly missed scenarios</h2>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-[13px]">
                  <thead className="border-b border-line text-xs text-muted">
                    <tr>
                      <th className="px-6 py-3 font-normal">Scenario</th>
                      <th className="px-6 py-3 font-normal">Category</th>
                      <th className="px-6 py-3 text-right font-normal">Incorrect</th>
                      <th className="px-6 py-3 text-right font-normal">Miss rate</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-line">
                    {data.common_mistakes.map((m) => (
                      <tr key={m.scenario_id} className="hover:bg-row-hover">
                        <td className="px-6 py-3 font-medium text-ink">{m.title}</td>
                        <td className="px-6 py-3 text-secondary">{categoryLabel(m.category)}</td>
                        <td className="px-6 py-3 text-right font-mono text-xs tabular-nums text-negative-ink">
                          {m.incorrect_count}/{m.total_attempts}
                        </td>
                        <td className="px-6 py-3 text-right font-mono text-xs tabular-nums text-warn-ink">
                          {m.miss_rate.toFixed(1)}%
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}
        </div>
      )}
    </div>
  )
}

export function AdminUsersPage() {
  const [search, setSearch] = useState('')
  const [q, setQ] = useState('')
  const [roleFilter, setRoleFilter] = useState('')
  const [actionError, setActionError] = useState('')
  const queryClient = useQueryClient()

  const qs = queryString({ q, role: roleFilter, page_size: 50 })
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['admin', 'users', qs],
    queryFn: () => api<Paginated<AdminUserRow>>(`/admin/users${qs}`),
  })

  const updateMutation = useMutation({
    mutationFn: (vars: { id: string; role?: 'learner' | 'admin'; is_active?: boolean }) =>
      api<AdminUserRow>(`/admin/users/${vars.id}`, {
        method: 'PATCH',
        body: JSON.stringify({ role: vars.role, is_active: vars.is_active }),
      }),
    onSuccess: () => {
      setActionError('')
      void queryClient.invalidateQueries({ queryKey: ['admin'] })
    },
    onError: (err) => setActionError(errorMessage(err)),
  })

  return (
    <div className="app-shell enter-subtle">
      <PageHeading
        code="admin/users"
        title="User management"
        description="Search accounts, review XP and accuracy, and toggle roles or active status (audit logged)"
      />
      <AdminNav />

      {actionError && <div className="mb-5"><Alert tone="danger">{actionError}</Alert></div>}

      <div className="panel mb-5 flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
        <form
          onSubmit={(e) => {
            e.preventDefault()
            setQ(search.trim())
          }}
          className="relative flex-1 sm:max-w-[340px]"
        >
          <input
            className="field h-9 pl-9"
            placeholder="Search name or email"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <Search size={14} strokeWidth={1.5} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted" aria-hidden="true" />
        </form>
        <select className="field h-9 w-[160px] py-0" value={roleFilter} onChange={(e) => setRoleFilter(e.target.value)}>
          <option value="">All roles</option>
          <option value="learner">Learner</option>
          <option value="admin">Admin</option>
        </select>
      </div>

      {isLoading && <LoadingState label="Loading users" />}
      {error && <ErrorState error={error} retry={() => void refetch()} />}
      {data && (
        <div className="panel overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-[13px]">
              <thead className="border-b border-line text-xs text-muted">
                <tr>
                  <th className="px-6 py-3 font-normal">Name</th>
                  <th className="px-6 py-3 font-normal">Email</th>
                  <th className="px-6 py-3 font-normal">Role</th>
                  <th className="px-6 py-3 text-right font-normal">Level / XP</th>
                  <th className="px-6 py-3 text-right font-normal">Attempts</th>
                  <th className="px-6 py-3 font-normal">Status</th>
                  <th className="px-6 py-3 text-right font-normal">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {data.items.map((u) => (
                  <tr key={u.id} className="hover:bg-row-hover">
                    <td className="px-6 py-3 font-medium text-ink">{u.full_name}</td>
                    <td className="px-6 py-3 font-mono text-xs text-secondary">{u.email}</td>
                    <td className="px-6 py-3">
                      <span className={`tag ${u.role === 'admin' ? 'tag-accent' : ''}`}>{u.role}</span>
                    </td>
                    <td className="px-6 py-3 text-right font-mono text-xs text-secondary tabular-nums">
                      L{u.level ?? 1} · {u.xp ?? 0}
                    </td>
                    <td className="px-6 py-3 text-right font-mono text-xs text-secondary tabular-nums">
                      {u.correct}/{u.attempts}
                    </td>
                    <td className="px-6 py-3">
                      <span className="inline-flex items-center gap-1.5 text-xs">
                        <StatusDot tone={u.is_active ? 'positive' : 'negative'} />
                        <span className={u.is_active ? 'text-positive-ink' : 'text-negative-ink'}>
                          {u.is_active ? 'Active' : 'Disabled'}
                        </span>
                      </span>
                    </td>
                    <td className="px-6 py-3 text-right">
                      <div className="inline-flex gap-2">
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm h-7 px-2.5 text-xs"
                          disabled={updateMutation.isPending}
                          onClick={() => updateMutation.mutate({ id: u.id, role: u.role === 'admin' ? 'learner' : 'admin' })}
                        >
                          {u.role === 'admin' ? 'Make learner' : 'Make admin'}
                        </button>
                        <button
                          type="button"
                          className={`btn btn-sm h-7 px-2.5 text-xs ${u.is_active ? 'btn-danger' : 'btn-secondary'}`}
                          disabled={updateMutation.isPending}
                          onClick={() => updateMutation.mutate({ id: u.id, is_active: !u.is_active })}
                        >
                          {u.is_active ? 'Disable' : 'Enable'}
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}

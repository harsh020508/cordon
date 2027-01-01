import { useEffect, useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api, errorMessage, queryString } from '../api/client'
import { AdminNav } from './Admin'
import type {
  ActiveModelCatalog,
  AssessmentAttemptHistoryItem,
  AssessmentAttemptResult,
  AssessmentDetail,
  AssessmentProgress,
  AssessmentSummary,
  AuditLogRow,
  DatasetDetail,
  DatasetProfile,
  DatasetSummary,
  DetectionFinding,
  EducationModule,
  EducationModuleSummary,
  HashAnalysisResponse,
  MalwareAnalysisResponse,
  ModelMonitoringResponse,
  ModelVersionRow,
  NetworkAnalysisResponse,
  Paginated,
  TextAnalysisResponse,
  ThreatSummary,
  TrainingRunRow,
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

const TASK_LABELS: Record<string, string> = {
  phishing_text: 'Phishing message text',
  malicious_url: 'Malicious URL text',
  network_flow: 'Network flow intrusion',
  malware_static: 'Static malware features',
}

const ALGORITHM_LABELS: Record<string, string> = {
  logistic_regression: 'Logistic Regression',
  random_forest: 'Random Forest',
  decision_tree: 'Decision Tree',
  gradient_boosting: 'Gradient Boosting',
}

function pct(value: number | null | undefined): string {
  if (value === null || value === undefined) return '—'
  return `${(value * 100).toFixed(1)}%`
}

function localKey(): string {
  if (typeof crypto !== 'undefined' && 'randomUUID' in crypto) return crypto.randomUUID()
  return `attempt-${Date.now()}-${Math.random().toString(16).slice(2)}`
}

function severityTone(severity: string): string {
  if (severity === 'high' || severity === 'critical') return 'tag-danger'
  if (severity === 'medium') return 'tag-warning'
  return 'tag-success'
}

// ---------------------------------------------------------------------------
// Learner: assessments
// ---------------------------------------------------------------------------

export function AssessmentsPage() {
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['assessments'],
    queryFn: () => api<{ items: AssessmentSummary[] }>('/assessments'),
  })
  const progress = useQuery({
    queryKey: ['assessments', 'progress'],
    queryFn: () => api<AssessmentProgress>('/assessments/me/progress'),
  })
  const history = useQuery({
    queryKey: ['assessments', 'history'],
    queryFn: () => api<Paginated<AssessmentAttemptHistoryItem>>('/assessments/me/history?page_size=5'),
  })

  if (isLoading) return <div className="app-shell"><LoadingState label="Loading assessments" /></div>
  if (error || !data) return <div className="app-shell"><ErrorState error={error} retry={() => void refetch()} /></div>

  return (
    <div className="app-shell enter-subtle">
      <PageHeading
        code="assessments"
        title="Domain assessments"
        description="Short multiple-choice assessments graded on the server. Each attempt is saved to your private history and awards XP."
      />
      {progress.data && progress.data.total_attempts > 0 && (
        <div className="grid gap-4 md:grid-cols-[1fr_2fr]">
          <div className="panel p-5">
            <p className="text-xs text-muted">Assessment average</p>
            <p className="mt-2 font-mono text-[28px] leading-none text-ink tabular-nums">{progress.data.average_score ?? '—'}%</p>
            <p className="mt-2 font-mono text-[11px] text-muted">{progress.data.total_attempts} attempt(s) recorded</p>
          </div>
          <div className="panel p-5">
            <p className="text-xs text-muted">Average by domain</p>
            <div className="mt-3 flex flex-wrap gap-2">
              {progress.data.by_domain.map((row) => (
                <span key={row.domain} className="tag">
                  {categoryLabel(row.domain)} · {row.average_score ?? '—'}% ({row.attempts})
                </span>
              ))}
            </div>
          </div>
        </div>
      )}

      <div className="mt-6 grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {data.items.map((item) => (
          <div key={item.id} className="panel flex flex-col p-5">
            <div className="flex items-start justify-between gap-3">
              <span className="tag tag-accent">{categoryLabel(item.domain)}</span>
              <span className="tag">{difficultyLabel(item.difficulty)}</span>
            </div>
            <h2 className="mt-3 text-[16px] font-medium text-ink">{item.title}</h2>
            <p className="mt-2 flex-1 text-[13px] leading-relaxed text-secondary">{item.description}</p>
            <p className="mt-3 font-mono text-[11px] text-muted">
              {item.question_count} questions · best {item.best_score === null ? '—' : `${item.best_score}%`} · {item.attempts} attempt(s)
            </p>
            <div className="mt-4">
              <Link to={`/assessments/${item.id}`} className="btn btn-primary btn-sm w-full justify-center">
                {item.attempts > 0 ? 'Retake assessment' : 'Start assessment'}
              </Link>
            </div>
          </div>
        ))}
      </div>

      {history.data && history.data.items.length > 0 && (
        <div className="panel mt-8 overflow-hidden">
          <div className="border-b border-line px-5 py-3">
            <h2 className="text-[15px] font-medium text-ink">Recent attempts</h2>
          </div>
          <div className="divide-y divide-line">
            {history.data.items.map((row) => (
              <div key={row.id} className="flex flex-wrap items-center justify-between gap-2 px-5 py-3 text-[13px]">
                <div>
                  <p className="font-medium text-ink">{row.assessment_title}</p>
                  <p className="font-mono text-[11px] text-muted">{formatDate(row.completed_at)} · +{row.xp_earned} XP</p>
                </div>
                <div className="flex items-center gap-2">
                  <span className="tag">{row.correct_count}/{row.total_questions}</span>
                  <span className={`tag ${row.score >= 80 ? 'tag-success' : row.score >= 60 ? 'tag-warning' : 'tag-danger'}`}>{row.score}%</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

export function AssessmentRunnerPage() {
  const { id = '' } = useParams()
  const queryClient = useQueryClient()
  const [answers, setAnswers] = useState<Record<string, string>>({})
  const [submissionKey, setSubmissionKey] = useState(localKey)
  const [result, setResult] = useState<AssessmentAttemptResult | null>(null)
  const [startedAt, setStartedAt] = useState(() => Date.now())

  const detail = useQuery({
    queryKey: ['assessment', id],
    queryFn: () => api<AssessmentDetail>(`/assessments/${id}`),
    enabled: Boolean(id),
  })
  const submit = useMutation({
    mutationFn: () =>
      api<AssessmentAttemptResult>(`/assessments/${id}/attempts`, {
        method: 'POST',
        body: JSON.stringify({
          answers,
          submission_key: submissionKey,
          duration_seconds: Math.min(7200, Math.max(0, Math.round((Date.now() - startedAt) / 1000))),
        }),
      }),
    onSuccess: (res) => {
      setResult(res)
      void queryClient.invalidateQueries({ queryKey: ['assessments'] })
      void queryClient.invalidateQueries({ queryKey: ['dashboard'] })
    },
  })

  useEffect(() => {
    setAnswers({})
    setResult(null)
    setSubmissionKey(localKey())
    setStartedAt(Date.now())
  }, [id])

  if (detail.isLoading) return <div className="app-shell"><LoadingState label="Loading assessment" /></div>
  if (detail.error || !detail.data) {
    return <div className="app-shell"><ErrorState error={detail.error} retry={() => void detail.refetch()} /></div>
  }
  const assessment = detail.data
  const answered = Object.keys(answers).length

  function retake() {
    setAnswers({})
    setResult(null)
    setSubmissionKey(localKey())
    setStartedAt(Date.now())
  }

  return (
    <div className="app-shell enter-subtle">
      <PageHeading
        code={`assessments/${assessment.domain}`}
        title={assessment.title}
        description={assessment.description}
        action={<Link to="/assessments" className="btn btn-secondary btn-sm">All assessments</Link>}
      />

      {result ? (
        <div className="space-y-4">
          <div className="panel p-6">
            <div className="flex flex-wrap items-center gap-3">
              <span className={`tag ${result.score >= 80 ? 'tag-success' : result.score >= 60 ? 'tag-warning' : 'tag-danger'}`}>{result.score}%</span>
              <span className="tag">{result.correct_count} of {result.total_questions} correct</span>
              <span className="tag tag-accent">+{result.xp_earned} XP</span>
              {result.duplicate && <span className="tag tag-warning">Duplicate submission returned from history</span>}
            </div>
            <p className="mt-3 text-[13px] text-secondary">
              Total XP {result.total_xp} · Level {result.level} · Streak {result.streak_days} day(s)
            </p>
            <div className="mt-4 flex flex-wrap gap-3">
              <button type="button" onClick={retake} className="btn btn-primary btn-sm">Retake assessment</button>
              <Link to="/assessments" className="btn btn-secondary btn-sm">Back to assessments</Link>
            </div>
          </div>
          {result.results.map((r, index) => (
            <div key={r.question_id} className="panel p-5">
              <div className="flex items-start justify-between gap-3">
                <p className="text-[14px] font-medium text-ink">{index + 1}. {r.prompt}</p>
                <span className={`tag ${r.is_correct ? 'tag-success' : 'tag-danger'}`}>{r.is_correct ? 'Correct' : 'Incorrect'}</span>
              </div>
              <p className="mt-2 text-[13px] text-secondary">
                Your answer: <span className="font-mono">{r.selected_key ?? 'not answered'}</span> · Correct answer: <span className="font-mono">{r.correct_key}</span>
              </p>
              <p className="mt-2 text-[13px] leading-relaxed text-secondary">{r.explanation}</p>
            </div>
          ))}
        </div>
      ) : (
        <form
          className="space-y-4"
          onSubmit={(event: FormEvent) => {
            event.preventDefault()
            submit.mutate()
          }}
        >
          {assessment.questions.map((q, index) => (
            <fieldset key={q.id} className="panel p-5">
              <legend className="sr-only">{q.prompt}</legend>
              <p className="text-[14px] font-medium text-ink">{index + 1}. {q.prompt}</p>
              <div className="mt-3 space-y-2">
                {q.options.map((option) => (
                  <label
                    key={option.key}
                    className="flex cursor-pointer items-start gap-2.5 rounded-[2px] border border-line bg-rail px-3 py-2 text-[13px] text-secondary transition-colors hover:border-line-strong hover:text-ink"
                  >
                    <input
                      type="radio"
                      name={q.id}
                      value={option.key}
                      checked={answers[q.id] === option.key}
                      onChange={() => setAnswers((prev) => ({ ...prev, [q.id]: option.key }))}
                      className="mt-0.5"
                    />
                    <span>
                      <span className="mr-1.5 font-mono text-muted">{option.key}.</span>
                      {option.text}
                    </span>
                  </label>
                ))}
              </div>
            </fieldset>
          ))}
          {submit.error && <Alert tone="danger" title="Could not submit">{errorMessage(submit.error)}</Alert>}
          <div className="flex flex-wrap items-center gap-3">
            <button type="submit" className="btn btn-primary" disabled={submit.isPending || answered === 0}>
              {submit.isPending ? 'Grading…' : `Submit answers (${answered}/${assessment.questions.length})`}
            </button>
            <span className="text-xs text-muted">Answers are graded on the server. Unanswered questions score zero.</span>
          </div>
          <p className="text-xs text-muted">
            A submission key protects against accidental double-clicks; resubmitting the same attempt returns the stored result.
          </p>
        </form>
      )}
    </div>
  )
}

// ---------------------------------------------------------------------------
// Learner: multi-domain detection lab
// ---------------------------------------------------------------------------

export function DetectionLabPage() {
  const queryClient = useQueryClient()
  const [tab, setTab] = useState<'network' | 'text' | 'malware' | 'hash'>('text')
  const [file, setFile] = useState<File | null>(null)
  const [filename, setFilename] = useState('')
  const [sha256, setSha256] = useState('')
  const [features, setFeatures] = useState<Record<string, string>>({})
  const [textTask, setTextTask] = useState<'phishing_text' | 'malicious_url'>('phishing_text')
  const [textInput, setTextInput] = useState('')
  const [hashFile, setHashFile] = useState<File | null>(null)
  const [hashText, setHashText] = useState('')

  const catalog = useQuery({
    queryKey: ['models', 'catalog'],
    queryFn: () => api<ActiveModelCatalog>('/models/catalog'),
  })
  const history = useQuery({
    queryKey: ['detect', 'history'],
    queryFn: () => api<Paginated<DetectionFinding>>('/detect/history/me?page_size=8'),
  })
  const networkModel = catalog.data?.items.find((m) => m.task === 'network_flow')
  const malwareModel = catalog.data?.items.find((m) => m.task === 'malware_static')
  const malwareFeatures = malwareModel?.feature_schema.feature_columns ?? []
  const textModel = catalog.data?.items.find((m) => m.task === textTask)

  useEffect(() => {
    if (malwareModel) {
      setFeatures(Object.fromEntries(malwareFeatures.map((f) => [f, ''])))
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [malwareModel?.id])

  const networkMutation = useMutation({
    mutationFn: () => {
      if (!file) throw new Error('Choose a CSV file first.')
      const form = new FormData()
      form.append('file', file)
      return api<NetworkAnalysisResponse>('/detect/network', { method: 'POST', body: form })
    },
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['detect', 'history'] }),
  })
  const malwareMutation = useMutation({
    mutationFn: () => {
      const numeric: Record<string, string> = {}
      for (const [key, value] of Object.entries(features)) {
        if (value.trim() !== '') numeric[key] = value.trim()
      }
      return api<MalwareAnalysisResponse>('/detect/malware', {
        method: 'POST',
        body: JSON.stringify({
          filename: filename.trim() || 'sample',
          sha256: sha256.trim() || undefined,
          features: numeric,
        }),
      })
    },
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['detect', 'history'] }),
  })
  const textMutation = useMutation({
    mutationFn: () => {
      const texts = textInput.split('\n').map((line) => line.trim()).filter(Boolean)
      if (texts.length === 0) throw new Error('Enter at least one line of text first.')
      if (texts.length > 50) throw new Error('Enter at most 50 lines per batch.')
      return api<TextAnalysisResponse>('/detect/text', {
        method: 'POST',
        body: JSON.stringify({ task: textTask, texts }),
      })
    },
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['detect', 'history'] }),
  })
  const hashMutation = useMutation({
    mutationFn: (vars: { file?: File; hash?: string }) => {
      if (vars.file) {
        const form = new FormData()
        form.append('file', vars.file)
        return api<HashAnalysisResponse>('/detect/hash', { method: 'POST', body: form })
      }
      if (vars.hash && vars.hash.trim()) {
        return api<HashAnalysisResponse>('/detect/hash/lookup', {
          method: 'POST',
          body: JSON.stringify({ sha256: vars.hash.trim() }),
        })
      }
      throw new Error('Choose a file or enter a SHA-256 hash first.')
    },
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['detect', 'history'] }),
  })

  return (
    <div className="app-shell enter-subtle">
      <PageHeading
        code="detect"
        title="Detection lab"
        description="Run uploaded network-flow records, message or URL text, static file features or a SHA-256 hash through the detection tools. No live traffic capture and no file execution."
      />

      <div className="mb-5 flex flex-wrap gap-1 border-b border-line pb-3">
        {([
          ['text', 'Message and URL text'],
          ['network', 'Network flows'],
          ['malware', 'Static malware features'],
          ['hash', 'File hash lookup'],
        ] as const).map(([key, label]) => (
          <button
            key={key}
            type="button"
            onClick={() => setTab(key)}
            className={`inline-flex h-8 items-center rounded-control px-3 text-xs font-medium transition-colors ${
              tab === key ? 'bg-raised text-accent-ink' : 'text-secondary hover:text-ink'
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === 'network' && (
        <div className="space-y-4">
          {!networkModel && (
            <Alert tone="warning" title="No active network-flow model">
              An administrator must upload a network_flow dataset, train a model version, approve it and activate it before this detector works.
            </Alert>
          )}
          {networkModel && (
            <div className="panel p-5">
              <p className="text-[13px] text-secondary">
                Active model: <span className="font-mono text-ink">{networkModel.name}</span> · accuracy {pct(networkModel.metrics.accuracy)} · expected
                features: <span className="font-mono">{networkModel.feature_schema.feature_columns?.join(', ')}</span>
              </p>
              <form
                className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-end"
                onSubmit={(event) => {
                  event.preventDefault()
                  networkMutation.mutate()
                }}
              >
                <div className="flex-1">
                  <label className="label" htmlFor="flow-file">Flow CSV (up to 2 MB, at most 500 rows)</label>
                  <input
                    id="flow-file"
                    type="file"
                    accept=".csv,text/csv"
                    className="field py-1.5 text-xs"
                    onChange={(e) => setFile(e.target.files?.[0] ?? null)}
                  />
                </div>
                <button type="submit" className="btn btn-primary" disabled={!file || networkMutation.isPending}>
                  {networkMutation.isPending ? 'Analysing…' : 'Analyse flows'}
                </button>
              </form>
              {networkMutation.error && <div className="mt-3"><Alert tone="danger" title="Analysis failed">{errorMessage(networkMutation.error)}</Alert></div>}
            </div>
          )}
          {networkMutation.data && <NetworkResult result={networkMutation.data} />}
        </div>
      )}

      {tab === 'text' && (
        <div className="space-y-4">
          {!textModel && (
            <Alert tone="warning" title={`No active ${TASK_LABELS[textTask] ?? textTask} model`}>
              An administrator must upload a dataset for this task, train a model version, approve it and activate it before text analysis works.
            </Alert>
          )}
          <div className="panel p-5">
            <p className="text-[13px] text-secondary">
              {textModel ? (
                <>
                  Active model: <span className="font-mono text-ink">{textModel.name}</span> · accuracy {pct(textModel.metrics.accuracy)}
                </>
              ) : (
                'Text analysis uses the active model for the selected task.'
              )}
            </p>
            <form
              className="mt-4 space-y-3"
              onSubmit={(event) => {
                event.preventDefault()
                textMutation.mutate()
              }}
            >
              <Field label="Task" id="text-task">
                <select
                  id="text-task"
                  className="field"
                  value={textTask}
                  onChange={(e) => {
                    setTextTask(e.target.value as 'phishing_text' | 'malicious_url')
                    textMutation.reset()
                  }}
                >
                  <option value="phishing_text">Phishing message text</option>
                  <option value="malicious_url">Malicious URL text</option>
                </select>
              </Field>
              <Field label="Texts (one per line, up to 50 lines)" id="text-input" hint="Raw text is sent for classification and is not stored in threat findings.">
                <textarea
                  id="text-input"
                  className="field min-h-[120px]"
                  value={textInput}
                  onChange={(e) => setTextInput(e.target.value)}
                  placeholder="URGENT: verify your password at https://example.com now"
                />
              </Field>
              <button type="submit" className="btn btn-primary" disabled={!textModel || textMutation.isPending}>
                {textMutation.isPending ? 'Analysing…' : 'Analyse text batch'}
              </button>
            </form>
            {textMutation.error && <div className="mt-3"><Alert tone="danger" title="Analysis failed">{errorMessage(textMutation.error)}</Alert></div>}
          </div>
          {textMutation.data && <TextResult result={textMutation.data} />}
        </div>
      )}

      {tab === 'malware' && (
        <div className="space-y-4">
          {!malwareModel && (
            <Alert tone="warning" title="No active static-malware model">
              An administrator must upload a malware_static dataset, train a model version, approve it and activate it before this detector works.
            </Alert>
          )}
          {malwareModel && (
            <div className="panel p-5">
              <p className="text-[13px] text-secondary">
                Active model: <span className="font-mono text-ink">{malwareModel.name}</span> · accuracy {pct(malwareModel.metrics.accuracy)}
              </p>
              <form
                className="mt-4 space-y-4"
                onSubmit={(event) => {
                  event.preventDefault()
                  malwareMutation.mutate()
                }}
              >
                <div className="grid gap-4 sm:grid-cols-2">
                  <Field label="File name" id="mal-filename">
                    <input id="mal-filename" className="field" value={filename} onChange={(e) => setFilename(e.target.value)} placeholder="invoice.exe" />
                  </Field>
                  <Field label="SHA-256 (optional, caller supplied)" id="mal-hash">
                    <input id="mal-hash" className="field" value={sha256} onChange={(e) => setSha256(e.target.value)} placeholder="64 hex characters" />
                  </Field>
                </div>
                <div>
                  <p className="label">Static features expected by the active model</p>
                  <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                    {malwareFeatures.map((feature) => (
                      <div key={feature}>
                        <label className="mb-1 block font-mono text-[11px] text-muted" htmlFor={`feature-${feature}`}>{feature}</label>
                        <input
                          id={`feature-${feature}`}
                          className="field"
                          inputMode="decimal"
                          value={features[feature] ?? ''}
                          onChange={(e) => setFeatures((prev) => ({ ...prev, [feature]: e.target.value }))}
                          placeholder="numeric value"
                        />
                      </div>
                    ))}
                  </div>
                  <p className="mt-2 text-xs text-muted">Missing features are median-imputed by the pipeline. Cordon never uploads or executes the file itself.</p>
                </div>
                <button type="submit" className="btn btn-primary" disabled={malwareMutation.isPending}>
                  {malwareMutation.isPending ? 'Classifying…' : 'Classify static features'}
                </button>
              </form>
              {malwareMutation.error && <div className="mt-3"><Alert tone="danger" title="Analysis failed">{errorMessage(malwareMutation.error)}</Alert></div>}
            </div>
          )}
          {malwareMutation.data && <MalwareResult result={malwareMutation.data} />}
        </div>
      )}

      {tab === 'hash' && (
        <div className="space-y-4">
          <div className="panel p-5">
            <p className="text-[13px] text-secondary">
              Cordon computes the SHA-256 hash of an uploaded file in memory and checks it against configured hash sources. The file is never stored or executed.
            </p>
            <form
              className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-end"
              onSubmit={(event) => {
                event.preventDefault()
                hashMutation.mutate({ file: hashFile ?? undefined })
              }}
            >
              <div className="flex-1">
                <label className="label" htmlFor="hash-file">File to hash (any type, size limit applies)</label>
                <input
                  id="hash-file"
                  type="file"
                  className="field py-1.5 text-xs"
                  onChange={(e) => setHashFile(e.target.files?.[0] ?? null)}
                />
              </div>
              <button type="submit" className="btn btn-primary" disabled={!hashFile || hashMutation.isPending}>
                {hashMutation.isPending ? 'Checking…' : 'Hash and look up'}
              </button>
            </form>
            <div className="mt-5 border-t border-line pt-4">
              <p className="label">Or look up a SHA-256 hash directly</p>
              <form
                className="mt-2 flex flex-col gap-3 sm:flex-row sm:items-end"
                onSubmit={(event) => {
                  event.preventDefault()
                  hashMutation.mutate({ hash: hashText })
                }}
              >
                <div className="flex-1">
                  <input
                    aria-label="SHA-256 hash"
                    className="field font-mono text-xs"
                    value={hashText}
                    onChange={(e) => setHashText(e.target.value)}
                    placeholder="64 hexadecimal characters"
                  />
                </div>
                <button type="submit" className="btn btn-secondary" disabled={!hashText.trim() || hashMutation.isPending}>
                  Look up hash
                </button>
              </form>
            </div>
            {hashMutation.error && <div className="mt-3"><Alert tone="danger" title="Lookup failed">{errorMessage(hashMutation.error)}</Alert></div>}
          </div>
          {hashMutation.data && <HashResult result={hashMutation.data} />}
        </div>
      )}

      <div className="panel mt-8 overflow-hidden">
        <div className="border-b border-line px-5 py-3">
          <h2 className="text-[15px] font-medium text-ink">My detection history</h2>
        </div>
        {history.data && history.data.items.length > 0 ? (
          <div className="divide-y divide-line">
            {history.data.items.map((row) => (
              <div key={row.id} className="flex flex-wrap items-center justify-between gap-2 px-5 py-3 text-[13px]">
                <div>
                  <p className="font-medium text-ink">{categoryLabel(row.category)} · {row.label}</p>
                  <p className="font-mono text-[11px] text-muted">{formatDate(row.created_at)} · {row.source} · status {row.status}</p>
                </div>
                <span className={`tag ${severityTone(row.severity)}`}>{row.severity}</span>
              </div>
            ))}
          </div>
        ) : (
          <p className="px-5 py-6 text-[13px] text-muted">No analyses yet. Results appear here for your account only.</p>
        )}
      </div>
    </div>
  )
}

function NetworkResult({ result }: { result: NetworkAnalysisResponse }) {
  return (
    <div className="space-y-4">
      {result.validation_warnings.length > 0 && (
        <Alert tone="warning" title="Model input warnings">
          <ul className="list-disc space-y-1 pl-5 text-[13px]">
            {result.validation_warnings.map((w) => <li key={w}>{w}</li>)}
          </ul>
        </Alert>
      )}
      <div className="panel p-5">
        <div className="flex flex-wrap items-center gap-2">
          <span className={`tag ${severityTone(result.severity)}`}>Severity: {result.severity}</span>
          <span className="tag">{result.rows_analysed} flows</span>
          <span className="tag tag-danger">{result.flagged_count} flagged</span>
          <span className="tag tag-success">{result.benign_count} benign</span>
          <span className="tag">engine: {result.engine}</span>
        </div>
        <p className="mt-3 text-[13px] leading-relaxed text-secondary">{result.summary}</p>
        {result.detected_patterns.length > 0 && (
          <div className="mt-3 flex flex-wrap gap-2">
            {result.detected_patterns.map((p) => <span key={p} className="tag tag-warning">{p}</span>)}
          </div>
        )}
        <p className="mt-3 text-xs text-muted">{result.model_confidence_note}</p>
        <ul className="mt-3 list-disc space-y-1 pl-5 text-[13px] text-secondary">
          {result.recommended_actions.map((a) => <li key={a}>{a}</li>)}
        </ul>
        <p className="mt-3 text-xs text-muted">{result.disclaimer}</p>
      </div>
      <div className="panel overflow-hidden">
        <div className="border-b border-line px-5 py-3">
          <h2 className="text-[15px] font-medium text-ink">Per-flow predictions {result.rows_truncated ? '(first 100 rows shown)' : ''}</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-[13px]">
            <thead className="border-b border-line font-mono text-[11px] text-muted">
              <tr>
                <th className="px-4 py-2">Row</th>
                <th className="px-4 py-2">Model label</th>
                <th className="px-4 py-2">Confidence</th>
                <th className="px-4 py-2">Suggested pattern</th>
                <th className="px-4 py-2">Risk</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {result.rows.map((row) => (
                <tr key={row.row}>
                  <td className="px-4 py-2 font-mono text-muted">{row.row}</td>
                  <td className="px-4 py-2 text-ink">{row.label}</td>
                  <td className="px-4 py-2 font-mono">{row.confidence === null ? '—' : row.confidence.toFixed(3)}</td>
                  <td className="px-4 py-2 text-secondary">{row.suggested_pattern}</td>
                  <td className="px-4 py-2"><span className={`tag ${severityTone(row.risk)}`}>{row.risk}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

function TextResult({ result }: { result: TextAnalysisResponse }) {
  return (
    <div className="space-y-4">
      {result.drift_warnings.length > 0 && (
        <Alert tone="warning" title="Possible input drift">
          <ul className="list-disc space-y-1 pl-5 text-[13px]">
            {result.drift_warnings.map((w) => <li key={w}>{w}</li>)}
          </ul>
        </Alert>
      )}
      <div className="panel p-5">
        <div className="flex flex-wrap items-center gap-2">
          <span className={`tag ${severityTone(result.severity)}`}>Severity: {result.severity}</span>
          <span className="tag">{result.texts_analysed} texts</span>
          <span className="tag tag-danger">{result.flagged_count} flagged</span>
          <span className="tag tag-success">{result.benign_count} benign</span>
          <span className="tag">engine: {result.engine}</span>
        </div>
        <p className="mt-3 text-[13px] leading-relaxed text-secondary">{result.summary}</p>
        <p className="mt-3 text-xs text-muted">{result.model_confidence_note}</p>
        <ul className="mt-3 list-disc space-y-1 pl-5 text-[13px] text-secondary">
          {result.recommended_actions.map((a) => <li key={a}>{a}</li>)}
        </ul>
        <p className="mt-3 text-xs text-muted">{result.disclaimer}</p>
      </div>
      <div className="panel overflow-hidden">
        <div className="border-b border-line px-5 py-3">
          <h2 className="text-[15px] font-medium text-ink">Predictions</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-[13px]">
            <thead className="border-b border-line font-mono text-[11px] text-muted">
              <tr>
                <th className="px-4 py-2">Text</th>
                <th className="px-4 py-2">Model label</th>
                <th className="px-4 py-2">Confidence</th>
                <th className="px-4 py-2">Risk</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {result.predictions.map((row) => (
                <tr key={row.index}>
                  <td className="px-4 py-2 font-mono text-muted">#{row.index}</td>
                  <td className="px-4 py-2 text-ink">{row.label}</td>
                  <td className="px-4 py-2 font-mono">{row.confidence === null ? '—' : row.confidence.toFixed(3)}</td>
                  <td className="px-4 py-2"><span className={`tag ${severityTone(row.risk)}`}>{row.risk}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

function HashResult({ result }: { result: HashAnalysisResponse }) {
  const lookup = result.lookup
  const verdict = lookup.matched === true
    ? { tone: 'tag-danger', label: 'Match found' }
    : lookup.matched === false
      ? { tone: 'tag-success', label: 'No match' }
      : { tone: 'tag-warning', label: 'Not configured' }
  return (
    <div className="panel p-5">
      <div className="flex flex-wrap items-center gap-2">
        <span className={`tag ${verdict.tone}`}>{verdict.label}</span>
        {lookup.source && <span className="tag">source: {lookup.source}</span>}
        {lookup.family && <span className="tag tag-danger">family: {lookup.family}</span>}
        {result.size_bytes !== null && <span className="tag">{result.size_bytes} bytes</span>}
      </div>
      <p className="mt-3 break-all font-mono text-[12px] text-ink">{result.sha256}</p>
      <p className="mt-3 text-[13px] leading-relaxed text-secondary">{lookup.note}</p>
      {lookup.sources_configured.length === 0 && (
        <p className="mt-2 text-xs text-muted">No sources configured: set MALWARE_HASH_BLOCKLIST or HASH_LOOKUP_URL on the backend.</p>
      )}
      {lookup.checked_sources.length > 0 && (
        <p className="mt-2 font-mono text-[11px] text-muted">Checked: {lookup.checked_sources.join(', ')}</p>
      )}
      <ul className="mt-3 list-disc space-y-1 pl-5 text-[13px] text-secondary">
        {result.recommended_actions.map((a) => <li key={a}>{a}</li>)}
      </ul>
      <p className="mt-3 text-xs text-muted">{result.disclaimer}</p>
    </div>
  )
}

function MalwareResult({ result }: { result: MalwareAnalysisResponse }) {
  return (
    <div className="panel p-5">
      <div className="flex flex-wrap items-center gap-2">
        <span className={`tag ${severityTone(result.risk_level)}`}>Risk: {result.risk_level}</span>
        <span className="tag">Label: {result.label}</span>
        <span className="tag">Confidence: {result.confidence === null ? '—' : result.confidence.toFixed(3)}</span>
        <span className="tag">engine: {result.engine}</span>
      </div>
      <p className="mt-3 text-[13px] leading-relaxed text-secondary">{result.explanation}</p>
      {result.hash_lookup && (
        <div className="mt-3 rounded-[2px] border border-line bg-rail px-3 py-2 text-[12px] text-secondary">
          <p>
            <span className="text-ink">Hash lookup: </span>
            {result.hash_lookup.matched === true
              ? `match in ${result.hash_lookup.source}${result.hash_lookup.family ? ` (${result.hash_lookup.family})` : ''}`
              : result.hash_lookup.matched === false
                ? 'no match in configured sources'
                : 'no source configured'}
          </p>
          <p className="mt-1">{result.hash_lookup.note}</p>
        </div>
      )}
      {result.indicators.length > 0 && (
        <ul className="mt-3 space-y-1 text-[13px] text-secondary">
          {result.indicators.map((ind, idx) => (
            <li key={idx}><span className="text-ink">{ind.label}</span> — {ind.detail}</li>
          ))}
        </ul>
      )}
      <p className="mt-3 text-xs font-medium text-warn-ink">Caveats</p>
      <ul className="mt-1 list-disc space-y-1 pl-5 text-[13px] text-secondary">
        {result.caveats.map((c) => <li key={c}>{c}</li>)}
      </ul>
      <ul className="mt-3 list-disc space-y-1 pl-5 text-[13px] text-secondary">
        {result.recommended_actions.map((a) => <li key={a}>{a}</li>)}
      </ul>
      <p className="mt-3 text-xs text-muted">{result.disclaimer}</p>
    </div>
  )
}

// ---------------------------------------------------------------------------
// Learner: education modules
// ---------------------------------------------------------------------------

export function ModulesPage() {
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['modules'],
    queryFn: () => api<{ items: EducationModuleSummary[] }>('/modules'),
  })
  if (isLoading) return <div className="app-shell"><LoadingState label="Loading modules" /></div>
  if (error || !data) return <div className="app-shell"><ErrorState error={error} retry={() => void refetch()} /></div>
  return (
    <div className="app-shell enter-subtle">
      <PageHeading
        code="modules"
        title="Security education modules"
        description="Defensive lessons for web application security and IoT security, with recognition tips and prevention patterns. No live systems are scanned."
      />
      <div className="grid gap-4 md:grid-cols-2">
        {data.items.map((module) => (
          <div key={module.domain} className="panel flex flex-col p-6">
            <span className="tag tag-accent">{module.lesson_count} lessons</span>
            <h2 className="mt-3 text-[18px] font-medium text-ink">{module.title}</h2>
            <p className="mt-2 flex-1 text-[13px] leading-relaxed text-secondary">{module.description}</p>
            <p className="mt-3 text-xs text-muted">{module.safety_scope}</p>
            <div className="mt-4">
              <Link to={`/modules/${module.domain}`} className="btn btn-primary btn-sm">Open module</Link>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

export function ModuleDetailPage() {
  const { domain = '' } = useParams()
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['module', domain],
    queryFn: () => api<EducationModule>(`/modules/${domain}`),
    enabled: Boolean(domain),
  })
  if (isLoading) return <div className="app-shell"><LoadingState label="Loading module" /></div>
  if (error || !data) return <div className="app-shell"><ErrorState error={error} retry={() => void refetch()} /></div>
  return (
    <div className="app-shell enter-subtle">
      <PageHeading
        code={`modules/${data.domain}`}
        title={data.title}
        description={data.description}
        action={<Link to="/modules" className="btn btn-secondary btn-sm">All modules</Link>}
      />
      <Alert tone="info" title="Scope">{data.safety_scope}</Alert>
      <div className="mt-6 space-y-5">
        {data.lessons.map((lesson, index) => (
          <article key={lesson.slug} className="panel p-6">
            <p className="font-mono text-[11px] text-muted">LESSON {String(index + 1).padStart(2, '0')}</p>
            <h2 className="mt-1 text-[18px] font-medium text-ink">{lesson.title}</h2>
            <p className="mt-2 text-[13px] leading-relaxed text-secondary">{lesson.summary}</p>
            <div className="mt-4 grid gap-5 lg:grid-cols-2">
              <div>
                <h3 className="text-[13px] font-medium text-ink">How it works</h3>
                <ul className="mt-2 list-disc space-y-1 pl-5 text-[13px] text-secondary">
                  {lesson.how_it_works.map((item) => <li key={item}>{item}</li>)}
                </ul>
              </div>
              <div>
                <h3 className="text-[13px] font-medium text-ink">How to recognise it</h3>
                <ul className="mt-2 list-disc space-y-1 pl-5 text-[13px] text-secondary">
                  {lesson.how_to_recognise.map((item) => <li key={item}>{item}</li>)}
                </ul>
              </div>
              <div>
                <h3 className="text-[13px] font-medium text-ink">Potential impact</h3>
                <ul className="mt-2 list-disc space-y-1 pl-5 text-[13px] text-secondary">
                  {lesson.impact.map((item) => <li key={item}>{item}</li>)}
                </ul>
              </div>
              <div>
                <h3 className="text-[13px] font-medium text-ink">How to prevent it</h3>
                <ul className="mt-2 list-disc space-y-1 pl-5 text-[13px] text-secondary">
                  {lesson.prevention.map((item) => <li key={item}>{item}</li>)}
                </ul>
              </div>
            </div>
            <div className="mt-4 rounded-[2px] border border-line bg-rail px-4 py-3 text-[13px] text-secondary">
              <span className="font-medium text-ink">Safe example: </span>{lesson.example}
            </div>
          </article>
        ))}
      </div>
    </div>
  )
}

// ---------------------------------------------------------------------------
// Admin: datasets
// ---------------------------------------------------------------------------

export function AdminDatasetsPage() {
  const queryClient = useQueryClient()
  const [task, setTask] = useState('network_flow')
  const [name, setName] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [actionError, setActionError] = useState('')

  const schemas = useQuery({
    queryKey: ['admin', 'dataset-schemas'],
    queryFn: () => api<{ items: DatasetProfile[] }>('/admin/datasets/schemas'),
  })
  const list = useQuery({
    queryKey: ['admin', 'datasets'],
    queryFn: () => api<Paginated<DatasetSummary>>('/admin/datasets?page_size=50'),
  })
  const detail = useQuery({
    queryKey: ['admin', 'dataset', selectedId],
    queryFn: () => api<DatasetDetail>(`/admin/datasets/${selectedId}`),
    enabled: Boolean(selectedId),
  })
  const upload = useMutation({
    mutationFn: () => {
      if (!file) throw new Error('Choose a CSV or JSON file.')
      const form = new FormData()
      form.append('file', file)
      form.append('task', task)
      form.append('name', name)
      return api<DatasetDetail>('/admin/datasets', { method: 'POST', body: form })
    },
    onSuccess: (res) => {
      setSelectedId(res.id)
      setName('')
      setFile(null)
      void queryClient.invalidateQueries({ queryKey: ['admin', 'datasets'] })
      void queryClient.invalidateQueries({ queryKey: ['admin', 'overview'] })
    },
  })
  const archive = useMutation({
    mutationFn: (id: string) => api<DatasetSummary>(`/admin/datasets/${id}/archive`, { method: 'POST' }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['admin', 'datasets'] })
      void queryClient.invalidateQueries({ queryKey: ['admin', 'dataset', selectedId] })
    },
  })
  const remove = useMutation({
    mutationFn: (id: string) => api<void>(`/admin/datasets/${id}`, { method: 'DELETE' }),
    onSuccess: (_data, id) => {
      if (selectedId === id) setSelectedId(null)
      setActionError('')
      void queryClient.invalidateQueries({ queryKey: ['admin', 'datasets'] })
    },
    onError: (err) => setActionError(errorMessage(err)),
  })
  const profile = schemas.data?.items.find((p) => p.task === task)

  return (
    <div className="app-shell enter-subtle">
      <PageHeading
        code="admin/datasets"
        title="Dataset management"
        description="Upload labelled CSV or JSON datasets, inspect validation quality, preview rows and track which models use each dataset."
      />
      <AdminNav />

      <div className="grid gap-6 lg:grid-cols-[1fr_1.2fr]">
        <div className="panel p-5">
          <h2 className="text-[16px] font-medium text-ink">Upload dataset</h2>
          <form
            className="mt-4 space-y-4"
            onSubmit={(event) => {
              event.preventDefault()
              upload.mutate()
            }}
          >
            <Field label="ML task" id="ds-task" hint={profile ? profile.description : undefined}>
              <select id="ds-task" className="field" value={task} onChange={(e) => setTask(e.target.value)}>
                {Object.entries(TASK_LABELS).map(([key, label]) => (
                  <option key={key} value={key}>{label}</option>
                ))}
              </select>
            </Field>
            <Field label="Display name" id="ds-name" hint="Defaults to the file name when empty.">
              <input id="ds-name" className="field" value={name} onChange={(e) => setName(e.target.value)} maxLength={160} />
            </Field>
            <Field label="File (.csv or .json, max 5 MB)" id="ds-file">
              <input
                id="ds-file"
                type="file"
                accept=".csv,.json,text/csv,application/json"
                className="field py-1.5 text-xs"
                onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              />
            </Field>
            <button type="submit" className="btn btn-primary" disabled={!file || upload.isPending}>
              {upload.isPending ? 'Uploading and validating…' : 'Upload and validate'}
            </button>
            {upload.error && <Alert tone="danger" title="Upload failed">{errorMessage(upload.error)}</Alert>}
            {upload.data && (
              <Alert tone={upload.data.status === 'validated' ? 'success' : 'warning'} title={upload.data.status === 'validated' ? 'Dataset validated' : 'Dataset stored but invalid'}>
                {upload.data.row_count} rows · {upload.data.column_count} columns.
                {upload.data.validation.errors.length > 0 && (
                  <ul className="mt-1 list-disc pl-5">{upload.data.validation.errors.map((e) => <li key={e}>{e}</li>)}</ul>
                )}
              </Alert>
            )}
          </form>
          {profile && (
            <div className="mt-5 border-t border-line pt-4">
              <p className="text-xs font-medium text-ink">Supported schema</p>
              <p className="mt-1 text-xs text-secondary">{profile.required}</p>
              <pre className="mt-2 overflow-x-auto rounded-[2px] border border-line bg-rail p-3 font-mono text-[11px] text-secondary">{profile.sample_csv}</pre>
            </div>
          )}
        </div>

        <div className="panel overflow-hidden">
          <div className="border-b border-line px-5 py-3">
            <h2 className="text-[15px] font-medium text-ink">Uploaded datasets</h2>
          </div>
          {list.isLoading && <LoadingState label="Loading datasets" />}
          {list.error && <div className="p-5"><ErrorState error={list.error} retry={() => void list.refetch()} /></div>}
          {list.data && list.data.items.length === 0 && (
            <div className="p-5"><EmptyState title="No datasets yet">Upload a labelled CSV or JSON dataset to train a task-specific model.</EmptyState></div>
          )}
          {list.data && list.data.items.length > 0 && (
            <div className="divide-y divide-line">
              {list.data.items.map((row) => (
                <div key={row.id} className="flex flex-wrap items-center justify-between gap-2 px-5 py-3">
                  <div className="min-w-0">
                    <p className="truncate text-[13px] font-medium text-ink">{row.name}</p>
                    <p className="font-mono text-[11px] text-muted">
                      {TASK_LABELS[row.task] ?? row.task} · {row.row_count} rows · {(row.size_bytes / 1024).toFixed(1)} KB · {row.used_by_models} model(s)
                    </p>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className={`tag ${row.status === 'validated' ? 'tag-success' : row.status === 'invalid' ? 'tag-danger' : ''}`}>{row.status}</span>
                    <button type="button" className="btn btn-secondary btn-sm" onClick={() => setSelectedId(row.id)}>View</button>
                    {row.status !== 'archived' && (
                      <button type="button" className="btn btn-secondary btn-sm" onClick={() => archive.mutate(row.id)}>Archive</button>
                    )}
                    {row.used_by_models === 0 && (
                      <button type="button" className="btn btn-danger btn-sm" onClick={() => remove.mutate(row.id)}>Delete</button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
          {actionError && <div className="p-4"><Alert tone="danger" title="Delete blocked">{actionError}</Alert></div>}
        </div>
      </div>

      {selectedId && detail.data && (
        <div className="panel mt-6 overflow-hidden">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line px-5 py-3">
            <div>
              <h2 className="text-[15px] font-medium text-ink">{detail.data.name}</h2>
              <p className="font-mono text-[11px] text-muted">{detail.data.filename} · uploaded {formatDate(detail.data.created_at)}{detail.data.uploaded_by_name ? ` by ${detail.data.uploaded_by_name}` : ''}</p>
            </div>
            <button type="button" className="btn btn-ghost btn-sm" onClick={() => setSelectedId(null)}>Close</button>
          </div>
          <div className="grid gap-5 p-5 lg:grid-cols-2">
            <div>
              <h3 className="text-[13px] font-medium text-ink">Validation</h3>
              <div className="mt-2 space-y-2 text-[13px] text-secondary">
                <p>Label column: <span className="font-mono text-ink">{detail.data.validation.label_column ?? '—'}</span>{detail.data.validation.text_column ? <> · text column: <span className="font-mono text-ink">{detail.data.validation.text_column}</span></> : null}</p>
                <p>Features: <span className="font-mono text-ink">{detail.data.validation.feature_columns.length}</span> · duplicates: <span className="font-mono text-ink">{detail.data.validation.duplicate_rows}</span> · imbalance ratio: <span className="font-mono text-ink">{detail.data.validation.class_imbalance_ratio ?? '—'}</span></p>
                <div className="flex flex-wrap gap-1.5">
                  {Object.entries(detail.data.validation.classes).map(([label, count]) => (
                    <span key={label} className="tag">{label}: {count}</span>
                  ))}
                </div>
                {detail.data.validation.errors.length > 0 && (
                  <Alert tone="danger" title="Blocking errors">
                    <ul className="list-disc pl-5">{detail.data.validation.errors.map((e) => <li key={e}>{e}</li>)}</ul>
                  </Alert>
                )}
                {detail.data.validation.warnings.length > 0 && (
                  <Alert tone="warning" title="Warnings">
                    <ul className="list-disc pl-5">{detail.data.validation.warnings.map((w) => <li key={w}>{w}</li>)}</ul>
                  </Alert>
                )}
                {detail.data.used_by_model_names.length > 0 && (
                  <p>Used by models: <span className="font-mono text-ink">{detail.data.used_by_model_names.join(', ')}</span></p>
                )}
                {detail.data.used_by_runs.length > 0 && (
                  <div>
                    <p className="mb-1.5">Training runs using this dataset</p>
                    <div className="flex flex-wrap gap-1.5">
                      {detail.data.used_by_runs.map((run) => (
                        <span key={run.id} className="tag">
                          {ALGORITHM_LABELS[run.algorithm] ?? run.algorithm} · {run.status} · {formatDate(run.created_at)}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
            <div>
              <h3 className="text-[13px] font-medium text-ink">Preview (first {detail.data.preview.length} rows)</h3>
              <div className="mt-2 max-h-[320px] overflow-auto rounded-[2px] border border-line">
                <table className="w-full text-left text-[12px]">
                  <thead className="sticky top-0 border-b border-line bg-rail font-mono text-[11px] text-muted">
                    <tr>{detail.data.columns.map((col) => <th key={col} className="px-3 py-2">{col}</th>)}</tr>
                  </thead>
                  <tbody className="divide-y divide-line">
                    {detail.data.preview.map((r, idx) => (
                      <tr key={idx}>
                        {detail.data.columns.map((col) => (
                          <td key={col} className="max-w-[220px] truncate px-3 py-1.5 text-secondary">{String(r[col] ?? '')}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

// ---------------------------------------------------------------------------
// Admin: ML models
// ---------------------------------------------------------------------------

export function AdminModelsPage() {
  const queryClient = useQueryClient()
  const [datasetId, setDatasetId] = useState('')
  const [algorithm, setAlgorithm] = useState('logistic_regression')
  const [actionError, setActionError] = useState('')
  const [actionNotice, setActionNotice] = useState('')
  const [monitorId, setMonitorId] = useState<string | null>(null)

  const datasets = useQuery({
    queryKey: ['admin', 'datasets', 'validated'],
    queryFn: () => api<Paginated<DatasetSummary>>('/admin/datasets?status=validated&page_size=50'),
  })
  const versions = useQuery({
    queryKey: ['admin', 'models', 'versions'],
    queryFn: () => api<Paginated<ModelVersionRow>>('/admin/models/versions?page_size=50'),
  })
  const runs = useQuery({
    queryKey: ['admin', 'models', 'runs'],
    queryFn: () => api<Paginated<TrainingRunRow>>('/admin/models/runs?page_size=10'),
    refetchInterval: (query) => {
      const data = query.state.data as Paginated<TrainingRunRow> | undefined
      return data?.items.some((r) => r.status === 'queued' || r.status === 'running') ? 1500 : false
    },
  })
  const runsKey = runs.data?.items.map((r) => `${r.id}:${r.status}`).join(',') ?? ''
  useEffect(() => {
    if (runs.data?.items.some((r) => r.status === 'completed' || r.status === 'failed')) {
      void queryClient.invalidateQueries({ queryKey: ['admin', 'models', 'versions'] })
      void queryClient.invalidateQueries({ queryKey: ['admin', 'overview'] })
      void queryClient.invalidateQueries({ queryKey: ['models', 'catalog'] })
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [runsKey])
  const refresh = () => {
    void queryClient.invalidateQueries({ queryKey: ['admin', 'models'] })
    void queryClient.invalidateQueries({ queryKey: ['admin', 'overview'] })
    void queryClient.invalidateQueries({ queryKey: ['models', 'catalog'] })
  }
  const train = useMutation({
    mutationFn: () => {
      const ds = datasets.data?.items.find((d) => d.id === datasetId)
      if (!ds) throw new Error('Select a validated dataset first.')
      return api<{ run: TrainingRunRow; model_version: ModelVersionRow | null }>('/admin/models/train', {
        method: 'POST',
        body: JSON.stringify({ dataset_id: ds.id, task: ds.task, algorithm, queue: true }),
      })
    },
    onSuccess: (data) => {
      setActionError('')
      setActionNotice(
        data.model_version
          ? `${data.model_version.name} created as inactive version ${data.model_version.version}.`
          : `Training queued as run ${data.run.id.slice(0, 8)}. Progress and status update in the training runs list. New versions stay inactive until approved.`,
      )
      refresh()
    },
    onError: (err) => setActionError(errorMessage(err)),
  })
  const retrain = useMutation({
    mutationFn: (id: string) => api<TrainingRunRow>(`/admin/models/${id}/retrain`, { method: 'POST' }),
    onSuccess: (run) => {
      setActionError('')
      setActionNotice(`Retraining queued as run ${run.id.slice(0, 8)}. Progress and status update in the training runs list.`)
      refresh()
    },
    onError: (err) => setActionError(errorMessage(err)),
  })
  const lifecycle = useMutation({
    mutationFn: (vars: { id: string; action: 'approve' | 'activate' | 'deactivate' | 'rollback' | 'archive' }) =>
      api<ModelVersionRow>(`/admin/models/${vars.id}/${vars.action}`, { method: 'POST' }),
    onSuccess: () => {
      setActionError('')
      refresh()
      if (monitorId) void queryClient.invalidateQueries({ queryKey: ['admin', 'models', 'monitoring', monitorId] })
    },
    onError: (err) => setActionError(errorMessage(err)),
  })
  const monitoring = useQuery({
    queryKey: ['admin', 'models', 'monitoring', monitorId],
    queryFn: () => api<ModelMonitoringResponse>(`/admin/models/${monitorId}/monitoring`),
    enabled: Boolean(monitorId),
  })

  const selectedDataset = datasets.data?.items.find((d) => d.id === datasetId)

  return (
    <div className="app-shell enter-subtle">
      <PageHeading
        code="admin/models"
        title="ML training and models"
        description="Train task-specific models from uploaded datasets, compare evaluated metrics, approve versions and control activation or rollback. New versions never serve predictions until an administrator approves and activates them."
      />
      <AdminNav />

      <div className="grid gap-6 lg:grid-cols-[1fr_1.2fr]">
        <div className="panel p-5">
          <h2 className="text-[16px] font-medium text-ink">Train a model version</h2>
          {datasets.data && datasets.data.items.length === 0 ? (
            <div className="mt-4">
              <Alert tone="info" title="No validated datasets">
                Upload a valid CSV or JSON dataset in Dataset management first.
              </Alert>
            </div>
          ) : (
            <form
              className="mt-4 space-y-4"
              onSubmit={(event) => {
                event.preventDefault()
                train.mutate()
              }}
            >
              <Field label="Validated dataset" id="model-dataset" hint={selectedDataset ? `Task: ${TASK_LABELS[selectedDataset.task] ?? selectedDataset.task} · ${selectedDataset.row_count} rows` : 'The dataset task is used automatically.'}>
                <select id="model-dataset" className="field" value={datasetId} onChange={(e) => setDatasetId(e.target.value)}>
                  <option value="">Select a dataset…</option>
                  {datasets.data?.items.map((d) => (
                    <option key={d.id} value={d.id}>{d.name} ({TASK_LABELS[d.task] ?? d.task})</option>
                  ))}
                </select>
              </Field>
              <Field label="Algorithm" id="model-algorithm">
                <select id="model-algorithm" className="field" value={algorithm} onChange={(e) => setAlgorithm(e.target.value)}>
                  {Object.entries(ALGORITHM_LABELS).map(([key, label]) => (
                    <option key={key} value={key}>{label}</option>
                  ))}
                </select>
              </Field>
              <p className="text-xs text-muted">Training runs as a background job and uses a stratified split (80/20 default, half of the holdout kept for validation). Do not train on data you are not licensed to use.</p>
              <button type="submit" className="btn btn-primary" disabled={!datasetId || train.isPending}>
                {train.isPending ? 'Queueing…' : 'Queue training'}
              </button>
              {actionNotice && (
                <Alert tone="success" title="Training job">
                  {actionNotice}
                </Alert>
              )}
            </form>
          )}
          {actionError && <div className="mt-4"><Alert tone="danger" title="Action failed">{actionError}</Alert></div>}
        </div>

        <div className="panel overflow-hidden">
          <div className="border-b border-line px-5 py-3">
            <h2 className="text-[15px] font-medium text-ink">Training runs</h2>
          </div>
          {runs.data && runs.data.items.length === 0 && <p className="px-5 py-6 text-[13px] text-muted">No training runs yet.</p>}
          {runs.data && runs.data.items.length > 0 && (
            <div className="divide-y divide-line">
              {runs.data.items.map((run) => (
                <div key={run.id} className="flex flex-wrap items-center justify-between gap-2 px-5 py-3 text-[13px]">
                  <div>
                    <p className="font-medium text-ink">{ALGORITHM_LABELS[run.algorithm] ?? run.algorithm} · {TASK_LABELS[run.task] ?? run.task}</p>
                    <p className="font-mono text-[11px] text-muted">{run.dataset_name ?? 'dataset removed'} · {formatDate(run.created_at)}{run.error ? ` · ${run.error}` : ''}</p>
                  </div>
                  <span className={`tag ${run.status === 'completed' ? 'tag-success' : run.status === 'failed' ? 'tag-danger' : 'tag-warning'}`}>{run.status}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="mt-8">
        <h2 className="mb-3 text-[16px] font-medium text-ink">Model versions</h2>
        {versions.isLoading && <LoadingState label="Loading models" />}
        {versions.error && <ErrorState error={versions.error} retry={() => void versions.refetch()} />}
        {versions.data && versions.data.items.length === 0 && (
          <EmptyState title="No models yet">Train a model from a validated dataset to create version 1.</EmptyState>
        )}
        {versions.data && versions.data.items.length > 1 && (
          <div className="panel mb-4 overflow-x-auto">
            <table className="w-full text-left text-[12px]">
              <thead className="border-b border-line font-mono text-[11px] text-muted">
                <tr>
                  <th className="px-4 py-2">Model version</th>
                  <th className="px-4 py-2">Task</th>
                  <th className="px-4 py-2">Status</th>
                  <th className="px-4 py-2 text-right">Accuracy</th>
                  <th className="px-4 py-2 text-right">Precision</th>
                  <th className="px-4 py-2 text-right">Recall</th>
                  <th className="px-4 py-2 text-right">F1</th>
                  <th className="px-4 py-2 text-right">ROC-AUC</th>
                  <th className="px-4 py-2 text-right">FPR</th>
                  <th className="px-4 py-2 text-right">FNR</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {versions.data.items.map((v) => (
                  <tr key={v.id}>
                    <td className="px-4 py-2 font-mono text-ink">{v.name}</td>
                    <td className="px-4 py-2 text-secondary">{TASK_LABELS[v.task] ?? v.task}</td>
                    <td className="px-4 py-2">{v.is_active ? 'active' : v.status}</td>
                    <td className="px-4 py-2 text-right font-mono tabular-nums">{pct(v.metrics.accuracy)}</td>
                    <td className="px-4 py-2 text-right font-mono tabular-nums">{pct(v.metrics.precision)}</td>
                    <td className="px-4 py-2 text-right font-mono tabular-nums">{pct(v.metrics.recall)}</td>
                    <td className="px-4 py-2 text-right font-mono tabular-nums">{pct(v.metrics.f1)}</td>
                    <td className="px-4 py-2 text-right font-mono tabular-nums">{pct(v.metrics.roc_auc)}</td>
                    <td className="px-4 py-2 text-right font-mono tabular-nums">{pct(v.metrics.false_positive_rate)}</td>
                    <td className="px-4 py-2 text-right font-mono tabular-nums">{pct(v.metrics.false_negative_rate)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <div className="space-y-4">
          {versions.data?.items.map((model) => {
            const m = model.metrics
            const activeSameTask = versions.data?.items.find((v) => v.task === model.task && v.is_active)
            const canRollback = !model.is_active && model.approved && activeSameTask !== undefined && model.version < activeSameTask.version
            return (
              <div key={model.id} className="panel p-5">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="text-[15px] font-medium text-ink">{model.name}</h3>
                      {model.is_active && <span className="tag tag-success"><StatusDot tone="positive" /> active</span>}
                      <span className={`tag ${model.approved ? 'tag-accent' : 'tag-warning'}`}>{model.approved ? 'approved' : 'not approved'}</span>
                      <span className="tag">{model.status}</span>
                      {!model.artifact_exists && <span className="tag tag-danger">artifact missing</span>}
                    </div>
                    <p className="mt-1 font-mono text-[11px] text-muted">
                      {TASK_LABELS[model.task] ?? model.task} · v{model.version} · dataset {model.dataset_name ?? '—'} · trained {formatDate(model.created_at)}
                      {model.approved_by_name ? ` · approved by ${model.approved_by_name}` : ''}
                      {model.activated_at ? ` · activated ${formatDate(model.activated_at)}` : ''}
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {!model.approved && model.status !== 'archived' && (
                      <button type="button" className="btn btn-secondary btn-sm" onClick={() => lifecycle.mutate({ id: model.id, action: 'approve' })}>Approve</button>
                    )}
                    {model.approved && !model.is_active && model.status !== 'archived' && (
                      <button type="button" className="btn btn-primary btn-sm" onClick={() => lifecycle.mutate({ id: model.id, action: 'activate' })}>Activate</button>
                    )}
                    {canRollback && (
                      <button type="button" className="btn btn-secondary btn-sm" onClick={() => lifecycle.mutate({ id: model.id, action: 'rollback' })}>Rollback to this</button>
                    )}
                    {model.is_active && (
                      <button type="button" className="btn btn-secondary btn-sm" onClick={() => lifecycle.mutate({ id: model.id, action: 'deactivate' })}>Deactivate</button>
                    )}
                    {!model.is_active && model.status !== 'archived' && (
                      <button type="button" className="btn btn-ghost btn-sm" onClick={() => lifecycle.mutate({ id: model.id, action: 'archive' })}>Archive</button>
                    )}
                    {model.status !== 'archived' && (
                      <button type="button" className="btn btn-secondary btn-sm" onClick={() => retrain.mutate(model.id)} disabled={retrain.isPending}>Retrain</button>
                    )}
                    <button type="button" className="btn btn-ghost btn-sm" onClick={() => setMonitorId(monitorId === model.id ? null : model.id)}>
                      {monitorId === model.id ? 'Hide monitoring' : 'Monitoring'}
                    </button>
                  </div>
                </div>

                <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-8">
                  {[
                    ['Accuracy', pct(m.accuracy)],
                    ['Precision', pct(m.precision)],
                    ['Recall', pct(m.recall)],
                    ['F1', pct(m.f1)],
                    ['ROC-AUC', pct(m.roc_auc)],
                    ['FPR', pct(m.false_positive_rate)],
                    ['FNR', pct(m.false_negative_rate)],
                    ['Test rows', String(m.test_rows)],
                  ].map(([label, value]) => (
                    <div key={label} className="rounded-[2px] border border-line bg-rail px-3 py-2">
                      <p className="font-mono text-[10px] text-muted">{label}</p>
                      <p className="mt-1 font-mono text-[14px] text-ink tabular-nums">{value}</p>
                    </div>
                  ))}
                </div>
                <div className="mt-3 flex flex-wrap items-start gap-x-6 gap-y-2 text-[12px] text-secondary">
                  <p>
                    <span className="text-muted">Input schema: </span>
                    {model.feature_schema.kind === 'text'
                      ? <>text column <span className="font-mono text-ink">{model.feature_schema.text_column}</span></>
                      : <><span className="font-mono text-ink">{model.feature_schema.feature_columns?.length ?? 0}</span> numeric feature(s)</>}
                    {' '}· labels: <span className="font-mono text-ink">{m.labels.join(', ')}</span>
                    {m.positive_label ? <> · positive class: <span className="font-mono text-ink">{m.positive_label}</span></> : null}
                  </p>
                  {m.confusion_matrix.length > 0 && (
                    <p className="font-mono text-[11px] text-muted">
                      confusion matrix: {m.confusion_matrix.map((row) => `[${row.join(', ')}]`).join(' ')}
                    </p>
                  )}
                </div>
                {Object.keys(m.per_class).length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {Object.entries(m.per_class).map(([label, stats]) => (
                      <span key={label} className="tag">
                        {label}: P {pct(stats.precision)} · R {pct(stats.recall)} · F1 {pct(stats.f1)} · n {stats.support}
                      </span>
                    ))}
                  </div>
                )}
                {monitorId === model.id && (
                  <div className="mt-4 rounded-[2px] border border-line bg-rail p-4">
                    <p className="font-mono text-[11px] text-muted">MODEL MONITORING · {model.name}</p>
                    {monitoring.isLoading && <LoadingState label="Loading monitoring" />}
                    {monitoring.error && <div className="mt-2"><ErrorState error={monitoring.error} retry={() => void monitoring.refetch()} /></div>}
                    {monitoring.data && (
                      <div className="mt-3 space-y-3 text-[12px] text-secondary">
                        <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
                          {[
                            ['Predictions', String(monitoring.data.predictions_total)],
                            ['Last 7 days', String(monitoring.data.predictions_last_7_days)],
                            ['Last prediction', monitoring.data.last_prediction_at ? formatDate(monitoring.data.last_prediction_at) : '—'],
                            ['Training age', `${monitoring.data.training_age_days} day(s)`],
                            ['False-positive rate', monitoring.data.false_positive_rate === null ? '—' : pct(monitoring.data.false_positive_rate)],
                          ].map(([label, value]) => (
                            <div key={label} className="rounded-[2px] border border-line bg-surface px-3 py-2">
                              <p className="font-mono text-[10px] text-muted">{label}</p>
                              <p className="mt-1 font-mono text-[13px] text-ink tabular-nums">{value}</p>
                            </div>
                          ))}
                        </div>
                        <p><span className="text-ink">Artifact: </span>{monitoring.data.artifact_exists ? `present (${monitoring.data.artifact_size_bytes ?? 0} bytes)` : 'missing'} · trained {formatDate(monitoring.data.training_date)} on {monitoring.data.dataset_name ?? '—'}</p>
                        {monitoring.data.previous_version && (
                          <p className="font-mono text-[11px]">
                            Previous v{monitoring.data.previous_version.version}: accuracy {pct(monitoring.data.previous_version.accuracy)} (delta {monitoring.data.previous_version.accuracy_delta ?? '—'}), F1 {pct(monitoring.data.previous_version.f1)} (delta {monitoring.data.previous_version.f1_delta ?? '—'})
                          </p>
                        )}
                        <p><span className="text-ink">Drift monitoring: </span>{monitoring.data.drift_monitoring}</p>
                        <p><span className="text-ink">Drift events stored: </span>{monitoring.data.drift_events_total}{monitoring.data.retrain_recommended ? ' · retraining recommended' : ''}</p>
                        {monitoring.data.recent_drift_warnings.length > 0 && (
                          <div>
                            <p className="text-ink">Recent drift warnings</p>
                            <ul className="mt-1 list-disc space-y-1 pl-5">
                              {monitoring.data.recent_drift_warnings.map((w) => <li key={w}>{w}</li>)}
                            </ul>
                          </div>
                        )}
                        <p><span className="text-ink">Retraining note: </span>{monitoring.data.retraining_note}</p>
                        {(Object.keys(monitoring.data.detections_by_severity).length > 0 || Object.keys(monitoring.data.detections_by_status).length > 0) && (
                          <div className="flex flex-wrap gap-1.5">
                            {Object.entries(monitoring.data.detections_by_severity).map(([k, v]) => <span key={`sev-${k}`} className="tag">severity {k}: {v}</span>)}
                            {Object.entries(monitoring.data.detections_by_status).map(([k, v]) => <span key={`st-${k}`} className="tag">status {k}: {v}</span>)}
                          </div>
                        )}
                        {monitoring.data.recent_detections.length > 0 && (
                          <div>
                            <p className="text-ink">Recent findings from this model</p>
                            <div className="mt-1 divide-y divide-line">
                              {monitoring.data.recent_detections.map((d) => (
                                <div key={d.id} className="flex flex-wrap items-center justify-between gap-2 py-1.5">
                                  <span>{categoryLabel(d.category)} · {d.label}</span>
                                  <span className="font-mono text-[11px] text-muted">{d.severity} · {d.status} · {formatDate(d.created_at)}</span>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                )}
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}

// ---------------------------------------------------------------------------
// Admin: threat intelligence
// ---------------------------------------------------------------------------

export function AdminThreatsPage() {
  const queryClient = useQueryClient()
  const [category, setCategory] = useState('')
  const [severity, setSeverity] = useState('')
  const [status, setStatus] = useState('')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [page, setPage] = useState(1)

  const qs = queryString({ category, severity, status, date_from: dateFrom, date_to: dateTo, page, page_size: 20 })
  const summary = useQuery({
    queryKey: ['admin', 'threats', 'summary'],
    queryFn: () => api<ThreatSummary>('/admin/threats/summary'),
  })
  const list = useQuery({
    queryKey: ['admin', 'threats', qs],
    queryFn: () => api<Paginated<DetectionFinding>>(`/admin/threats${qs}`),
  })
  const update = useMutation({
    mutationFn: (vars: { id: string; status: 'open' | 'confirmed' | 'false_positive' }) =>
      api<DetectionFinding>(`/admin/threats/${vars.id}`, { method: 'PATCH', body: JSON.stringify({ status: vars.status }) }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['admin', 'threats'] })
      void queryClient.invalidateQueries({ queryKey: ['admin', 'overview'] })
    },
  })
  const chartData = Object.entries(summary.data?.by_category ?? {}).map(([key, count]) => ({ name: categoryLabel(key), count }))

  return (
    <div className="app-shell enter-subtle">
      <PageHeading
        code="admin/threats"
        title="Threat intelligence"
        description="Findings from analysed messages, network-flow uploads and static malware classification. These are stored model outputs and rule indicators, not live threat feeds."
      />
      <AdminNav />

      {summary.data && (
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          {[
            ['Total findings', String(summary.data.total)],
            ['Open', String(summary.data.open)],
            ['Confirmed', String(summary.data.confirmed)],
            ['False positives', String(summary.data.false_positive)],
          ].map(([label, value]) => (
            <div key={label} className="panel px-5 py-4">
              <p className="text-xs text-muted">{label}</p>
              <p className="mt-2 font-mono text-[26px] leading-none text-ink tabular-nums">{value}</p>
            </div>
          ))}
        </div>
      )}

      {summary.data && (
        <div className="panel mt-4 flex flex-wrap gap-2 p-4">
          {Object.entries(summary.data.by_category).map(([key, count]) => (
            <span key={key} className="tag">{categoryLabel(key)}: {count}</span>
          ))}
          {Object.entries(summary.data.by_severity).map(([key, count]) => (
            <span key={key} className={`tag ${severityTone(key)}`}>{key}: {count}</span>
          ))}
        </div>
      )}

      <div className="mt-6 panel p-4">
        <div className="flex flex-wrap gap-3">
          <select aria-label="Category filter" className="field h-9 w-auto py-1 text-xs" value={category} onChange={(e) => { setCategory(e.target.value); setPage(1) }}>
            <option value="">All categories</option>
            <option value="phishing">Phishing</option>
            <option value="network_intrusion">Network intrusion</option>
            <option value="malware">Malware</option>
          </select>
          <select aria-label="Severity filter" className="field h-9 w-auto py-1 text-xs" value={severity} onChange={(e) => { setSeverity(e.target.value); setPage(1) }}>
            <option value="">All severities</option>
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
          </select>
          <select aria-label="Status filter" className="field h-9 w-auto py-1 text-xs" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1) }}>
            <option value="">All statuses</option>
            <option value="open">Open</option>
            <option value="confirmed">Confirmed</option>
            <option value="false_positive">False positive</option>
          </select>
          <label className="flex items-center gap-2 text-xs text-muted" htmlFor="threat-from">
            From
            <input id="threat-from" type="date" className="field h-9 w-auto py-1 text-xs" value={dateFrom} onChange={(e) => { setDateFrom(e.target.value); setPage(1) }} />
          </label>
          <label className="flex items-center gap-2 text-xs text-muted" htmlFor="threat-to">
            To
            <input id="threat-to" type="date" className="field h-9 w-auto py-1 text-xs" value={dateTo} onChange={(e) => { setDateTo(e.target.value); setPage(1) }} />
          </label>
        </div>
      </div>

      {chartData.length > 0 && (
        <div className="panel mt-4 p-5">
          <h2 className="text-[15px] font-medium text-ink">All findings by threat category</h2>
          <div className="mt-3 h-[200px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData} margin={{ top: 8, right: 8, left: -20, bottom: 0 }}>
                <CartesianGrid stroke="var(--chart-grid)" vertical={false} strokeDasharray="3 3" />
                <XAxis dataKey="name" tick={{ fill: 'var(--ink-muted)', fontSize: 11 }} axisLine={{ stroke: 'var(--line)' }} tickLine={false} />
                <YAxis allowDecimals={false} tick={{ fill: 'var(--ink-muted)', fontSize: 11 }} axisLine={false} tickLine={false} />
                <Tooltip contentStyle={{ background: 'var(--surface)', border: '1px solid var(--line-strong)', borderRadius: 2, fontSize: 12 }} />
                <Bar dataKey="count" name="Findings" fill="var(--accent)" maxBarSize={40} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      <div className="mt-4 space-y-3">
        {list.isLoading && <LoadingState label="Loading findings" />}
        {list.error && <ErrorState error={list.error} retry={() => void list.refetch()} />}
        {list.data && list.data.items.length === 0 && (
          <EmptyState title="No findings">Findings appear when learners analyse messages or run the detection lab.</EmptyState>
        )}
        {list.data?.items.map((finding) => (
          <div key={finding.id} className="panel p-5">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="tag">{categoryLabel(finding.category)}</span>
                  <span className={`tag ${severityTone(finding.severity)}`}>{finding.severity}</span>
                  <span className={`tag ${finding.status === 'open' ? 'tag-warning' : finding.status === 'confirmed' ? 'tag-danger' : 'tag-success'}`}>{finding.status.replace('_', ' ')}</span>
                  <span className="tag">{finding.label}</span>
                  {finding.confidence !== null && <span className="tag">confidence {finding.confidence.toFixed(3)}</span>}
                </div>
                <p className="mt-2 text-[13px] leading-relaxed text-secondary">{finding.explanation}</p>
                <p className="mt-1 font-mono text-[11px] text-muted">
                  {finding.source} · {formatDate(finding.created_at)}
                  {finding.confidence !== null ? ' · uncalibrated model score' : ''}
                  {finding.details.filename ? ` · file ${String(finding.details.filename)}` : ''}
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                {(['confirmed', 'false_positive', 'open'] as const).filter((s) => s !== finding.status).map((next) => (
                  <button
                    key={next}
                    type="button"
                    className="btn btn-secondary btn-sm"
                    disabled={update.isPending}
                    onClick={() => update.mutate({ id: finding.id, status: next })}
                  >
                    Mark {next.replace('_', ' ')}
                  </button>
                ))}
              </div>
            </div>
            {finding.indicators.length > 0 && (
              <div className="mt-3 flex flex-wrap gap-1.5">
                {finding.indicators.slice(0, 8).map((ind, idx) => (
                  <span key={idx} className="tag">{ind.label ?? ind.code}: {ind.count ?? ind.detail ?? ''}</span>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>

      {list.data && list.data.total > list.data.page_size && (
        <div className="mt-4 flex items-center justify-between text-xs text-muted">
          <span>Page {list.data.page} · {list.data.total} total</span>
          <div className="flex gap-2">
            <button type="button" className="btn btn-secondary btn-sm" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Previous</button>
            <button type="button" className="btn btn-secondary btn-sm" disabled={page * list.data.page_size >= list.data.total} onClick={() => setPage((p) => p + 1)}>Next</button>
          </div>
        </div>
      )}
    </div>
  )
}

// ---------------------------------------------------------------------------
// Admin: audit logs
// ---------------------------------------------------------------------------

export function AdminAuditPage() {
  const [page, setPage] = useState(1)
  const [action, setAction] = useState('')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const qs = queryString({ action, date_from: dateFrom, date_to: dateTo, page, page_size: 25 })
  const logs = useQuery({
    queryKey: ['admin', 'audit', qs],
    queryFn: () => api<Paginated<AuditLogRow>>(`/admin/audit-logs${qs}`),
  })

  return (
    <div className="app-shell enter-subtle">
      <PageHeading
        code="admin/audit-logs"
        title="Audit trail"
        description="Administrative changes to scenarios, users, datasets, model lifecycle and detection review, with the actor and change detail."
      />
      <AdminNav />
      <div className="panel flex flex-wrap items-end gap-4 p-4">
        <div>
          <label className="label" htmlFor="audit-action">Action filter</label>
          <select id="audit-action" className="field h-9 w-auto py-1 text-xs" value={action} onChange={(e) => { setAction(e.target.value); setPage(1) }}>
            <option value="">All actions</option>
            {['upload_dataset', 'validate_dataset', 'archive_dataset', 'delete_dataset', 'train_model', 'queue_train_model', 'retrain_model', 'auto_retrain_model', 'complete_queued_training', 'approve_model', 'activate_model', 'deactivate_model', 'rollback_model', 'archive_model', 'review_detection', 'create_scenario', 'update_scenario', 'delete_scenario', 'update_user'].map((a) => (
              <option key={a} value={a}>{a}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="label" htmlFor="audit-from">From date</label>
          <input id="audit-from" type="date" className="field h-9 py-0 text-xs" value={dateFrom} onChange={(e) => { setDateFrom(e.target.value); setPage(1) }} />
        </div>
        <div>
          <label className="label" htmlFor="audit-to">To date</label>
          <input id="audit-to" type="date" className="field h-9 py-0 text-xs" value={dateTo} onChange={(e) => { setDateTo(e.target.value); setPage(1) }} />
        </div>
      </div>
      <div className="panel mt-4 overflow-hidden">
        {logs.isLoading && <LoadingState label="Loading audit logs" />}
        {logs.error && <div className="p-5"><ErrorState error={logs.error} retry={() => void logs.refetch()} /></div>}
        {logs.data && logs.data.items.length === 0 && <p className="px-5 py-6 text-[13px] text-muted">No audit entries match this filter.</p>}
        {logs.data && logs.data.items.length > 0 && (
          <div className="divide-y divide-line">
            {logs.data.items.map((row) => (
              <div key={row.id} className="px-5 py-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="text-[13px] font-medium text-ink">{row.action} <span className="font-normal text-muted">on {row.target_type}</span></p>
                  <p className="font-mono text-[11px] text-muted">{formatShortDate(row.created_at)} {new Date(row.created_at).toLocaleTimeString('en-GB')}</p>
                </div>
                <p className="mt-1 text-[12px] text-secondary">Actor: {row.actor_name ?? 'system'} {row.target_id ? `· target ${row.target_id.slice(0, 8)}…` : ''}</p>
                {Object.keys(row.detail).length > 0 && (
                  <pre className="mt-1 overflow-x-auto font-mono text-[11px] text-muted">{JSON.stringify(row.detail)}</pre>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
      {logs.data && logs.data.total > logs.data.page_size && (
        <div className="mt-4 flex items-center justify-between text-xs text-muted">
          <span>Page {logs.data.page} · {logs.data.total} total</span>
          <div className="flex gap-2">
            <button type="button" className="btn btn-secondary btn-sm" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Previous</button>
            <button type="button" className="btn btn-secondary btn-sm" disabled={page * logs.data.page_size >= logs.data.total} onClick={() => setPage((p) => p + 1)}>Next</button>
          </div>
        </div>
      )}
    </div>
  )
}


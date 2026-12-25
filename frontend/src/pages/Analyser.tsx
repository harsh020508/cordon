import { useState, type FormEvent, type ReactNode } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Trash2 } from 'lucide-react'
import { api, ApiError, errorMessage } from '../api/client'
import type {
  AnalysisHistoryItem,
  AnalysisResponse,
  HighlightSpan,
  ModelCatalogResponse,
  ModelChoice,
  Paginated,
} from '../types'
import {
  Alert,
  EmptyState,
  ErrorState,
  Field,
  LoadingState,
  PageHeading,
  StatusDot,
  formatDate,
} from '../components/UI'

const GROUP_LABELS: Record<string, string> = {
  urgency: 'Urgency',
  impersonation: 'Impersonation',
  suspicious_url: 'Suspicious URLs',
  sensitive_info: 'Sensitive info',
}

/** XSS-safe inline phrase highlighter using pure React text nodes and <mark> spans. */
function HighlightedMessage({ body, spans }: { body: string; spans: HighlightSpan[] }) {
  if (!spans.length) {
    return <p className="whitespace-pre-wrap break-words font-mono text-xs leading-[1.7] text-secondary">{body}</p>
  }
  const nodes: ReactNode[] = []
  let cursor = 0
  spans.forEach((span, idx) => {
    if (span.start > cursor) {
      nodes.push(<span key={`t-${idx}`}>{body.slice(cursor, span.start)}</span>)
    }
    const tone =
      span.group === 'sensitive_info'
        ? 'border-negative-line bg-negative-soft text-negative-ink'
        : 'border-warn-line bg-warn-soft text-warn-ink'
    nodes.push(
      <mark
        key={`h-${idx}`}
        className={`rounded-[2px] border px-0.5 ${tone}`}
        title={GROUP_LABELS[span.group] ?? span.group}
      >
        {body.slice(span.start, span.end)}
      </mark>,
    )
    cursor = span.end
  })
  if (cursor < body.length) nodes.push(<span key="tail">{body.slice(cursor)}</span>)
  return <p className="whitespace-pre-wrap break-words font-mono text-xs leading-[1.7] text-secondary">{nodes}</p>
}

export function AnalyserPage() {
  const queryClient = useQueryClient()
  const [messageBody, setMessageBody] = useState('')
  const [senderDisplay, setSenderDisplay] = useState('')
  const [subject, setSubject] = useState('')
  const [modelChoice, setModelChoice] = useState<ModelChoice>('logistic_regression')
  const [saveToHistory, setSaveToHistory] = useState(false)
  const [consentSaveMessage, setConsentSaveMessage] = useState(false)
  const [result, setResult] = useState<AnalysisResponse | null>(null)
  const [lastBody, setLastBody] = useState('')
  const [error, setError] = useState('')

  const historyQuery = useQuery({
    queryKey: ['analysis', 'me'],
    queryFn: () => api<Paginated<AnalysisHistoryItem>>('/analysis/me'),
  })

  const modelsQuery = useQuery({
    queryKey: ['analysis', 'models'],
    queryFn: () => api<ModelCatalogResponse>('/analysis/models'),
  })

  const analyseMutation = useMutation({
    mutationFn: () =>
      api<AnalysisResponse>('/analysis', {
        method: 'POST',
        body: JSON.stringify({
          message_body: messageBody.trim(),
          sender_display: senderDisplay.trim() || null,
          subject: subject.trim() || null,
          model_choice: modelChoice,
          save_to_history: saveToHistory,
          consent_save_message: saveToHistory && consentSaveMessage,
        }),
      }),
    onSuccess: (data) => {
      setResult(data)
      setLastBody(messageBody.trim())
      setError('')
      if (data.saved_history_id) void queryClient.invalidateQueries({ queryKey: ['analysis', 'me'] })
    },
    onError: (err) => setError(errorMessage(err)),
  })

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api<void>(`/analysis/me/${id}`, { method: 'DELETE' }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['analysis', 'me'] }),
  })

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setError('')
    if (messageBody.trim().length < 10) {
      setError('Paste at least 10 characters of message text.')
      return
    }
    analyseMutation.mutate()
  }

  const riskScore = result?.risk_score ?? Math.round((result?.model_score ?? 0) * 100)
  const classificationLabel =
    result?.classification === 'likely_phishing'
      ? 'Likely phishing'
      : result?.classification === 'suspicious'
        ? 'Suspicious'
        : 'Likely legitimate'
  const classificationTone =
    result?.classification === 'likely_phishing'
      ? 'text-negative-ink'
      : result?.classification === 'suspicious'
        ? 'text-warn-ink'
        : 'text-positive-ink'
  const barTone =
    result?.classification === 'likely_phishing'
      ? 'bg-negative'
      : result?.classification === 'suspicious'
        ? 'bg-warn'
        : 'bg-positive'

  return (
    <div className="app-shell enter-subtle">
      <PageHeading
        code="ml/analyser"
        title="Threat analyser"
        description="Inspect suspicious emails or SMS text with trained Logistic Regression and Random Forest classifiers kept strictly separate from rule-based findings"
      />

      <Alert tone="warning" title="Safety & privacy notice">
        Never paste real passwords, one-time codes, card numbers or private credentials. Submitted messages are not saved unless you explicitly opt in below.
      </Alert>

      <div className="mt-6 grid gap-6 lg:grid-cols-[1.08fr_0.92fr] lg:items-start">
        <form onSubmit={handleSubmit} className="panel p-6" noValidate>
          <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
            <span className="font-mono text-[11px] text-muted">Active classifier</span>
            <div className="flex gap-1 rounded-[2px] border border-line bg-rail p-0.5">
              {([
                { id: 'logistic_regression', label: 'Logistic Regression' },
                { id: 'random_forest', label: 'Random Forest' },
                { id: 'ensemble', label: 'Combined avg' },
              ] as const).map((opt) => (
                <button
                  key={opt.id}
                  type="button"
                  onClick={() => setModelChoice(opt.id)}
                  aria-pressed={modelChoice === opt.id}
                  className={`px-2.5 py-1 font-mono text-[11px] transition-colors ${
                    modelChoice === opt.id ? 'bg-raised text-accent-ink' : 'text-muted hover:text-ink'
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </div>

          <Field
            label="Message body"
            id="analysis-body"
            hint={`${messageBody.length} / 10000 characters`}
          >
            <textarea
              id="analysis-body"
              className="field min-h-[216px] resize-y font-mono text-[13px] leading-[1.6]"
              value={messageBody}
              onChange={(e) => setMessageBody(e.target.value.slice(0, 10000))}
              maxLength={10000}
              placeholder="Paste a fictional email or SMS message"
              aria-invalid={Boolean(error)}
              required
            />
          </Field>

          <div className="mt-5 grid gap-4 sm:grid-cols-2">
            <Field label="Sender display text (optional)" id="analysis-sender">
              <input
                id="analysis-sender"
                className="field font-mono"
                value={senderDisplay}
                onChange={(e) => setSenderDisplay(e.target.value)}
                maxLength={200}
                placeholder="support@example.com"
              />
            </Field>
            <Field label="Subject line (optional)" id="analysis-subject">
              <input
                id="analysis-subject"
                className="field"
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                maxLength={300}
                placeholder="Action required"
              />
            </Field>
          </div>

          <div className="mt-5 space-y-2.5">
            <label className="flex cursor-pointer items-start gap-3 rounded-control border border-line bg-rail p-3.5 text-[12px] leading-relaxed text-secondary">
              <input
                type="checkbox"
                className="mt-0.5 h-4 w-4 shrink-0 accent-[var(--accent)]"
                checked={saveToHistory}
                onChange={(e) => {
                  setSaveToHistory(e.target.checked)
                  if (!e.target.checked) setConsentSaveMessage(false)
                }}
              />
              <span>
                Save analysis metadata (score, risk tier, indicator names) to my history for 30 days.
              </span>
            </label>

            {saveToHistory && (
              <label className="flex cursor-pointer items-start gap-3 rounded-control border border-warn-line bg-warn-soft p-3.5 text-[12px] leading-relaxed text-secondary">
                <input
                  type="checkbox"
                  className="mt-0.5 h-4 w-4 shrink-0 accent-[var(--warn)]"
                  checked={consentSaveMessage}
                  onChange={(e) => setConsentSaveMessage(e.target.checked)}
                />
                <span>
                  Optional consent: also retain the submitted message text in my private record (off by default).
                </span>
              </label>
            )}
          </div>

          {error && <div className="mt-4"><Alert tone="danger">{error}</Alert></div>}

          <button type="submit" disabled={analyseMutation.isPending} className="btn btn-primary mt-6 w-full">
            {analyseMutation.isPending ? 'Scanning message...' : 'Analyse message'}
          </button>

          {analyseMutation.isPending && (
            <div className="mt-3">
              <div className="scan-track h-1 w-full bg-raised">
                <div className="scan-bar" />
              </div>
              <p className="mt-1.5 font-mono text-[11px] text-accent-ink">
                Running TF-IDF vectorisation and separate heuristic checks...
              </p>
            </div>
          )}
        </form>

        <div>
          {result ? (
            <div className="panel-elevated reticle overflow-hidden">
              <div className="flex items-center justify-between border-b border-line bg-rail px-5 py-3 font-mono text-[11px] text-muted">
                <span>Analyser output · Separated layers</span>
                <span>{result.risk_level ? `${result.risk_level.charAt(0).toUpperCase()}${result.risk_level.slice(1)} risk` : 'Low risk'}</span>
              </div>

              <div className="p-6">
                <div className="flex items-baseline justify-between gap-4">
                  <div>
                    <p className="text-xs text-muted">Classification</p>
                    <p className={`mt-1 text-[22px] font-medium ${classificationTone}`}>{classificationLabel}</p>
                  </div>
                  <div className="text-right">
                    <p className="text-xs text-muted">Risk score</p>
                    <p className="mt-1 font-mono text-[28px] font-medium leading-none tabular-nums text-ink">
                      {riskScore}<span className="text-[14px] text-muted">/100</span>
                    </p>
                  </div>
                </div>

                <div className="mt-4">
                  <div className="h-2 w-full overflow-hidden bg-raised">
                    <div className={`h-full transition-[width] duration-300 ${barTone}`} style={{ width: `${riskScore}%` }} />
                  </div>
                  <div className="mt-1.5 flex justify-between font-mono text-[11px] text-muted tabular-nums">
                    <span>0 · Low</span>
                    <span>35 · Borderline</span>
                    <span>65 · High</span>
                    <span>100</span>
                  </div>
                </div>

                <p className="mt-3 text-xs text-muted">{result.score_note}</p>
                <p className="mt-3 text-[13px] leading-relaxed text-secondary">{result.explanation}</p>

                {result.model_comparison && result.model_comparison.length > 1 && (
                  <div className="mt-5 border-t border-line pt-4">
                    <p className="mb-3 font-mono text-[11px] text-muted">Model score comparison</p>
                    <div className="space-y-2.5">
                      {result.model_comparison.map((mc) => (
                        <div key={mc.model_name}>
                          <div className="flex justify-between font-mono text-[11px] tabular-nums">
                            <span className="text-secondary">{mc.label}</span>
                            <span className="text-ink">{(mc.phishing_score * 100).toFixed(1)}% ({mc.model_label})</span>
                          </div>
                          <div className="mt-1 h-1 w-full overflow-hidden bg-raised">
                            <div
                              className={mc.model_name === 'logistic_regression' ? 'h-full bg-accent' : 'h-full bg-warn'}
                              style={{ width: `${Math.round(mc.phishing_score * 100)}%` }}
                            />
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              {result.highlights && result.highlights.length > 0 && lastBody && (
                <div className="border-t border-line p-6">
                  <h2 className="mb-3 text-xs font-medium text-ink">
                    Highlighted phrases ({result.highlights.length})
                  </h2>
                  <div className="rounded-control border border-line bg-rail p-4">
                    <HighlightedMessage body={lastBody} spans={result.highlights} />
                  </div>
                </div>
              )}

              <div className="border-t border-line p-6">
                <h2 className="text-xs font-medium text-ink">
                  Separate heuristic checks ({result.indicators.length})
                </h2>

                {result.indicator_groups && (
                  <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-4">
                    {Object.entries(GROUP_LABELS).map(([key, label]) => {
                      const count = result.indicator_groups?.[key] ?? 0
                      return (
                        <div key={key} className="panel-inset px-2.5 py-2">
                          <p className="text-[11px] text-muted">{label}</p>
                          <p className={`mt-0.5 font-mono text-sm tabular-nums ${count > 0 ? 'text-warn-ink' : 'text-muted'}`}>
                            {count}
                          </p>
                        </div>
                      )
                    })}
                  </div>
                )}

                {result.indicators.length === 0 ? (
                  <p className="mt-3 text-[13px] text-secondary">
                    No listed warning phrases matched this text. That does not mean the message is safe.
                  </p>
                ) : (
                  <ul className="mt-4 divide-y divide-line">
                    {result.indicators.map((hit, idx) => (
                      <li key={hit.code} className="flex gap-3 py-3 first:pt-0 last:pb-0">
                        <span className="w-10 shrink-0 whitespace-nowrap font-mono text-xs text-warn-ink tabular-nums">
                          H-{String(idx + 1).padStart(2, '0')}
                        </span>
                        <div className="min-w-0">
                          <p className="text-[13px] font-medium text-ink">{hit.label}</p>
                          <p className="mt-0.5 text-xs leading-relaxed text-secondary">{hit.detail}</p>
                        </div>
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              <div className="border-t border-line p-6">
                <h2 className="text-xs font-medium text-ink">Recommended actions</h2>
                <ul className="mt-2.5 space-y-1.5 text-[13px] text-secondary">
                  {result.recommended_actions.map((action, idx) => (
                    <li key={action} className="flex gap-3">
                      <span className="font-mono text-xs text-muted tabular-nums">
                        {String(idx + 1).padStart(2, '0')}
                      </span>
                      <span>{action}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="border-t border-line bg-rail px-6 py-3 text-xs text-muted">
                {result.disclaimer}
              </div>
            </div>
          ) : (
            <div className="panel p-6">
              <p className="font-mono text-[11px] text-muted">Two-layer readout</p>
              <h2 className="mt-2 text-[16px] font-medium text-ink">
                ML probability estimates kept separate from rules
              </h2>
              <p className="mt-2 text-[13px] leading-relaxed text-secondary">
                Compare TF-IDF + Logistic Regression against TF-IDF + Random Forest side by side.
                Rule-based checks below highlight exact urgency, impersonation, URL and credential cues.
              </p>
              <p className="mt-4 border-t border-line pt-4 text-xs text-muted">
                Borderline scores or multiple rule hits escalate the educational label to <span className="text-warn-ink">Suspicious</span> without claiming a third trained ML class.
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Held-out Model Metrics */}
      {modelsQuery.data && modelsQuery.data.models.length > 0 && (
        <section className="panel mt-8 overflow-hidden">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line px-6 py-4">
            <div>
              <h2 className="text-[16px] font-medium text-ink">Trained model evaluation metrics</h2>
              <p className="mt-0.5 text-xs text-muted">
                Dataset: {modelsQuery.data.dataset_name} · {modelsQuery.data.clean_rows.toLocaleString()} clean rows ({modelsQuery.data.train_rows.toLocaleString()} train / {modelsQuery.data.test_rows.toLocaleString()} test)
              </p>
            </div>
            <span className="tag tag-accent">Held-out split</span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-[13px]">
              <thead className="border-b border-line text-xs text-muted">
                <tr>
                  <th className="px-6 py-3 font-normal">Model</th>
                  <th className="px-6 py-3 text-right font-normal">Accuracy</th>
                  <th className="px-6 py-3 text-right font-normal">Precision</th>
                  <th className="px-6 py-3 text-right font-normal">Recall</th>
                  <th className="px-6 py-3 text-right font-normal">F1-score</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line font-mono tabular-nums">
                {modelsQuery.data.models.map((m) => (
                  <tr key={m.model_name} className="hover:bg-row-hover">
                    <td className="px-6 py-3 font-sans font-medium text-ink">{m.display_name}</td>
                    <td className="px-6 py-3 text-right text-accent-ink">{(m.accuracy * 100).toFixed(2)}%</td>
                    <td className="px-6 py-3 text-right text-secondary">{(m.precision_phishing * 100).toFixed(2)}%</td>
                    <td className="px-6 py-3 text-right text-secondary">{(m.recall_phishing * 100).toFixed(2)}%</td>
                    <td className="px-6 py-3 text-right text-ink">{(m.f1_phishing * 100).toFixed(2)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {/* Opt-in Analysis History */}
      <section className="panel mt-8 overflow-hidden">
        <div className="flex items-center justify-between border-b border-line px-6 py-4">
          <div>
            <h2 className="text-[16px] font-medium text-ink">Saved analysis history</h2>
            <p className="mt-0.5 text-xs text-muted">Opt-in records expire after 30 days and can be deleted anytime</p>
          </div>
          {historyQuery.data && (
            <span className="font-mono text-xs text-muted tabular-nums">
              {historyQuery.data.total} entries
            </span>
          )}
        </div>
        <div className="p-6">
          {historyQuery.isLoading && <LoadingState label="Loading history" />}
          {historyQuery.error && (
            <ErrorState error={historyQuery.error} retry={() => void historyQuery.refetch()} />
          )}
          {historyQuery.data && historyQuery.data.items.length === 0 && (
            <EmptyState title="No saved analyses">
              Tick the opt-in box above to save a result here. You can delete any entry later.
            </EmptyState>
          )}
          {historyQuery.data && historyQuery.data.items.length > 0 && (
            <ul className="divide-y divide-line">
              {historyQuery.data.items.map((item) => (
                <li
                  key={item.id}
                  className="flex flex-col gap-3 py-4 first:pt-0 last:pb-0 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div>
                    <span className="inline-flex items-center gap-2 text-[13px] font-medium">
                      <StatusDot
                        tone={
                          item.classification === 'likely_phishing'
                            ? 'negative'
                            : item.classification === 'suspicious'
                              ? 'warn'
                              : 'positive'
                        }
                      />
                      <span
                        className={
                          item.classification === 'likely_phishing'
                            ? 'text-negative-ink'
                            : item.classification === 'suspicious'
                              ? 'text-warn-ink'
                              : 'text-positive-ink'
                        }
                      >
                        {item.classification === 'likely_phishing'
                          ? 'Likely phishing'
                          : item.classification === 'suspicious'
                            ? 'Suspicious'
                            : 'Likely legitimate'}
                      </span>
                    </span>
                    <p className="mt-1 font-mono text-xs text-muted tabular-nums">
                      {formatDate(item.created_at)} · risk {item.risk_score ?? 0}/100 · score{' '}
                      {item.model_score?.toFixed(2) ?? 'n/a'} · {item.indicators.length} indicator
                      {item.indicators.length === 1 ? '' : 's'} · expires {formatDate(item.expires_at)}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => deleteMutation.mutate(item.id)}
                    disabled={deleteMutation.isPending}
                    className="btn btn-danger btn-sm shrink-0"
                    aria-label={`Delete saved analysis from ${formatDate(item.created_at)}`}
                  >
                    <Trash2 size={14} strokeWidth={1.5} aria-hidden="true" />
                    Delete
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      </section>
    </div>
  )
}

export function apiErrorHint(error: unknown): string {
  if (error instanceof ApiError && error.status === 503) return error.message
  return errorMessage(error)
}

import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft, ArrowRight, Award, CheckCircle2, Square, Volume2, XCircle } from 'lucide-react'
import { api, errorMessage } from '../api/client'
import type { AttemptResult, ScenarioPublic } from '../types'
import {
  Alert,
  ErrorState,
  LoadingState,
  PageHeading,
  StatusDot,
  categoryLabel,
  difficultyLabel,
  formatDate,
} from '../components/UI'

function resultKey(scenarioId: string) {
  return `cordon-result-${scenarioId}`
}

/** Deterministic inert geometric SVG placeholder representing a fictional QR sticker. */
function FictionalQrExhibit({ seed }: { seed: string }) {
  const size = 11
  let hash = 0
  for (let i = 0; i < seed.length; i += 1) hash = (hash * 31 + seed.charCodeAt(i)) >>> 0

  const cells: Array<{ x: number; y: number }> = []
  for (let y = 0; y < size; y += 1) {
    for (let x = 0; x < size; x += 1) {
      const inCorner = (x < 3 && y < 3) || (x >= size - 3 && y < 3) || (x < 3 && y >= size - 3)
      if (inCorner) continue
      const bit = ((hash >>> ((x * 7 + y * 13) % 31)) ^ (x + y)) & 1
      if (bit) cells.push({ x, y })
    }
  }

  return (
    <div className="mb-4 flex items-center gap-4 rounded-[2px] border border-warn-line bg-warn-soft p-3.5">
      <svg width="68" height="68" viewBox="0 0 11 11" className="shrink-0 bg-ink p-1" aria-label="Inert fictional QR pattern (non-scannable)">
        <rect x="0" y="0" width="3" height="3" fill="var(--canvas)" />
        <rect x="0.7" y="0.7" width="1.6" height="1.6" fill="var(--ink)" />
        <rect x="8" y="0" width="3" height="3" fill="var(--canvas)" />
        <rect x="8.7" y="0.7" width="1.6" height="1.6" fill="var(--ink)" />
        <rect x="0" y="8" width="3" height="3" fill="var(--canvas)" />
        <rect x="0.7" y="8.7" width="1.6" height="1.6" fill="var(--ink)" />
        {cells.map((c) => (
          <rect key={`${c.x}-${c.y}`} x={c.x} y={c.y} width="0.92" height="0.92" fill="var(--canvas)" />
        ))}
      </svg>
      <div className="min-w-0">
        <p className="font-mono text-[11px] font-medium text-warn-ink">Inert QR exhibit</p>
        <p className="mt-1 text-xs leading-relaxed text-secondary">
          Decorative non-scannable matrix illustrating a physical QR scenario. Cordon never embeds live payment or malicious QR payloads.
        </p>
      </div>
    </div>
  )
}

function VoiceTranscriptControls({ text }: { text: string }) {
  const [speaking, setSpeaking] = useState(false)
  const supported = typeof window !== 'undefined' && 'speechSynthesis' in window

  useEffect(() => {
    return () => {
      if (supported) window.speechSynthesis.cancel()
    }
  }, [supported])

  if (!supported) return null

  function toggleSpeech() {
    if (speaking) {
      window.speechSynthesis.cancel()
      setSpeaking(false)
      return
    }
    const clean = text.replace(/\[.*?\]/g, '').trim()
    const utterance = new SpeechSynthesisUtterance(clean)
    utterance.rate = 0.96
    utterance.onend = () => setSpeaking(false)
    utterance.onerror = () => setSpeaking(false)
    window.speechSynthesis.cancel()
    window.speechSynthesis.speak(utterance)
    setSpeaking(true)
  }

  return (
    <button
      type="button"
      onClick={toggleSpeech}
      className="btn btn-secondary btn-sm"
    >
      {speaking ? (
        <>
          <Square size={12} strokeWidth={1.5} aria-hidden="true" />
          Stop audio
        </>
      ) : (
        <>
          <Volume2 size={14} strokeWidth={1.5} aria-hidden="true" />
          Play transcript (TTS)
        </>
      )}
    </button>
  )
}

export function ScenarioRunnerPage() {
  const { id = '' } = useParams()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['scenario', id],
    queryFn: () => api<ScenarioPublic>(`/scenarios/${id}`),
    enabled: Boolean(id),
  })
  const [selected, setSelected] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [submitError, setSubmitError] = useState('')
  const startedAtRef = useRef(Date.now())

  useEffect(() => {
    startedAtRef.current = Date.now()
  }, [id])

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    if (!selected) {
      setSubmitError('Choose one option before submitting.')
      return
    }
    setSubmitError('')
    setSubmitting(true)
    try {
      const durationSeconds = Math.min(7200, Math.max(0, Math.round((Date.now() - startedAtRef.current) / 1000)))
      const result = await api<AttemptResult>(`/scenarios/${id}/attempts`, {
        method: 'POST',
        body: JSON.stringify({ option_id: selected, duration_seconds: durationSeconds }),
      })
      sessionStorage.setItem(resultKey(id), JSON.stringify(result))
      await queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      await queryClient.invalidateQueries({ queryKey: ['scenarios'] })
      await queryClient.invalidateQueries({ queryKey: ['scenario', id] })
      await queryClient.invalidateQueries({ queryKey: ['auth', 'me'] })
      navigate(`/train/${id}/result`, { state: result })
    } catch (err) {
      setSubmitError(errorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  if (isLoading) return <div className="app-shell"><LoadingState label="Loading scenario" /></div>
  if (error || !data) return <div className="app-shell"><ErrorState error={error} retry={() => void refetch()} /></div>

  const isVishing = data.category === 'vishing'
  const isQr = data.category === 'suspicious_link' && /qr/i.test(`${data.title} ${data.message_content}`)

  return (
    <div className="app-shell enter-subtle">
      <Link
        to="/scenarios"
        className="mb-6 inline-flex items-center gap-1.5 text-[13px] text-secondary transition-colors hover:text-ink"
      >
        <ArrowLeft size={15} strokeWidth={1.5} aria-hidden="true" />
        Back to simulations
      </Link>

      <PageHeading
        title={data.title}
        description={data.description}
        meta={
          <>
            <span className="tag">{categoryLabel(data.category)}</span>
            <span className="inline-flex items-center gap-1.5 px-1 font-mono text-xs text-muted">
              <StatusDot tone="warn" />
              {difficultyLabel(data.difficulty)}
            </span>
            <span className="tag tag-accent">{data.xp_reward ?? 100} XP reward</span>
          </>
        }
      />

      {data.completed && (
        <div className="mb-6">
          <Alert tone="info" title="You completed this scenario earlier">
            Submitting again shows your saved result without awarding duplicate XP.
          </Alert>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-[1.2fr_0.8fr] lg:items-stretch">
        <div className="panel-elevated reticle flex flex-col overflow-hidden">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line bg-rail px-5 py-3">
            <span className="font-mono text-xs text-muted">
              {isVishing ? 'Scripted call transcript' : isQr ? 'QR exhibit readout' : 'Simulated communication'}
            </span>
            {isVishing ? (
              <VoiceTranscriptControls text={data.message_content} />
            ) : (
              <span className="font-mono text-[11px] text-muted">Plain-text exhibit</span>
            )}
          </div>
          <div className="flex flex-1 flex-col p-6">
            <p className="text-[13px] leading-relaxed text-secondary">{data.fictional_context}</p>
            {isQr && <div className="mt-4"><FictionalQrExhibit seed={data.slug} /></div>}
            <div className="mt-4 flex-1 whitespace-pre-wrap break-words rounded-control border border-line bg-rail p-5 font-mono text-[13px] leading-[1.68] text-ink">
              {data.message_content}
            </div>
            <p className="mt-4 text-xs text-muted">
              All names, domains and transactions are fictional. Links are inert text and never open.
            </p>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="panel flex flex-col p-6">
          <h2 className="text-[16px] font-medium text-ink">{data.decision_prompt}</h2>
          <p className="mt-1.5 text-xs text-muted">Select one response. Evidence and XP are revealed after submission.</p>

          <fieldset className="mt-5 space-y-2.5">
            <legend className="sr-only">Choose your action</legend>
            {data.options.map((option) => {
              const active = selected === option.id
              return (
                <label
                  key={option.id}
                  className={`flex cursor-pointer items-start gap-3 rounded-control border p-3.5 text-[13px] leading-relaxed transition-colors ${
                    active
                      ? 'border-accent-line bg-accent-soft text-ink'
                      : 'border-line bg-rail text-secondary hover:border-line-strong hover:text-ink'
                  }`}
                >
                  <input
                    type="radio"
                    name="decision"
                    value={option.id}
                    checked={active}
                    onChange={() => setSelected(option.id)}
                    className="sr-only"
                  />
                  <span
                    className={`mt-0.5 inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-[2px] border font-mono text-[11px] font-medium ${
                      active
                        ? 'border-accent bg-accent text-accent-fg'
                        : 'border-line-strong bg-surface text-secondary'
                    }`}
                    aria-hidden="true"
                  >
                    {option.option_key}
                  </span>
                  <span>{option.option_text}</span>
                </label>
              )
            })}
          </fieldset>

          <div className="mt-auto pt-6">
            {submitError && <div className="mb-4"><Alert tone="danger">{submitError}</Alert></div>}
            <button type="submit" disabled={submitting || !selected} className="btn btn-primary w-full">
              {submitting ? 'Evaluating decision' : 'Submit decision'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

export function ScenarioResultPage() {
  const { id = '' } = useParams()
  const location = useLocation()
  const [result] = useState<AttemptResult | null>(() => {
    const state = location.state as AttemptResult | null
    if (state?.id) return state
    try {
      const stored = sessionStorage.getItem(resultKey(id))
      return stored ? (JSON.parse(stored) as AttemptResult) : null
    } catch {
      return null
    }
  })

  if (!result) {
    return (
      <div className="app-shell">
        <div className="panel reticle max-w-[480px] p-8">
          <h1 className="text-2xl font-medium">No result to show yet</h1>
          <p className="mt-2 text-[14px] text-secondary">
            Feedback appears after you submit a decision. Open the scenario to answer it.
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link to={`/train/${id}`} className="btn btn-primary">Open scenario</Link>
            <Link to="/scenarios" className="btn btn-secondary">Back to simulations</Link>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="app-shell max-w-[920px] enter-subtle">
      <div className="mb-4 flex items-center gap-3">
        {result.is_correct ? (
          <CheckCircle2 size={24} strokeWidth={1.5} className="text-positive" aria-hidden="true" />
        ) : (
          <XCircle size={24} strokeWidth={1.5} className="text-negative" aria-hidden="true" />
        )}
        <div>
          <p className={`text-[14px] font-medium ${result.is_correct ? 'text-positive-ink' : 'text-negative-ink'}`}>
            {result.is_correct ? 'Correct decision' : 'Unsafe decision'}
          </p>
          <p className="font-mono text-xs text-muted tabular-nums">
            +{result.xp_earned ?? result.score} XP · {result.score} pts · {formatDate(result.completed_at)}
            {result.duplicate ? ' · Saved result shown again (no duplicate XP)' : ''}
          </p>
        </div>
      </div>

      {result.newly_unlocked && result.newly_unlocked.length > 0 && (
        <div className="mb-6 rounded-[2px] border border-accent-line bg-accent-soft p-4">
          <p className="flex items-center gap-2 font-mono text-xs text-accent-ink">
            <Award size={15} strokeWidth={1.5} aria-hidden="true" />
            Achievement unlocked
          </p>
          <div className="mt-2 flex flex-wrap gap-3">
            {result.newly_unlocked.map((badge) => (
              <span key={badge.code} className="tag tag-accent">
                {badge.title} (+{badge.xp_bonus} XP)
              </span>
            ))}
          </div>
        </div>
      )}

      <PageHeading title={result.scenario_title} description="Evidence breakdown and safe security recommendation" />

      <div className="panel divide-y divide-line">
        <div className="p-6">
          <p className="text-xs font-medium text-secondary">You chose</p>
          <p className={`mt-2 text-[14px] font-medium ${result.is_correct ? 'text-positive-ink' : 'text-negative-ink'}`}>
            {result.selected_option_text}
          </p>
          <p className="mt-2 max-w-reading text-[13px] leading-relaxed text-secondary">{result.selected_feedback}</p>
        </div>

        {!result.is_correct && (
          <div className="p-6">
            <p className="text-xs font-medium text-secondary">Safer choice</p>
            <p className="mt-2 text-[14px] font-medium text-positive-ink">{result.correct_option_text}</p>
          </div>
        )}

        {result.is_correct && (
          <div className="p-6">
            <h2 className="text-[15px] font-medium text-ink">Explanation</h2>
            <p className="mt-2 max-w-reading text-[13px] leading-relaxed text-secondary">{result.explanation}</p>
          </div>
        )}

        <div className="p-6">
          <h2 className="text-[15px] font-medium text-ink">Warning signs in the message</h2>
          <ul className="mt-4 space-y-4">
            {result.warning_signs.map((sign, index) => (
              <li key={sign.id} className="flex gap-4 border-l-2 border-warn-line pl-4">
                <span className="shrink-0 whitespace-nowrap font-mono text-xs text-warn-ink tabular-nums">
                  {String(index + 1).padStart(2, '0')}
                </span>
                <div>
                  <p className="text-[13px] font-medium text-ink">{sign.indicator_text}</p>
                  <p className="mt-1 text-[13px] leading-relaxed text-secondary">{sign.explanation}</p>
                </div>
              </li>
            ))}
          </ul>
        </div>

        <div className="p-6">
          <h2 className="text-[15px] font-medium text-ink">Safe next action</h2>
          <p className="mt-2 max-w-reading text-[13px] leading-relaxed text-secondary">{result.recommended_action}</p>
        </div>
      </div>

      <div className="mt-6 flex flex-wrap gap-3">
        <Link to="/scenarios" className="btn btn-primary">
          Next scenario
          <ArrowRight size={15} strokeWidth={1.5} aria-hidden="true" />
        </Link>
        <Link to="/dashboard" className="btn btn-secondary">View dashboard</Link>
      </div>
    </div>
  )
}

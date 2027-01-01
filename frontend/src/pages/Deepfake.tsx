import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  ArrowRight,
  Award,
  CheckCircle2,
  Globe,
  Mic,
  ShieldCheck,
  XCircle,
} from 'lucide-react'
import { api, errorMessage } from '../api/client'
import { useAuth } from '../context/AuthContext'
import type {
  DeepfakeAttemptPayload,
  DeepfakeAttemptResult,
  DeepfakeCaseDetail,
  DeepfakeCaseSummary,
  DeepfakeLanguageItem,
  DeepfakeProgressResponse,
  DeepfakeReportResponse,
} from '../types'
import {
  Alert,
  ErrorState,
  LoadingState,
  PageHeading,
  StatusDot,
} from '../components/UI'
import { getDeepfakeStrings } from '../components/deepfake/i18n'
import { DeepfakeAudioPlayer } from '../components/deepfake/MediaPlayers'

const STORAGE_KEY = 'cordon-deepfake-lang'

function formatDuration(sec?: number): string {
  if (!sec || !Number.isFinite(sec)) return ''
  const s = Math.max(1, Math.round(sec))
  const m = Math.floor(s / 60)
  const rem = s % 60
  return m > 0 ? `${m}:${String(rem).padStart(2, '0')}` : `0:${String(rem).padStart(2, '0')}`
}

export function DeepfakePage() {
  const { user } = useAuth()
  const queryClient = useQueryClient()

  const [selectedLang, setSelectedLang] = useState<string>(() => {
    try {
      return localStorage.getItem(STORAGE_KEY) || ''
    } catch {
      return ''
    }
  })
  const [entered, setEntered] = useState<boolean>(() => {
    try {
      return Boolean(localStorage.getItem(STORAGE_KEY))
    } catch {
      return false
    }
  })
  const [difficultyFilter, setDifficultyFilter] = useState<'all' | 'beginner' | 'intermediate' | 'advanced'>('all')
  const [activeId, setActiveId] = useState<string | null>(null)

  const [verdict, setVerdict] = useState<'genuine' | 'ai_generated' | ''>('')
  const [selectedSigns, setSelectedSigns] = useState<string[]>([])
  const [trustDecision, setTrustDecision] = useState<'yes' | 'no' | ''>('')
  const [selectedKey, setSelectedKey] = useState('')
  const [result, setResult] = useState<DeepfakeAttemptResult | null>(null)
  const [submitError, setSubmitError] = useState('')

  const languagesQuery = useQuery({
    queryKey: ['deepfake', 'languages'],
    queryFn: () => api<DeepfakeLanguageItem[]>('/deepfake/languages'),
  })

  // Only show languages that actually have verified playable audio assets.
  const availableLanguages = useMemo(
    () => (languagesQuery.data ?? []).filter((l) => l.available),
    [languagesQuery.data]
  )

  const activeLang = useMemo(() => {
    if (!languagesQuery.data) return selectedLang || 'en'
    const found = availableLanguages.find((l) => l.code === selectedLang)
    if (found) return found.code
    return availableLanguages[0]?.code || 'en'
  }, [languagesQuery.data, availableLanguages, selectedLang])

  const strings = useMemo(() => getDeepfakeStrings(activeLang), [activeLang])

  const listQuery = useQuery({
    queryKey: ['deepfake', 'cases', activeLang, difficultyFilter],
    queryFn: () => {
      const qs = new URLSearchParams({ lang: activeLang })
      if (difficultyFilter !== 'all') qs.set('difficulty', difficultyFilter)
      return api<DeepfakeCaseSummary[]>(`/deepfake?${qs.toString()}`)
    },
    enabled: Boolean(entered || availableLanguages.length > 0),
  })

  const progressQuery = useQuery({
    queryKey: ['deepfake', 'progress'],
    queryFn: () => api<DeepfakeProgressResponse>('/deepfake/progress'),
    enabled: Boolean(user),
  })

  const reportQuery = useQuery({
    queryKey: ['deepfake', 'report'],
    queryFn: () => api<DeepfakeReportResponse>('/deepfake/report/me'),
    enabled: Boolean(user),
  })

  const detailQuery = useQuery({
    queryKey: ['deepfake', 'case', activeId, activeLang],
    queryFn: () => api<DeepfakeCaseDetail>(`/deepfake/${activeId}?lang=${encodeURIComponent(activeLang)}`),
    enabled: Boolean(activeId && entered),
  })

  useEffect(() => {
    setSelectedSigns([])
    setResult(null)
    setSubmitError('')
  }, [activeLang])

  const submitMutation = useMutation({
    mutationFn: () => {
      const payload: DeepfakeAttemptPayload = {
        selected_key: selectedKey,
        language_code: activeLang,
        verdict,
        selected_signs: selectedSigns,
        trust_decision: trustDecision,
      }
      return api<DeepfakeAttemptResult>(`/deepfake/${activeId}/attempt`, {
        method: 'POST',
        body: JSON.stringify(payload),
      })
    },
    onSuccess: (data) => {
      setResult(data)
      setSubmitError('')
      void queryClient.invalidateQueries({ queryKey: ['deepfake'] })
      void queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      void queryClient.invalidateQueries({ queryKey: ['auth', 'me'] })
      void queryClient.invalidateQueries({ queryKey: ['gamification'] })
    },
    onError: (err) => setSubmitError(errorMessage(err)),
  })

  function chooseLanguage(code: string) {
    const valid = availableLanguages.find((l) => l.code === code)
    if (!valid) return
    setSelectedLang(code)
    try {
      localStorage.setItem(STORAGE_KEY, code)
    } catch {
      // ignore storage errors
    }
  }

  function enterLab() {
    const target = activeLang || availableLanguages[0]?.code || 'en'
    chooseLanguage(target)
    setEntered(true)
  }

  function openCase(id: string) {
    setActiveId(id)
    setVerdict('')
    setSelectedSigns([])
    setTrustDecision('')
    setSelectedKey('')
    setResult(null)
    setSubmitError('')
  }

  function toggleSign(sign: string) {
    setSelectedSigns((prev) =>
      prev.includes(sign) ? prev.filter((item) => item !== sign) : [...prev, sign]
    )
  }

  function openNextCase() {
    const items = listQuery.data ?? []
    if (!items.length) return
    const idx = items.findIndex((i) => i.id === activeId)
    const next = items[(idx + 1) % items.length]
    if (next) openCase(next.id)
  }

  const canSubmit = Boolean(verdict && trustDecision && selectedKey)
  const wrapperClass = user ? 'app-shell enter-subtle' : 'shell py-12 enter-subtle'
  const activeLangMeta = availableLanguages.find((l) => l.code === activeLang)

  return (
    <div className={wrapperClass}>
      <PageHeading
        code={strings.pageCode}
        title={strings.pageTitle}
        description={strings.pageSubtitle}
        action={
          entered && availableLanguages.length > 0 && (
            <div className="flex items-center gap-2">
              <Globe size={15} strokeWidth={1.5} className="text-muted" aria-hidden="true" />
              <label htmlFor="lab-language-select" className="sr-only">
                {strings.selectLanguageLabel}
              </label>
              <select
                id="lab-language-select"
                value={activeLang}
                onChange={(e) => chooseLanguage(e.target.value)}
                className="input h-9 min-w-[180px] py-1 text-xs"
              >
                {availableLanguages.map((lang) => (
                  <option key={lang.code} value={lang.code}>
                    {lang.native_name} ({lang.name}) · {lang.total_count}
                  </option>
                ))}
              </select>
            </div>
          )
        }
      />

      <Alert tone="warning" title={strings.noticeTitle}>
        {strings.noticeBody}
      </Alert>

      {!entered ? (
        <div className="panel-elevated reticle mt-6 p-6 sm:p-8">
          <div className="max-w-[68ch]">
            <p className="font-mono text-[11px] text-muted">
              {strings.selectLanguageLabel}
            </p>
            <h2 className="mt-2 text-[22px] font-medium text-ink">{strings.enterLabTitle}</h2>
            <p className="mt-2 text-[13px] leading-relaxed text-secondary">{strings.enterLabBody}</p>
          </div>

          {languagesQuery.isLoading ? (
            <LoadingState label="Loading languages" />
          ) : languagesQuery.error ? (
            <ErrorState error={languagesQuery.error} retry={() => void languagesQuery.refetch()} />
          ) : (
            <div className="mt-6 space-y-6">
              <div className="grid gap-3 sm:grid-cols-3">
                {availableLanguages.map((lang) => {
                  const selected = activeLang === lang.code
                  return (
                    <button
                      key={lang.code}
                      type="button"
                      onClick={() => chooseLanguage(lang.code)}
                      className={`rounded-control border p-4 text-left transition-colors ${
                        selected
                          ? 'border-accent-line bg-accent-soft text-ink'
                          : 'border-line bg-surface hover:border-line-strong'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-[16px] font-medium text-ink">{lang.native_name}</span>
                        <span className={`font-mono text-[11px] tabular ${selected ? 'text-accent-ink' : 'text-muted'}`}>
                          {lang.total_count} {strings.availableBadge}
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-secondary">{lang.name}</p>
                      <p className="mt-2 font-mono text-[11px] text-muted">
                        {lang.voice_count} audio scenarios
                      </p>
                    </button>
                  )
                })}
              </div>

              <div className="flex flex-wrap items-center justify-between gap-4 border-t border-line pt-5">
                <p className="text-xs text-secondary">
                  {activeLangMeta && (
                    <>
                      Selected: <span className="font-medium text-ink">{activeLangMeta.native_name} ({activeLangMeta.name})</span> · {activeLangMeta.voice_count} audio scenarios ready
                    </>
                  )}
                </p>
                <button type="button" onClick={enterLab} className="btn btn-primary">
                  {strings.enterLabCta}
                  <ArrowRight size={14} strokeWidth={1.75} aria-hidden="true" />
                </button>
              </div>
            </div>
          )}
        </div>
      ) : (
        <>
          {user && progressQuery.data && (
            <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              <div className="panel px-4 py-3">
                <p className="font-mono text-[11px] text-muted">{strings.progressTitle}</p>
                <p className="mt-1 font-mono text-[18px] font-medium tabular text-ink">
                  {progressQuery.data.total_completed} / {progressQuery.data.total_cases}
                </p>
              </div>
              <div className="panel px-4 py-3">
                <p className="font-mono text-[11px] text-muted">{strings.languagesPractised}</p>
                <p className="mt-1 font-mono text-[14px] font-medium text-accent-ink">
                  {progressQuery.data.languages_practised.length > 0
                    ? progressQuery.data.languages_practised.map((c) => c.toUpperCase()).join(' · ')
                    : '—'}
                </p>
              </div>
              <div className="panel flex flex-wrap items-center gap-2 px-4 py-3">
                {progressQuery.data.by_language.map((lp) => (
                  <span key={lp.code} className="tag font-mono text-[11px]">
                    {lp.code.toUpperCase()}: {lp.completed}/{lp.total_cases}
                  </span>
                ))}
              </div>
            </div>
          )}

          {user && reportQuery.data && reportQuery.data.completed > 0 && (
            <details className="panel mt-3 px-4 py-3">
              <summary className="cursor-pointer text-[13px] font-medium text-ink">
                Final investigation report · {reportQuery.data.completed}/{reportQuery.data.total_cases} cases · average score{' '}
                {reportQuery.data.average_score ?? '—'}%
              </summary>
              <div className="mt-3 flex flex-wrap gap-2">
                <span className="tag tag-success">Strong: {reportQuery.data.strong_count}</span>
                <span className="tag tag-warning">Partial: {reportQuery.data.partial_count}</span>
                <span className="tag tag-danger">Needs review: {reportQuery.data.needs_review_count}</span>
              </div>
              <div className="mt-3 divide-y divide-line">
                {reportQuery.data.items.map((item) => (
                  <div key={item.case_id} className="flex flex-wrap items-center justify-between gap-2 py-2 text-[12px]">
                    <div className="min-w-0">
                      <p className="truncate font-medium text-ink">{item.title}</p>
                      <p className="font-mono text-[11px] text-muted">
                        {item.language_code.toUpperCase()} · signs {item.signs_matched}/{item.signs_total} · verdict {item.verdict ?? '—'} · trust {item.trust_decision ?? '—'}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="tag">{item.score}%</span>
                      <span className={`tag ${item.outcome === 'strong' ? 'tag-success' : item.outcome === 'partial' ? 'tag-warning' : 'tag-danger'}`}>
                        {item.outcome.replace('_', ' ')}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </details>
          )}

          <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-1.5">
              {([
                { id: 'all', label: strings.allDifficulties },
                { id: 'beginner', label: strings.beginner },
                { id: 'intermediate', label: strings.intermediate },
                { id: 'advanced', label: strings.advanced },
              ] as const).map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setDifficultyFilter(item.id)}
                  className={`btn btn-sm ${difficultyFilter === item.id ? 'btn-primary' : 'btn-secondary'}`}
                >
                  {item.label}
                </button>
              ))}
            </div>

            <button
              type="button"
              onClick={() => setEntered(false)}
              className="btn btn-ghost btn-sm text-xs"
            >
              {strings.changeLanguage}
            </button>
          </div>

          <div className="mt-5 grid gap-6 lg:grid-cols-[0.78fr_1.22fr] lg:items-start">
            <div className="panel max-h-[760px] divide-y divide-line overflow-y-auto">
              <div className="sticky top-0 z-10 flex items-center justify-between border-b border-line bg-rail px-5 py-3 font-mono text-[11px] text-muted">
                <span>{strings.casesLabel} ({listQuery.data?.length ?? 0})</span>
                <span className="text-accent-ink">{activeLangMeta?.native_name ?? activeLang.toUpperCase()}</span>
              </div>
              {listQuery.isLoading && <div className="p-5"><LoadingState label="Loading audio scenarios" /></div>}
              {listQuery.error && <div className="p-5"><ErrorState error={listQuery.error} retry={() => void listQuery.refetch()} /></div>}
              {listQuery.data?.map((item) => {
                const active = activeId === item.id
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => openCase(item.id)}
                    className={`flex w-full items-start gap-3 px-4 py-3.5 text-left transition-colors ${
                      active ? 'bg-accent-soft' : 'hover:bg-row-hover'
                    }`}
                  >
                    <span className={`mt-0.5 inline-flex h-11 w-11 shrink-0 items-center justify-center rounded-[2px] border ${active ? 'border-accent-line bg-surface text-accent-ink' : 'border-line bg-rail text-muted'}`}>
                      <Mic size={16} strokeWidth={1.5} aria-hidden="true" />
                    </span>
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center justify-between gap-1.5">
                        <span className="font-mono text-[11px] tabular text-muted">
                          {strings.voiceLabel}
                          {item.duration_seconds ? ` · ${formatDuration(item.duration_seconds)}` : ''}
                        </span>
                        <span className="tag text-[11px]">{strings.difficultyLabel(item.difficulty)}</span>
                      </div>
                      <p className="mt-1 text-[13px] font-medium leading-snug text-ink">{item.title}</p>
                      <p className="mt-0.5 line-clamp-2 text-[11px] text-secondary">{item.description}</p>
                      {item.completed && (
                        <span className="mt-1.5 inline-flex items-center gap-1.5 text-[11px]">
                          <StatusDot tone={item.last_is_correct ? 'positive' : 'negative'} />
                          <span className={item.last_is_correct ? 'text-positive-ink' : 'text-negative-ink'}>
                            {strings.completedLabel}: {item.last_is_correct ? strings.correctLabel : strings.incorrectLabel}
                            {item.last_language ? ` (${item.last_language.toUpperCase()})` : ''}
                          </span>
                        </span>
                      )}
                    </div>
                  </button>
                )
              })}
            </div>

            <div>
              {!activeId ? (
                <div className="panel reticle p-8">
                  <p className="font-mono text-[11px] text-muted">{strings.casesLabel}</p>
                  <h2 className="mt-2 text-[20px] font-medium text-ink">{strings.selectDrillTitle}</h2>
                  <p className="mt-2 max-w-[54ch] text-[13px] leading-relaxed text-secondary">{strings.selectDrillBody}</p>
                  <ul className="mt-5 space-y-2 border-t border-line pt-5 text-[13px] text-secondary">
                    <li>{strings.rule1}</li>
                    <li>{strings.rule2}</li>
                    <li>{strings.rule3}</li>
                  </ul>
                </div>
              ) : detailQuery.isLoading ? (
                <div className="panel p-6"><LoadingState label="Loading audio scenario" /></div>
              ) : detailQuery.error || !detailQuery.data ? (
                <ErrorState error={detailQuery.error} retry={() => void detailQuery.refetch()} />
              ) : (
                <div className="panel-elevated reticle overflow-hidden">
                  <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line bg-rail px-5 py-3 font-mono text-[11px] text-muted">
                    <span className="inline-flex items-center gap-1.5">
                      <Mic size={13} aria-hidden="true" />
                      {strings.voiceLabel} · {activeLangMeta?.native_name ?? activeLang.toUpperCase()}
                    </span>
                    <span className="tag text-[11px]">{strings.difficultyLabel(detailQuery.data.difficulty)}</span>
                  </div>

                  <div className="p-5 sm:p-6">
                    <h2 className="text-[20px] font-medium text-ink">{detailQuery.data.title}</h2>
                    <p className="mt-1.5 text-[13px] leading-relaxed text-secondary">{detailQuery.data.scenario_brief}</p>

                    <div className="mt-4">
                      <DeepfakeAudioPlayer
                        audioUrl={detailQuery.data.media?.audio_url || detailQuery.data.media?.media_url}
                        subtitleUrl={detailQuery.data.media?.subtitle_url}
                        speakerName={detailQuery.data.speaker_name || ''}
                        speakerRole={detailQuery.data.speaker_role || ''}
                        organization={detailQuery.data.organization || ''}
                        themeColor={detailQuery.data.theme_color || '#c6ff00'}
                        script={detailQuery.data.media_script}
                        strings={strings}
                      />
                    </div>

                    {result ? (
                      <div className="mt-6 space-y-5 border-t border-line pt-5">
                        <div className="flex flex-wrap items-center justify-between gap-3">
                          <div className="flex items-center gap-2.5">
                            {result.is_correct ? (
                              <CheckCircle2 size={22} strokeWidth={1.5} className="text-positive" aria-hidden="true" />
                            ) : (
                              <XCircle size={22} strokeWidth={1.5} className="text-negative" aria-hidden="true" />
                            )}
                            <div>
                              <p className={`text-[15px] font-medium ${result.is_correct ? 'text-positive-ink' : 'text-negative-ink'}`}>
                                {result.is_correct ? strings.resultCorrect : strings.resultUnsafe}
                              </p>
                              <p className="font-mono text-xs text-muted">
                                +{result.xp_earned} XP {result.duplicate ? `· ${strings.savedResultNote}` : ''}
                              </p>
                            </div>
                          </div>
                          {typeof result.score === 'number' && (
                            <span className="rounded-control border border-line-strong bg-rail px-3 py-1.5 font-mono text-xs tabular text-ink">
                              {strings.scoreLabel}: {result.score}/100
                            </span>
                          )}
                        </div>

                        <div className="grid gap-2.5 sm:grid-cols-3">
                          <div className="rounded-control border border-line bg-rail px-3 py-2.5">
                            <p className="font-mono text-[11px] text-muted">{strings.verdictCheck}</p>
                            <p className={`mt-1 text-xs font-medium ${result.verdict_correct ? 'text-positive-ink' : 'text-negative-ink'}`}>
                              {result.verdict_correct === null || result.verdict_correct === undefined ? '—' : result.verdict_correct ? strings.passLabel : strings.missLabel}
                            </p>
                          </div>
                          <div className="rounded-control border border-line bg-rail px-3 py-2.5">
                            <p className="font-mono text-[11px] text-muted">{strings.trustCheck}</p>
                            <p className={`mt-1 text-xs font-medium ${result.trust_correct ? 'text-positive-ink' : 'text-negative-ink'}`}>
                              {result.trust_correct === null || result.trust_correct === undefined ? '—' : result.trust_correct ? strings.passLabel : strings.missLabel}
                            </p>
                          </div>
                          <div className="rounded-control border border-line bg-rail px-3 py-2.5">
                            <p className="font-mono text-[11px] text-muted">{strings.signsMatched}</p>
                            <p className="mt-1 font-mono text-xs font-medium tabular text-ink">
                              {result.signs_matched ?? 0} / {result.signs_total ?? result.indicators.length}
                            </p>
                          </div>
                        </div>

                        <p className="text-[13px] leading-relaxed text-secondary">{result.selected_feedback}</p>

                        {result.newly_unlocked && result.newly_unlocked.length > 0 && (
                          <div className="rounded-control border border-accent-line bg-accent-soft p-4">
                            <p className="flex items-center gap-1.5 font-mono text-[11px] text-accent-ink">
                              <Award size={14} aria-hidden="true" />
                              {strings.newBadgesTitle}
                            </p>
                            <div className="mt-2 flex flex-wrap gap-2">
                              {result.newly_unlocked.map((b) => (
                                <span key={b.code} className="tag border-accent-line text-ink">
                                  {b.title} (+{b.xp_bonus} XP)
                                </span>
                              ))}
                            </div>
                          </div>
                        )}

                        <div>
                          <h3 className="text-xs font-medium text-ink">{strings.indicatorsTitle}</h3>
                          <ul className="mt-2 space-y-2.5">
                            {result.indicators.map((ind, i) => (
                              <li key={i} className="border-l-2 border-warn-line pl-3 text-[13px] text-secondary">
                                <span className="font-medium text-ink">{ind.indicator_text}:</span> {ind.explanation}
                              </li>
                            ))}
                          </ul>
                        </div>

                        <div className="rounded-control border border-accent-line bg-accent-soft p-4 text-[13px] text-secondary">
                          <span className="inline-flex items-center gap-1.5 font-medium text-ink">
                            <ShieldCheck size={14} aria-hidden="true" />
                            {strings.recommendedTitle}:
                          </span>{' '}
                          {result.recommended_action}
                        </div>

                        <div className="flex flex-wrap gap-2.5">
                          <button type="button" onClick={openNextCase} className="btn btn-primary btn-sm">
                            {strings.tryNextCase}
                            <ArrowRight size={13} aria-hidden="true" />
                          </button>
                          <button type="button" onClick={() => setResult(null)} className="btn btn-secondary btn-sm">
                            {strings.resetReview}
                          </button>
                        </div>
                      </div>
                    ) : (
                      <div className="mt-6 space-y-5 border-t border-line pt-5">
                        <p className="font-mono text-[11px] text-muted">
                          {strings.investigationTitle}
                        </p>

                        <div>
                          <p className="text-[13px] font-medium text-ink">{strings.q1Title}</p>
                          <div className="mt-2.5 grid gap-2 sm:grid-cols-2">
                            {([
                              { val: 'ai_generated', label: strings.q1Ai },
                              { val: 'genuine', label: strings.q1Genuine },
                            ] as const).map((opt) => {
                              const active = verdict === opt.val
                              return (
                                <button
                                  key={opt.val}
                                  type="button"
                                  aria-pressed={active}
                                  onClick={() => setVerdict(opt.val)}
                                  className={`rounded-control border px-3.5 py-2.5 text-left text-[13px] transition-colors ${
                                    active
                                      ? 'border-accent-line bg-accent-soft text-ink'
                                      : 'border-line bg-rail text-secondary hover:border-line-strong hover:text-ink'
                                  }`}
                                >
                                  {opt.label}
                                </button>
                              )
                            })}
                          </div>
                        </div>

                        {(detailQuery.data.sign_choices?.length ?? 0) > 0 && (
                          <div>
                            <p className="text-[13px] font-medium text-ink">{strings.q2Title}</p>
                            <p className="mt-0.5 text-[11px] text-muted">{strings.q2Hint}</p>
                            <div className="mt-2.5 flex flex-wrap gap-2">
                              {detailQuery.data.sign_choices?.map((sign) => {
                                const active = selectedSigns.includes(sign)
                                return (
                                  <button
                                    key={sign}
                                    type="button"
                                    aria-pressed={active}
                                    onClick={() => toggleSign(sign)}
                                    className={`rounded-control border px-3 py-1.5 text-xs transition-colors ${
                                      active
                                        ? 'border-warn-line bg-warn-soft text-ink'
                                        : 'border-line bg-rail text-secondary hover:border-line-strong hover:text-ink'
                                    }`}
                                  >
                                    {sign}
                                  </button>
                                )
                              })}
                            </div>
                          </div>
                        )}

                        <div>
                          <p className="text-[13px] font-medium text-ink">{strings.q3Title}</p>
                          <div className="mt-2.5 grid gap-2 sm:grid-cols-2">
                            {([
                              { val: 'no', label: strings.q3No },
                              { val: 'yes', label: strings.q3Yes },
                            ] as const).map((opt) => {
                              const active = trustDecision === opt.val
                              return (
                                <button
                                  key={opt.val}
                                  type="button"
                                  aria-pressed={active}
                                  onClick={() => setTrustDecision(opt.val)}
                                  className={`rounded-control border px-3.5 py-2.5 text-left text-[13px] transition-colors ${
                                    active
                                      ? 'border-accent-line bg-accent-soft text-ink'
                                      : 'border-line bg-rail text-secondary hover:border-line-strong hover:text-ink'
                                  }`}
                                >
                                  {opt.label}
                                </button>
                              )
                            })}
                          </div>
                        </div>

                        <div>
                          <p className="text-[13px] font-medium text-ink">{strings.q4Title}</p>
                          <p className="mt-0.5 text-xs text-secondary">{detailQuery.data.prompt}</p>
                          <div className="mt-2.5 space-y-2">
                            {detailQuery.data.options.map((opt) => {
                              const active = selectedKey === opt.key
                              return (
                                <button
                                  key={opt.key}
                                  type="button"
                                  onClick={() => setSelectedKey(opt.key)}
                                  aria-pressed={active}
                                  className={`flex w-full items-start gap-3 rounded-control border p-3.5 text-left text-[13px] transition-colors ${
                                    active
                                      ? 'border-accent-line bg-accent-soft text-ink'
                                      : 'border-line bg-rail text-secondary hover:border-line-strong hover:text-ink'
                                  }`}
                                >
                                  <span className={`mt-0.5 inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-[2px] border font-mono text-[11px] ${active ? 'border-accent bg-accent text-accent-fg' : 'border-line-strong bg-surface text-secondary'}`}>
                                    {opt.key}
                                  </span>
                                  <span>{opt.text}</span>
                                </button>
                              )
                            })}
                          </div>
                        </div>

                        {submitError && <Alert tone="danger">{submitError}</Alert>}

                        {user ? (
                          <button
                            type="button"
                            disabled={!canSubmit || submitMutation.isPending}
                            onClick={() => submitMutation.mutate()}
                            className="btn btn-primary w-full"
                          >
                            {submitMutation.isPending ? strings.submittingBtn : strings.submitBtn}
                          </button>
                        ) : (
                          <div className="flex flex-wrap items-center justify-between gap-3 rounded-control border border-line bg-rail p-4">
                            <p className="text-xs text-secondary">{strings.loginPrompt}</p>
                            <Link to="/login" className="btn btn-primary btn-sm">
                              {strings.loginBtn}
                              <ArrowRight size={13} strokeWidth={1.5} aria-hidden="true" />
                            </Link>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  )
}

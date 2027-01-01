import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  ArrowRight,
  Award,
  Compass,
  Crown,
  Eye,
  Flame,
  Lock,
  Mail,
  Phone,
  Search,
  Shield,
  Target,
} from 'lucide-react'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api } from '../api/client'
import { useAuth } from '../context/AuthContext'
import type { DashboardResponse } from '../types'
import {
  Alert,
  EmptyState,
  ErrorState,
  LoadingState,
  PageHeading,
  StatusDot,
  categoryLabel,
  difficultyLabel,
  formatDate,
  formatShortDate,
} from '../components/UI'

function integerTicks(max: number): number[] {
  const top = Math.max(1, Math.ceil(max))
  if (top <= 6) return Array.from({ length: top + 1 }, (_, i) => i)
  const step = Math.ceil(top / 5)
  const ticks: number[] = []
  for (let v = 0; v < top; v += step) ticks.push(v)
  if (ticks[ticks.length - 1] !== top) ticks.push(top)
  return ticks
}

function BadgeIcon({ iconKey, unlocked }: { iconKey: string; unlocked: boolean }) {
  const cls = unlocked ? 'text-accent-ink' : 'text-muted'
  const props = { size: 16, strokeWidth: 1.5, className: cls, 'aria-hidden': true as const }
  if (!unlocked) return <Lock {...props} />
  switch (iconKey) {
    case 'mail': return <Mail {...props} />
    case 'search': return <Search {...props} />
    case 'phone': return <Phone {...props} />
    case 'award': return <Award {...props} />
    case 'flame': return <Flame {...props} />
    case 'eye': return <Eye {...props} />
    case 'crown': return <Crown {...props} />
    default: return <Shield {...props} />
  }
}

export function DashboardPage() {
  const { user } = useAuth()
  const [range, setRange] = useState<'7d' | '14d'>('14d')
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['dashboard'],
    queryFn: () => api<DashboardResponse>('/dashboard'),
  })

  if (isLoading) return <div className="app-shell"><LoadingState label="Loading command dashboard" /></div>
  if (error || !data) return <div className="app-shell"><ErrorState error={error} retry={() => void refetch()} /></div>

  const chartSeries = range === '7d' && data.weekly_progress?.length ? data.weekly_progress : data.progress_over_time
  const maxDaily = chartSeries.reduce((m, d) => Math.max(m, d.completed, d.correct), 0)
  const yTicks = integerTicks(maxDaily)

  const xp = data.xp ?? 0
  const level = data.level ?? 1
  const levelTitle = data.level_title ?? 'Observer'
  const levelPct = data.level_progress_pct ?? 0
  const xpToNext = data.xp_to_next_level ?? 0
  const incorrect = data.incorrect ?? Math.max(0, data.completed - data.correct)
  const streak = data.streak_days ?? 0

  return (
    <div className="app-shell enter-subtle">
      <PageHeading
        code="ops/dashboard"
        title="Your dashboard"
        description={`Signed in as ${user?.full_name ?? 'Learner'}. All metrics below read directly from your saved database attempts`}
        action={
          <div className="flex flex-wrap gap-2">
            <Link to="/analyser" className="btn btn-secondary">Threat analyser</Link>
            <Link to="/scenarios" className="btn btn-primary">
              Browse simulations
              <ArrowRight size={14} strokeWidth={1.5} aria-hidden="true" />
            </Link>
          </div>
        }
      />

      {/* Primary telemetry strip */}
      <div className="grid grid-cols-2 divide-x divide-y divide-line overflow-hidden rounded-card border border-line bg-surface sm:grid-cols-4 lg:grid-cols-7 lg:divide-y-0">
        {[
          { label: 'Awareness score', value: data.accuracy === null ? '—' : `${data.accuracy.toFixed(1)}%`, accent: data.accuracy !== null },
          { label: 'Total XP', value: `${xp}`, sub: `Level ${level} · ${levelTitle}` },
          { label: 'Completed', value: String(data.completed), sub: 'simulations' },
          { label: 'Correct', value: String(data.correct), tone: 'positive' as const },
          { label: 'Incorrect', value: String(incorrect), tone: incorrect > 0 ? ('negative' as const) : undefined },
          { label: 'Training streak', value: `${streak}d`, sub: `Best ${data.best_streak ?? streak}d` },
          {
            label: 'Assessments',
            value: data.assessment_average_score === null || data.assessment_average_score === undefined ? 'Not taken' : `${data.assessment_average_score}%`,
            sub: `${data.assessment_attempts ?? 0} attempt(s)`,
          },
        ].map((stat) => (
          <div key={stat.label} className="px-5 py-4">
            <p className="text-[11px] text-muted">{stat.label}</p>
            <p
              className={`mt-2 font-mono text-[24px] font-medium leading-none tabular-nums ${
                stat.accent
                  ? 'text-accent-ink'
                  : stat.tone === 'positive'
                    ? 'text-positive-ink'
                    : stat.tone === 'negative'
                      ? 'text-negative-ink'
                      : 'text-ink'
              }`}
            >
              {stat.value}
            </p>
            {stat.sub && <p className="mt-1.5 font-mono text-[11px] text-muted">{stat.sub}</p>}
          </div>
        ))}
      </div>

      {/* Level progression bar */}
      <div className="panel mt-4 flex flex-col gap-3 px-5 py-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-3">
          <span className="inline-flex h-8 w-8 items-center justify-center rounded-[2px] border border-accent-line bg-accent-soft font-mono text-xs font-medium text-accent-ink">
            L{level}
          </span>
          <div>
            <p className="text-[13px] font-medium text-ink">{levelTitle}</p>
            <p className="font-mono text-[11px] text-muted tabular-nums">
              {xpToNext > 0 ? `${xpToNext} XP to Level ${level + 1}` : 'Maximum rank reached'}
            </p>
          </div>
        </div>
        <div className="flex-1 sm:max-w-[380px]">
          <div className="flex justify-between font-mono text-[11px] text-muted tabular-nums">
            <span>Progress</span>
            <span>{levelPct.toFixed(0)}%</span>
          </div>
          <div className="mt-1.5 h-1.5 w-full overflow-hidden bg-raised">
            <div className="h-full bg-accent transition-[width] duration-300" style={{ width: `${levelPct}%` }} />
          </div>
        </div>
      </div>

      <div className="panel mt-4 flex flex-col gap-3 px-5 py-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="font-mono text-[11px] text-muted">Adaptive difficulty · rule-based</p>
          <p className="mt-1 flex flex-wrap items-center gap-2 text-[13px] text-secondary">
            <span className="tag tag-accent">{difficultyLabel(data.adaptive_difficulty ?? 'beginner')} focus</span>
            <span>{data.adaptive_reason ?? 'Complete a few scenarios to unlock performance-based difficulty adaptation.'}</span>
          </p>
          {(data.weak_domains?.length ?? 0) > 0 && (
            <div className="mt-2 flex flex-wrap items-center gap-2 text-[12px] text-secondary">
              <span className="text-muted">Weak assessment domains:</span>
              {data.weak_domains?.map((w) => (
                <Link key={w.domain} to="/assessments" className="tag tag-warning">
                  {categoryLabel(w.domain)} {w.average_score}%
                </Link>
              ))}
            </div>
          )}
          {data.recommended_assessment && (
            <div className="mt-3 rounded-[2px] border border-line bg-rail px-3 py-2 text-[12px] text-secondary">
              <p>
                <span className="text-muted">Recommended assessment: </span>
                <Link to={`/assessments/${data.recommended_assessment.id}`} className="font-medium text-accent-ink underline underline-offset-2">
                  {data.recommended_assessment.title}
                </Link>{' '}
                <span className="tag">{difficultyLabel(data.recommended_assessment.difficulty)}</span>
              </p>
              <p className="mt-1">{data.recommended_assessment.reason}</p>
            </div>
          )}
          {(data.total_time_spent_seconds ?? 0) > 0 && (
            <p className="mt-2 font-mono text-[11px] text-muted tabular-nums">
              Measured learning time: {Math.floor((data.total_time_spent_seconds ?? 0) / 60)}m {(data.total_time_spent_seconds ?? 0) % 60}s
            </p>
          )}
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to="/assessments" className="btn btn-secondary btn-sm">Assessments</Link>
          <Link to="/detection" className="btn btn-secondary btn-sm">Detection lab</Link>
        </div>
      </div>

      {data.completed === 0 ? (
        <div className="mt-6">
          <EmptyState
            title="No attempts yet"
            action={
              <Link to="/scenarios" className="btn btn-primary">
                Start your first Easy scenario
              </Link>
            }
          >
            Complete a simulation to populate your awareness score, charts, badges and personalised training path. No fabricated sample numbers appear here.
          </EmptyState>
        </div>
      ) : (
        <>
          {/* Recommended next + Personalised insights */}
          {data.recommended_next && (
            <section className="panel reticle mt-6 p-6">
              <div className="flex flex-col gap-5 lg:flex-row lg:items-center lg:justify-between">
                <div className="min-w-0">
                  <div className="flex items-center gap-2 font-mono text-[11px] text-accent-ink">
                    <Compass size={14} strokeWidth={1.5} aria-hidden="true" />
                    <span>Recommended next · Rule-based path</span>
                  </div>
                  <h2 className="mt-2 text-[19px] font-medium text-ink">{data.recommended_next.title}</h2>
                  <p className="mt-1 max-w-reading text-[13px] text-secondary">{data.recommended_next.reason}</p>
                  <div className="mt-3 flex flex-wrap gap-2">
                    <span className="tag">{categoryLabel(data.recommended_next.category)}</span>
                    <span className="tag">{difficultyLabel(data.recommended_next.difficulty)}</span>
                    {data.insights?.strongest_category && (
                      <span className="tag tag-success">
                        Strongest: {categoryLabel(data.insights.strongest_category)}
                      </span>
                    )}
                    {data.insights?.weakest_category && (
                      <span className="tag tag-warning">
                        Focus area: {categoryLabel(data.insights.weakest_category)}
                      </span>
                    )}
                  </div>
                </div>
                <Link to={`/train/${data.recommended_next.scenario_id}`} className="btn btn-primary shrink-0">
                  Launch scenario
                  <ArrowRight size={15} strokeWidth={1.5} aria-hidden="true" />
                </Link>
              </div>
              {data.insights?.suggestions && data.insights.suggestions.length > 0 && (
                <ul className="mt-4 space-y-1.5 border-t border-line pt-4 text-[13px] text-secondary">
                  {data.insights.suggestions.map((tip) => (
                    <li key={tip} className="flex items-start gap-2.5">
                      <Target size={14} strokeWidth={1.5} className="mt-1 shrink-0 text-warn-ink" aria-hidden="true" />
                      <span>{tip}</span>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          )}

          {/* Main chart + Category accuracy */}
          <div className="mt-6 grid gap-6 lg:grid-cols-[1.65fr_1fr]">
            <section className="panel p-6">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h2 className="text-[16px] font-medium text-ink">Activity timeline</h2>
                  <p className="mt-0.5 text-xs text-muted">
                    {range === '7d' ? 'Weekly progress (last 7 days)' : 'Completed vs correct (last 14 days)'}
                  </p>
                </div>
                <div className="flex gap-1 rounded-[2px] border border-line bg-rail p-0.5">
                  {(['7d', '14d'] as const).map((r) => (
                    <button
                      key={r}
                      type="button"
                      onClick={() => setRange(r)}
                      aria-pressed={range === r}
                      className={`px-2.5 py-1 font-mono text-[11px] transition-colors ${
                        range === r ? 'bg-raised text-accent-ink' : 'text-muted hover:text-ink'
                      }`}
                    >
                      {r === '7d' ? '7 days' : '14 days'}
                    </button>
                  ))}
                </div>
              </div>
              <div className="mt-6 h-[272px]">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartSeries} margin={{ top: 8, right: 8, left: -20, bottom: 0 }} barGap={4}>
                    <CartesianGrid stroke="var(--chart-grid)" vertical={false} strokeDasharray="3 3" />
                    <XAxis
                      dataKey="date"
                      interval={chartSeries.length <= 7 ? 0 : 1}
                      tick={{ fill: 'var(--ink-muted)', fontSize: 11, fontFamily: 'IBM Plex Mono, monospace' }}
                      axisLine={{ stroke: 'var(--line)' }}
                      tickLine={false}
                      tickFormatter={formatShortDate}
                    />
                    <YAxis
                      allowDecimals={false}
                      domain={[0, yTicks[yTicks.length - 1]]}
                      ticks={yTicks}
                      tick={{ fill: 'var(--ink-muted)', fontSize: 11, fontFamily: 'IBM Plex Mono, monospace' }}
                      axisLine={false}
                      tickLine={false}
                    />
                    <Tooltip
                      cursor={{ fill: 'var(--chart-cursor)' }}
                      contentStyle={{
                        background: 'var(--surface)',
                        border: '1px solid var(--line-strong)',
                        borderRadius: 2,
                        fontSize: 12,
                        color: 'var(--ink)',
                      }}
                      labelFormatter={(v) => formatShortDate(String(v))}
                    />
                    <Legend
                      wrapperStyle={{ fontSize: 12, paddingTop: 12 }}
                      formatter={(value) => <span style={{ color: 'var(--ink-secondary)' }}>{value}</span>}
                      iconType="square"
                      iconSize={8}
                    />
                    <Bar dataKey="completed" name="Completed" fill="var(--chart-completed)" radius={[1, 1, 0, 0]} maxBarSize={24} />
                    <Bar dataKey="correct" name="Correct" fill="var(--accent)" radius={[1, 1, 0, 0]} maxBarSize={24} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </section>

            <section className="panel p-6">
              <h2 className="text-[16px] font-medium text-ink">Attack category performance</h2>
              <p className="mt-0.5 text-xs text-muted">Accuracy across attempted vectors</p>
              <div className="mt-6 space-y-5">
                {data.by_category.map((cat) => (
                  <div key={cat.category}>
                    <div className="flex items-baseline justify-between gap-2 text-[13px]">
                      <span className="font-medium text-ink">{categoryLabel(cat.category)}</span>
                      <span className="font-mono text-xs text-secondary tabular-nums">
                        {cat.correct}/{cat.completed} · {cat.accuracy === null ? '0.0' : cat.accuracy.toFixed(1)}%
                      </span>
                    </div>
                    <div className="mt-2 h-1.5 overflow-hidden bg-raised">
                      <div
                        className="h-full bg-accent transition-[width] duration-300"
                        style={{ width: `${cat.accuracy ?? 0}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </section>
          </div>
        </>
      )}

      {/* Daily & weekly challenges + Badges */}
      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        {data.challenges && data.challenges.length > 0 && (
          <section className="panel p-6">
            <h2 className="text-[16px] font-medium text-ink">Daily & weekly challenges</h2>
            <p className="mt-0.5 text-xs text-muted">Live status derived from your saved attempts</p>
            <div className="mt-5 space-y-3">
              {data.challenges.map((ch) => {
                const pct = Math.min(100, (ch.progress / Math.max(1, ch.target)) * 100)
                return (
                  <div key={ch.id} className="panel-inset p-4">
                    <div className="flex items-center justify-between gap-3">
                      <div className="flex items-center gap-2">
                        <span className={`tag ${ch.completed ? 'tag-accent' : ''}`}>
                          {ch.period === 'daily' ? 'Daily' : 'Weekly'}
                        </span>
                        <p className="text-[13px] font-medium text-ink">{ch.title}</p>
                      </div>
                      <span className="font-mono text-[11px] text-accent-ink tabular-nums">
                        {ch.completed ? 'Complete' : `+${ch.xp_reward} XP`}
                      </span>
                    </div>
                    <p className="mt-1.5 text-xs text-secondary">{ch.description}</p>
                    <div className="mt-3 flex items-center gap-3">
                      <div className="h-1 flex-1 overflow-hidden bg-raised">
                        <div className="h-full bg-accent" style={{ width: `${pct}%` }} />
                      </div>
                      <span className="font-mono text-[11px] text-muted tabular-nums">
                        {ch.progress}/{ch.target}
                      </span>
                    </div>
                  </div>
                )
              })}
            </div>
          </section>
        )}

        {data.achievements && data.achievements.length > 0 && (
          <section className="panel p-6">
            <div className="flex items-baseline justify-between gap-2">
              <div>
                <h2 className="text-[16px] font-medium text-ink">Achievement badges</h2>
                <p className="mt-0.5 text-xs text-muted">
                  {data.achievements.filter((a) => a.unlocked).length} of {data.achievements.length} unlocked
                </p>
              </div>
              <Link to="/leaderboard" className="text-xs text-accent-ink hover:underline">
                View leaderboard
              </Link>
            </div>
            <div className="mt-5 grid gap-3 sm:grid-cols-2">
              {data.achievements.map((ach) => (
                <div
                  key={ach.code}
                  className={`rounded-[2px] border p-3.5 ${
                    ach.unlocked ? 'border-accent-line bg-accent-soft' : 'border-line bg-rail opacity-75'
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <BadgeIcon iconKey={ach.icon_key} unlocked={ach.unlocked} />
                      <p className="text-[13px] font-medium text-ink">{ach.title}</p>
                    </div>
                    <span className="font-mono text-[11px] text-muted tabular-nums">+{ach.xp_bonus} XP</span>
                  </div>
                  <p className="mt-1.5 text-xs leading-relaxed text-secondary">{ach.description}</p>
                </div>
              ))}
            </div>
          </section>
        )}
      </div>

      {/* Recent attempts table */}
      {data.recent_attempts.length > 0 && (
        <section className="panel mt-6 overflow-hidden">
          <div className="flex items-center justify-between border-b border-line px-6 py-4">
            <h2 className="text-[16px] font-medium text-ink">Recent activity</h2>
            <span className="font-mono text-xs text-muted tabular-nums">{data.recent_attempts.length} shown</span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-[13px]">
              <thead className="border-b border-line text-xs text-muted">
                <tr>
                  <th className="px-6 py-3 font-normal">Scenario</th>
                  <th className="px-6 py-3 font-normal">Category</th>
                  <th className="px-6 py-3 font-normal">Difficulty</th>
                  <th className="px-6 py-3 font-normal">Result</th>
                  <th className="px-6 py-3 text-right font-normal">XP</th>
                  <th className="px-6 py-3 text-right font-normal">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {data.recent_attempts.map((item) => (
                  <tr key={item.id} className="transition-colors hover:bg-row-hover">
                    <td className="px-6 py-3 font-medium text-ink">{item.scenario_title}</td>
                    <td className="px-6 py-3 text-secondary">{categoryLabel(item.category)}</td>
                    <td className="px-6 py-3 font-mono text-xs text-muted">{difficultyLabel(item.difficulty)}</td>
                    <td className="px-6 py-3">
                      <span className="inline-flex items-center gap-2">
                        <StatusDot tone={item.is_correct ? 'positive' : 'negative'} />
                        <span className={item.is_correct ? 'text-positive-ink' : 'text-negative-ink'}>
                          {item.is_correct ? 'Correct' : 'Incorrect'}
                        </span>
                      </span>
                    </td>
                    <td className="px-6 py-3 text-right font-mono text-xs text-accent-ink tabular-nums">
                      +{item.xp_earned ?? item.score}
                    </td>
                    <td className="px-6 py-3 text-right font-mono text-xs text-muted tabular-nums">
                      {formatDate(item.completed_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      <div className="mt-6">
        <Alert tone="info" title="Privacy & scoring integrity">
          Attempts are scored once on the server so retries never duplicate XP. Administrators view aggregate totals only, never your analyser message text.
        </Alert>
      </div>
    </div>
  )
}

import { useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { ArrowRight, Search } from 'lucide-react'
import { api, queryString } from '../api/client'
import type { Paginated, ScenarioSummary } from '../types'
import {
  EmptyState,
  ErrorState,
  LoadingState,
  PageHeading,
  StatusDot,
  categoryLabel,
  difficultyLabel,
} from '../components/UI'

const CATEGORIES = [
  '',
  'phishing',
  'smishing',
  'vishing',
  'impersonation',
  'suspicious_link',
  'social_media',
]
const DIFFICULTIES = ['', 'beginner', 'intermediate', 'advanced']

export function CataloguePage() {
  const [params, setParams] = useSearchParams()
  const [search, setSearch] = useState(params.get('q') ?? '')
  const category = params.get('category') ?? ''
  const difficulty = params.get('difficulty') ?? ''
  const page = Number(params.get('page') ?? '1')

  const qs = queryString({ category, difficulty, q: params.get('q'), page, page_size: 30 })
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['scenarios', qs],
    queryFn: () => api<Paginated<ScenarioSummary>>(`/scenarios${qs}`),
  })

  function updateParam(key: string, value: string) {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value)
    else next.delete(key)
    if (key !== 'page') next.delete('page')
    setParams(next)
  }

  function onSearch(event: FormEvent) {
    event.preventDefault()
    updateParam('q', search.trim())
  }

  const pageCount = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1

  return (
    <div className="app-shell enter-subtle">
      <PageHeading
        code="sim/centre"
        title="Simulation centre"
        description="Inspect fictional emails, SMS threads, phone transcripts, QR traps and social DMs. Five scenarios per attack vector"
      />

      <div className="panel divide-y divide-line">
        <div className="flex flex-wrap items-center gap-1 p-3" role="group" aria-label="Filter by category">
          {CATEGORIES.map((key) => {
            const active = category === key
            return (
              <button
                key={key || 'all'}
                type="button"
                onClick={() => updateParam('category', key)}
                aria-pressed={active}
                className={`inline-flex h-8 items-center whitespace-nowrap rounded-control border px-3 text-[12px] font-medium transition-colors ${
                  active
                    ? 'border-accent-line bg-accent-soft text-accent-ink'
                    : 'border-transparent bg-transparent text-secondary hover:bg-ghost-hover hover:text-ink'
                }`}
              >
                {key ? categoryLabel(key) : 'All vectors'}
              </button>
            )
          })}
        </div>

        <div className="flex flex-col gap-3 p-3 sm:flex-row sm:items-center sm:justify-between">
          <form onSubmit={onSearch} className="flex-1 sm:max-w-[340px]">
            <label htmlFor="scenario-search" className="sr-only">Search</label>
            <div className="relative">
              <input
                id="scenario-search"
                className="field h-9 w-full py-0 pl-9 pr-3 text-[13px]"
                placeholder="Search scenarios"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                maxLength={120}
              />
              <Search
                size={15}
                strokeWidth={1.5}
                className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted"
                aria-hidden="true"
              />
            </div>
          </form>

          <div className="flex items-center gap-2.5">
            <label htmlFor="difficulty-filter" className="text-xs text-muted">Difficulty</label>
            <select
              id="difficulty-filter"
              className="field h-9 w-[156px] py-0 text-[13px]"
              value={difficulty}
              onChange={(e) => updateParam('difficulty', e.target.value)}
            >
              {DIFFICULTIES.map((d) => (
                <option key={d || 'all'} value={d}>
                  {d ? difficultyLabel(d) : 'All levels'}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      <div className="mt-6">
        {isLoading && <LoadingState label="Loading scenarios" />}
        {error && <ErrorState error={error} retry={() => void refetch()} />}
        {data && data.items.length === 0 && (
          <EmptyState title="No scenarios match your filters">
            Clear a filter or search term to view more exercises.
          </EmptyState>
        )}
        {data && data.items.length > 0 && (
          <>
            <p className="mb-4 font-mono text-xs text-muted tabular-nums">
              Showing {data.items.length} of {data.total} published scenarios
            </p>
            <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {data.items.map((scenario) => (
                <article
                  key={scenario.id}
                  className="panel flex flex-col p-5 transition-colors hover:border-line-strong hover:bg-card-hover"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs text-secondary">{categoryLabel(scenario.category)}</span>
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-[11px] text-accent-ink tabular-nums">
                        {scenario.xp_reward ?? 100} XP
                      </span>
                      <span className="tag">{difficultyLabel(scenario.difficulty)}</span>
                    </div>
                  </div>
                  <h2 className="mt-3 text-[16px] font-medium text-ink">{scenario.title}</h2>
                  <p className="mt-2 flex-1 text-[13px] leading-relaxed text-secondary">{scenario.description}</p>
                  <div className="mt-5 flex items-center justify-between border-t border-line pt-4">
                    {scenario.completed ? (
                      <span className="inline-flex items-center gap-2 text-xs">
                        <StatusDot tone={scenario.last_is_correct ? 'positive' : 'negative'} />
                        <span className={scenario.last_is_correct ? 'text-positive-ink' : 'text-negative-ink'}>
                          {scenario.last_is_correct ? 'Completed: correct' : 'Completed: incorrect'}
                        </span>
                      </span>
                    ) : (
                      <span className="font-mono text-[11px] text-muted">Pending</span>
                    )}
                    <Link
                      to={`/train/${scenario.id}`}
                      className="inline-flex items-center gap-1.5 text-[13px] font-medium text-ink transition-colors hover:text-accent-ink"
                    >
                      {scenario.completed ? 'Review' : 'Start'}
                      <ArrowRight size={14} strokeWidth={1.5} aria-hidden="true" />
                    </Link>
                  </div>
                </article>
              ))}
            </div>
            {pageCount > 1 && (
              <nav aria-label="Catalogue pages" className="mt-8 flex items-center justify-center gap-3">
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  disabled={page <= 1}
                  onClick={() => updateParam('page', String(page - 1))}
                >
                  Previous
                </button>
                <span className="font-mono text-xs text-muted tabular-nums">
                  Page {page} of {pageCount}
                </span>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  disabled={page >= pageCount}
                  onClick={() => updateParam('page', String(page + 1))}
                >
                  Next
                </button>
              </nav>
            )}
          </>
        )}
      </div>
    </div>
  )
}

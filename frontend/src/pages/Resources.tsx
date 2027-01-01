import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { ArrowLeft, ArrowRight } from 'lucide-react'
import { api, queryString } from '../api/client'
import { useAuth } from '../context/AuthContext'
import type { LearningResource } from '../types'
import { EmptyState, ErrorState, LoadingState, PageHeading, formatDate } from '../components/UI'

export function ResourcesPage() {
  const { user } = useAuth()
  const [category, setCategory] = useState('')
  const qs = queryString({ category })
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['resources', qs],
    queryFn: () => api<{ items: LearningResource[] }>(`/resources${qs}`),
  })
  const categories = Array.from(new Set((data?.items ?? []).map((r) => r.category)))
  const wrapperClass = user ? 'app-shell enter-subtle' : 'shell py-12 enter-subtle'

  return (
    <div className={wrapperClass}>
      <PageHeading
        title="Learning resources"
        description="Short field guides on the tactics behind social engineering and the checks that work"
      />

      <div className="mb-6 flex flex-wrap gap-1.5" role="group" aria-label="Filter resources by topic">
        <button
          type="button"
          onClick={() => setCategory('')}
          aria-pressed={category === ''}
          className={`inline-flex h-9 items-center rounded-control border px-3 text-[13px] font-medium transition-colors ${
            category === ''
              ? 'border-line-strong bg-raised text-ink'
              : 'border-transparent bg-transparent text-secondary hover:bg-ghost-hover hover:text-ink'
          }`}
        >
          All topics
        </button>
        {categories.map((cat) => (
          <button
            key={cat}
            type="button"
            onClick={() => setCategory(cat)}
            aria-pressed={category === cat}
            className={`inline-flex h-9 items-center rounded-control border px-3 text-[13px] font-medium transition-colors ${
              category === cat
                ? 'border-line-strong bg-raised text-ink'
                : 'border-transparent bg-transparent text-secondary hover:bg-ghost-hover hover:text-ink'
            }`}
          >
            {cat}
          </button>
        ))}
      </div>

      {isLoading && <LoadingState label="Loading resources" />}
      {error && <ErrorState error={error} retry={() => void refetch()} />}
      {data && data.items.length === 0 && (
        <EmptyState title="No resources in this topic">Choose another topic above.</EmptyState>
      )}
      {data && data.items.length > 0 && (
        <div className="grid gap-4 md:grid-cols-2">
          {data.items.map((item) => {
            const preview = item.body.split('\n').find((line) => line.trim().length > 60) ?? ''
            const snippet = preview.length > 180 ? `${preview.slice(0, 180).trimEnd()}…` : preview
            return (
              <article
                key={item.id}
                className="panel flex flex-col p-6 transition-colors hover:border-line-strong hover:bg-card-hover"
              >
                <span className="text-xs text-accent">{item.category}</span>
                <h2 className="mt-2.5 text-[16px] font-medium text-ink">{item.title}</h2>
                <p className="mt-2 flex-1 text-[13px] leading-relaxed text-secondary">{snippet}</p>
                <Link
                  to={`/learn/${item.slug}`}
                  className="mt-5 inline-flex items-center gap-1.5 text-[13px] font-medium text-ink transition-colors hover:text-accent"
                >
                  Read guide
                  <ArrowRight size={14} strokeWidth={1.5} aria-hidden="true" />
                </Link>
              </article>
            )
          })}
        </div>
      )}
    </div>
  )
}

export function ResourceDetailPage() {
  const { user } = useAuth()
  const { slug = '' } = useParams()
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['resource', slug],
    queryFn: () => api<LearningResource>(`/resources/${slug}`),
    enabled: Boolean(slug),
  })
  const wrapperClass = user ? 'app-shell max-w-[820px] enter-subtle' : 'shell max-w-[820px] py-12 enter-subtle'

  if (isLoading) return <div className={wrapperClass}><LoadingState label="Loading guide" /></div>
  if (error || !data) return <div className={wrapperClass}><ErrorState error={error} retry={() => void refetch()} /></div>

  return (
    <div className={wrapperClass}>
      <Link
        to="/learn"
        className="mb-6 inline-flex items-center gap-1.5 text-[13px] text-secondary transition-colors hover:text-ink"
      >
        <ArrowLeft size={15} strokeWidth={1.5} aria-hidden="true" />
        All resources
      </Link>

      <PageHeading
        title={data.title}
        meta={
          <>
            <span className="tag">{data.category}</span>
            <span className="font-mono text-xs text-muted">Updated {formatDate(data.updated_at)}</span>
          </>
        }
      />

      <article className="panel p-6 sm:p-8">
        <div className="space-y-4 text-[14px] leading-[1.7] text-secondary">
          {data.body.split('\n').map((line, index) => {
            if (!line.trim()) return null
            if (line.startsWith('- ')) {
              return (
                <p key={index} className="border-l border-line-strong pl-4 text-[13px] text-secondary">
                  {line.slice(2)}
                </p>
              )
            }
            return (
              <p key={index} className="max-w-reading text-ink/90">
                {line}
              </p>
            )
          })}
        </div>
      </article>

      <div className="mt-6 flex flex-wrap gap-3">
        <Link to="/scenarios" className="btn btn-primary">Practise a scenario</Link>
        <Link to="/learn" className="btn btn-secondary">Back to resources</Link>
      </div>
    </div>
  )
}

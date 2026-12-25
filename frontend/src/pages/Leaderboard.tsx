import { useQuery } from '@tanstack/react-query'
import { Flame, Trophy } from 'lucide-react'
import { api } from '../api/client'
import type { LeaderboardResponse } from '../types'
import {
  AvatarGlyph,
  EmptyState,
  ErrorState,
  LoadingState,
  PageHeading,
} from '../components/UI'

function initials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean)
  if (parts.length === 0) return 'U'
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase()
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase()
}

export function LeaderboardPage() {
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['leaderboard'],
    queryFn: () => api<LeaderboardResponse>('/leaderboard?limit=25'),
  })

  return (
    <div className="app-shell enter-subtle">
      <PageHeading
        code="ops/leaderboard"
        title="Leaderboard"
        description="Live database rankings sorted by XP earned and training streak. Email addresses are never exposed"
        meta={
          data?.current_user_rank ? (
            <span className="tag tag-accent">Your rank: #{data.current_user_rank}</span>
          ) : undefined
        }
      />

      {isLoading && <LoadingState label="Loading rankings" />}
      {error && <ErrorState error={error} retry={() => void refetch()} />}
      {data && data.entries.length === 0 && (
        <EmptyState title="No learners ranked yet">
          Complete scenarios to earn XP and appear on the leaderboard.
        </EmptyState>
      )}
      {data && data.entries.length > 0 && (
        <div className="panel overflow-hidden">
          <div className="flex items-center justify-between border-b border-line bg-rail px-6 py-3">
            <span className="inline-flex items-center gap-2 font-mono text-xs text-secondary">
              <Trophy size={14} strokeWidth={1.5} className="text-accent-ink" aria-hidden="true" />
              Top defenders
            </span>
            <span className="font-mono text-xs text-muted tabular-nums">{data.entries.length} accounts</span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-[13px]">
              <thead className="border-b border-line text-xs text-muted">
                <tr>
                  <th className="px-6 py-3 font-normal">Rank</th>
                  <th className="px-6 py-3 font-normal">Defender</th>
                  <th className="px-6 py-3 text-right font-normal">Level</th>
                  <th className="px-6 py-3 text-right font-normal">XP</th>
                  <th className="px-6 py-3 text-right font-normal">Completed</th>
                  <th className="px-6 py-3 text-right font-normal">Accuracy</th>
                  <th className="px-6 py-3 text-right font-normal">Streak</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {data.entries.map((row) => (
                  <tr
                    key={row.user_id}
                    className={row.is_current_user ? 'bg-accent-soft' : 'hover:bg-row-hover'}
                  >
                    <td className="px-6 py-3 font-mono text-xs text-muted tabular-nums">
                      #{String(row.rank).padStart(2, '0')}
                    </td>
                    <td className="px-6 py-3">
                      <div className="flex items-center gap-3">
                        <AvatarGlyph
                          avatarKey={row.avatar_key}
                          initials={initials(row.display_name)}
                          size={28}
                        />
                        <span className="font-medium text-ink">
                          {row.display_name}
                          {row.is_current_user && (
                            <span className="ml-2 font-mono text-[11px] text-accent-ink">(you)</span>
                          )}
                        </span>
                      </div>
                    </td>
                    <td className="px-6 py-3 text-right font-mono text-xs text-secondary tabular-nums">
                      L{row.level}
                    </td>
                    <td className="px-6 py-3 text-right font-mono text-xs font-medium text-accent-ink tabular-nums">
                      {row.xp}
                    </td>
                    <td className="px-6 py-3 text-right font-mono text-xs text-secondary tabular-nums">
                      {row.completed}
                    </td>
                    <td className="px-6 py-3 text-right font-mono text-xs text-secondary tabular-nums">
                      {row.accuracy === null ? '—' : `${row.accuracy.toFixed(1)}%`}
                    </td>
                    <td className="px-6 py-3 text-right font-mono text-xs text-warn-ink tabular-nums">
                      <span className="inline-flex items-center justify-end gap-1">
                        <Flame size={12} strokeWidth={1.5} aria-hidden="true" />
                        {row.streak_days}d
                      </span>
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

import type { ReactNode } from 'react'
import { AlertCircle, CheckCircle2, Info } from 'lucide-react'
import { errorMessage } from '../api/client'

export function BrandMark({ size = 22 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <rect x="2" y="2" width="20" height="20" fill="var(--mark-bg)" stroke="var(--mark-stroke)" strokeWidth="1.25" />
      <path d="M2 7V2H7" stroke="var(--accent)" strokeWidth="1.75" />
      <path d="M22 17V22H17" stroke="var(--accent)" strokeWidth="1.75" />
      <path d="M8.5 7.5V16.5" stroke="var(--mark-bar)" strokeWidth="1.75" />
      <path d="M15.5 7.5V16.5" stroke="var(--mark-bar)" strokeWidth="1.75" />
      <rect x="10.75" y="10.75" width="2.5" height="2.5" fill="var(--accent)" />
    </svg>
  )
}

export const AVATAR_OPTIONS = [
  { key: 'grid', label: 'Grid' },
  { key: 'crosshair', label: 'Reticle' },
  { key: 'shield', label: 'Perimeter' },
  { key: 'signal', label: 'Signal' },
  { key: 'node', label: 'Node' },
  { key: 'hex', label: 'Sector' },
] as const

export function AvatarGlyph({
  avatarKey = 'grid',
  initials = 'U',
  size = 32,
}: {
  avatarKey?: string | null
  initials?: string
  size?: number
}) {
  const stroke = 'var(--accent)'
  const muted = 'var(--ink-muted)'

  return (
    <span
      className="relative inline-flex shrink-0 items-center justify-center rounded-[2px] border border-line-strong bg-raised font-mono text-[11px] font-medium text-ink"
      style={{ width: size, height: size }}
      aria-hidden="true"
    >
      {avatarKey === 'crosshair' ? (
        <svg width={size * 0.68} height={size * 0.68} viewBox="0 0 24 24" fill="none">
          <circle cx="12" cy="12" r="7" stroke={muted} strokeWidth="1.5" />
          <path d="M12 2V7M12 17V22M2 12H7M17 12H22" stroke={stroke} strokeWidth="1.5" />
          <rect x="10.5" y="10.5" width="3" height="3" fill={stroke} />
        </svg>
      ) : avatarKey === 'shield' ? (
        <svg width={size * 0.68} height={size * 0.68} viewBox="0 0 24 24" fill="none">
          <path d="M12 3L20 6.5V12C20 16.8 16.5 20.1 12 21.5C7.5 20.1 4 16.8 4 12V6.5L12 3Z" stroke={muted} strokeWidth="1.5" />
          <path d="M9 12L11 14L15 10" stroke={stroke} strokeWidth="1.75" />
        </svg>
      ) : avatarKey === 'signal' ? (
        <svg width={size * 0.68} height={size * 0.68} viewBox="0 0 24 24" fill="none">
          <path d="M4 17V13M9 17V9M14 17V11M19 17V5" stroke={stroke} strokeWidth="2" />
          <path d="M2 20H22" stroke={muted} strokeWidth="1.5" />
        </svg>
      ) : avatarKey === 'node' ? (
        <svg width={size * 0.68} height={size * 0.68} viewBox="0 0 24 24" fill="none">
          <path d="M5 17L12 5L19 17H5Z" stroke={muted} strokeWidth="1.5" />
          <rect x="10.5" y="3.5" width="3" height="3" fill={stroke} />
          <rect x="3.5" y="15.5" width="3" height="3" fill={muted} />
          <rect x="17.5" y="15.5" width="3" height="3" fill={muted} />
        </svg>
      ) : avatarKey === 'hex' ? (
        <svg width={size * 0.68} height={size * 0.68} viewBox="0 0 24 24" fill="none">
          <polygon points="12,3 20,7.5 20,16.5 12,21 4,16.5 4,7.5" stroke={muted} strokeWidth="1.5" />
          <polygon points="12,8 16,10.25 16,13.75 12,16 8,13.75 8,10.25" stroke={stroke} strokeWidth="1.5" />
        </svg>
      ) : (
        <span>{initials}</span>
      )}
    </span>
  )
}

export function Field({
  label,
  id,
  error,
  hint,
  required,
  children,
}: {
  label: string
  id: string
  error?: string
  hint?: string
  required?: boolean
  children: ReactNode
}) {
  return (
    <div>
      <label className="label" htmlFor={id}>
        {label}
        {required && (
          <span className="ml-1 text-xs font-normal text-negative-ink" aria-hidden="true">*</span>
        )}
      </label>
      {children}
      {hint && !error && <p className="mt-1.5 text-xs text-muted">{hint}</p>}
      {error && (
        <p id={`${id}-error`} role="alert" className="mt-1.5 text-xs text-negative-ink">
          {error}
        </p>
      )}
    </div>
  )
}

export function Alert({
  tone = 'info',
  title,
  children,
}: {
  tone?: 'info' | 'success' | 'danger' | 'warning'
  title?: string
  children?: ReactNode
}) {
  const styles = {
    info: 'border-line-strong bg-surface text-secondary',
    success: 'border-positive-line bg-positive-soft text-positive-ink',
    danger: 'border-negative-line bg-negative-soft text-negative-ink',
    warning: 'border-warn-line bg-warn-soft text-warn-ink',
  }[tone]
  const iconTone = {
    info: 'text-muted',
    success: 'text-positive',
    danger: 'text-negative',
    warning: 'text-warn',
  }[tone]
  const Icon = tone === 'success' ? CheckCircle2 : tone === 'info' ? Info : AlertCircle

  return (
    <div
      role={tone === 'danger' ? 'alert' : 'status'}
      className={`rounded-control border px-4 py-3 text-[13px] leading-relaxed ${styles}`}
    >
      <div className="flex items-start gap-2.5">
        <Icon size={16} strokeWidth={1.5} className={`mt-0.5 shrink-0 ${iconTone}`} aria-hidden="true" />
        <div className="min-w-0">
          {title && <p className="font-medium text-ink">{title}</p>}
          {children && <div className={title ? 'mt-0.5' : ''}>{children}</div>}
        </div>
      </div>
    </div>
  )
}

export function ErrorState({ error, retry }: { error: unknown; retry?: () => void }) {
  return (
    <Alert tone="danger" title="Could not load this view">
      <p>{errorMessage(error)}</p>
      {retry && (
        <button type="button" onClick={retry} className="link mt-2 text-[13px] font-medium">
          Try again
        </button>
      )}
    </Alert>
  )
}

export function LoadingState({ label = 'Loading' }: { label?: string }) {
  return (
    <div role="status" aria-live="polite" className="flex items-center gap-3 py-12 font-mono text-xs text-muted">
      <span
        className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-line-strong border-t-accent"
        aria-hidden="true"
      />
      {label}
    </div>
  )
}

export function EmptyState({
  title,
  children,
  action,
}: {
  title: string
  children: ReactNode
  action?: ReactNode
}) {
  return (
    <div className="panel px-6 py-12 text-center">
      <h3 className="text-[15px] font-medium text-ink">{title}</h3>
      <p className="mx-auto mt-2 max-w-[44ch] text-[13px] text-muted">{children}</p>
      {action && <div className="mt-6 flex justify-center">{action}</div>}
    </div>
  )
}

export function PageHeading({
  title,
  description,
  action,
  meta,
  code,
}: {
  title: string
  description?: string
  action?: ReactNode
  meta?: ReactNode
  code?: string
}) {
  return (
    <div className="mb-8 flex flex-col gap-4 border-b border-line pb-6 sm:flex-row sm:items-end sm:justify-between">
      <div className="min-w-0">
        {(meta || code) && (
          <div className="mb-2 flex flex-wrap items-center gap-2">
            {code && <span className="font-mono text-[11px] text-muted">{code}</span>}
            {meta}
          </div>
        )}
        <h1 className="text-[28px] font-medium tracking-[-0.028em] sm:text-[34px]">{title}</h1>
        {description && <p className="mt-2 max-w-reading text-[14px] text-secondary">{description}</p>}
      </div>
      {action && <div className="flex shrink-0 items-center gap-2">{action}</div>}
    </div>
  )
}

export function StatusDot({ tone = 'neutral' }: { tone?: 'neutral' | 'positive' | 'negative' | 'accent' | 'warn' }) {
  const cls = {
    neutral: 'bg-muted',
    positive: 'bg-positive',
    negative: 'bg-negative',
    accent: 'bg-accent',
    warn: 'bg-warn',
  }[tone]
  return <span className={`status-dot ${cls}`} aria-hidden="true" />
}

export const CATEGORY_LABELS: Record<string, string> = {
  phishing: 'Phishing',
  smishing: 'Smishing',
  vishing: 'Vishing',
  impersonation: 'Impersonation',
  suspicious_link: 'QR-code scams',
  qr_code: 'QR-code scams',
  social_media: 'Social media scams',
  network_security: 'Network security',
  malware_awareness: 'Malware awareness',
  web_security: 'Web application security',
  iot_security: 'IoT security',
  identity_access: 'Identity and access',
  password_security: 'Password security',
  phishing_social: 'Phishing and social engineering',
}

export const DIFFICULTY_LABELS: Record<string, string> = {
  beginner: 'Easy',
  intermediate: 'Medium',
  advanced: 'Hard',
  easy: 'Easy',
  medium: 'Medium',
  hard: 'Hard',
}

export function categoryLabel(value: string): string {
  return CATEGORY_LABELS[value] ?? value.replace(/_/g, ' ')
}

export function difficultyLabel(value: string): string {
  return DIFFICULTY_LABELS[value] ?? value
}

export function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })
}

export function formatShortDate(iso: string): string {
  const [y, m, d] = iso.slice(0, 10).split('-').map(Number)
  if (!y || !m || !d) return iso
  return new Date(y, m - 1, d).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' })
}

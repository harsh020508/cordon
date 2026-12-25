import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { errorMessage } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { AVATAR_OPTIONS, Alert, AvatarGlyph, Field, PageHeading, formatDate } from '../components/UI'

function initials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean)
  if (parts.length === 0) return 'U'
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase()
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase()
}

export function ProfilePage() {
  const { user, updateProfile, logout } = useAuth()
  const navigate = useNavigate()
  const [name, setName] = useState(user?.full_name ?? '')
  const [avatarKey, setAvatarKey] = useState(user?.avatar_key ?? 'grid')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  if (!user) return null

  async function handleSave(event: FormEvent) {
    event.preventDefault()
    setError('')
    setMessage('')
    if (name.trim().length < 2) {
      setError('Enter at least two characters.')
      return
    }
    setSaving(true)
    try {
      await updateProfile(name.trim(), avatarKey)
      setMessage('Your profile was updated.')
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="app-shell max-w-[780px] enter-subtle">
      <PageHeading
        code="ops/profile"
        title="Your profile"
        description="Account details, progression rank and privacy summary"
      />

      <div className="panel reticle divide-y divide-line">
        <div className="flex flex-col gap-5 p-6 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-4">
            <AvatarGlyph avatarKey={avatarKey} initials={initials(user.full_name)} size={52} />
            <div>
              <h2 className="text-[18px] font-medium text-ink">{user.full_name}</h2>
              <p className="font-mono text-xs text-muted">{user.email}</p>
            </div>
          </div>
          <div className="flex gap-4 font-mono text-xs tabular-nums">
            <div className="panel-inset px-3 py-2 text-center">
              <p className="text-[11px] text-muted">Level</p>
              <p className="mt-0.5 text-[15px] text-accent-ink">{user.level ?? 1}</p>
            </div>
            <div className="panel-inset px-3 py-2 text-center">
              <p className="text-[11px] text-muted">XP</p>
              <p className="mt-0.5 text-[15px] text-ink">{user.xp ?? 0}</p>
            </div>
            <div className="panel-inset px-3 py-2 text-center">
              <p className="text-[11px] text-muted">Streak</p>
              <p className="mt-0.5 text-[15px] text-warn-ink">{user.streak_days ?? 0}d</p>
            </div>
          </div>
        </div>

        <dl className="grid gap-5 p-6 sm:grid-cols-3">
          <div>
            <dt className="text-xs text-muted">Role</dt>
            <dd className="mt-1 text-[14px] font-medium capitalize text-ink">{user.role}</dd>
          </div>
          <div>
            <dt className="text-xs text-muted">Registered</dt>
            <dd className="mt-1 font-mono text-[13px] text-secondary tabular-nums">
              {formatDate(user.created_at)}
            </dd>
          </div>
          <div>
            <dt className="text-xs text-muted">Account status</dt>
            <dd className="mt-1 text-[14px] font-medium text-ink">
              {user.is_active ? 'Active' : 'Disabled'}
            </dd>
          </div>
        </dl>

        <form onSubmit={handleSave} className="space-y-5 p-6">
          <Field label="Display name" id="profile-name" error={error}>
            <input
              id="profile-name"
              className="field max-w-[360px]"
              value={name}
              onChange={(e) => setName(e.target.value)}
              maxLength={120}
              required
            />
          </Field>
          <div>
            <p className="label">Profile glyph</p>
            <div className="flex flex-wrap gap-2">
              {AVATAR_OPTIONS.map((opt) => (
                <button
                  key={opt.key}
                  type="button"
                  onClick={() => setAvatarKey(opt.key)}
                  aria-label={`Select ${opt.label} glyph`}
                  aria-pressed={avatarKey === opt.key}
                  className={`flex items-center gap-2 rounded-[2px] border px-2.5 py-1.5 text-xs transition-colors ${
                    avatarKey === opt.key
                      ? 'border-accent bg-accent-soft text-accent-ink'
                      : 'border-line bg-rail text-secondary hover:border-line-strong'
                  }`}
                >
                  <AvatarGlyph avatarKey={opt.key} initials={initials(user.full_name)} size={22} />
                  <span>{opt.label}</span>
                </button>
              ))}
            </div>
          </div>
          {message && <Alert tone="success">{message}</Alert>}
          <button type="submit" disabled={saving} className="btn btn-primary">
            {saving ? 'Saving' : 'Save profile'}
          </button>
        </form>
      </div>

      <div className="panel mt-6 p-6">
        <h2 className="text-[16px] font-medium text-ink">Data Cordon stores</h2>
        <ul className="mt-4 space-y-2.5 text-[13px] text-secondary">
          {[
            'Your name, normalised email, geometric glyph key and salted Argon2id password hash.',
            'Scenario and deepfake decisions, scores, XP, streaks and achievement unlock dates.',
            'Analyser metadata only when you opt in; message text stays null unless explicitly consented.',
            'Revoked JWT identifiers (jti) cleared on logout so signed-out tokens cannot be replayed.',
          ].map((item, idx) => (
            <li key={item} className="flex gap-3">
              <span className="font-mono text-xs text-muted tabular-nums">
                {String(idx + 1).padStart(2, '0')}
              </span>
              <span>{item}</span>
            </li>
          ))}
        </ul>
        <button
          type="button"
          onClick={async () => {
            await logout()
            navigate('/')
          }}
          className="btn btn-secondary mt-6"
        >
          Sign out
        </button>
      </div>
    </div>
  )
}

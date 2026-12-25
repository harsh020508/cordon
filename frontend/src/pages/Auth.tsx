import { useState, type FormEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { Eye, EyeOff } from 'lucide-react'
import { api, ApiError, errorMessage } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { AVATAR_OPTIONS, Alert, AvatarGlyph, BrandMark, Field } from '../components/UI'

function passwordStrength(pw: string): { score: number; label: string; tone: string } {
  let score = 0
  if (pw.length >= 8) score += 1
  if (/[a-z]/.test(pw) && /[A-Z]/.test(pw)) score += 1
  if (/\d/.test(pw)) score += 1
  if (/[^A-Za-z0-9]/.test(pw) || pw.length >= 12) score += 1
  if (!pw) return { score: 0, label: 'Empty', tone: 'bg-raised' }
  if (score <= 1) return { score, label: 'Weak', tone: 'bg-negative' }
  if (score === 2) return { score, label: 'Fair', tone: 'bg-warn' }
  if (score === 3) return { score, label: 'Good', tone: 'bg-positive' }
  return { score, label: 'Strong', tone: 'bg-accent' }
}

function PasswordStrengthMeter({ password }: { password: string }) {
  const { score, label, tone } = passwordStrength(password)
  if (!password) return null
  return (
    <div className="mt-2">
      <div className="grid grid-cols-4 gap-1">
        {[1, 2, 3, 4].map((step) => (
          <div
            key={step}
            className={`h-1 transition-colors ${step <= score ? tone : 'bg-raised'}`}
          />
        ))}
      </div>
      <p className="mt-1 font-mono text-[11px] text-muted">
        Strength: <span className="text-secondary">{label}</span>
      </p>
    </div>
  )
}

function PasswordField({
  label = 'Password',
  id,
  value,
  onChange,
  error,
  autoComplete,
  showStrength = false,
}: {
  label?: string
  id: string
  value: string
  onChange: (v: string) => void
  error?: string
  autoComplete: string
  showStrength?: boolean
}) {
  const [visible, setVisible] = useState(false)
  return (
    <Field label={label} id={id} error={error}>
      <div className="relative">
        <input
          id={id}
          type={visible ? 'text' : 'password'}
          className="field pr-10"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          autoComplete={autoComplete}
          aria-invalid={Boolean(error)}
          aria-describedby={error ? `${id}-error` : undefined}
          required
        />
        <button
          type="button"
          onClick={() => setVisible((v) => !v)}
          aria-label={visible ? 'Hide password' : 'Show password'}
          className="absolute right-1 top-1/2 flex h-8 w-8 -translate-y-1/2 items-center justify-center rounded-[2px] text-muted transition-colors hover:text-ink"
        >
          {visible ? <EyeOff size={16} strokeWidth={1.5} /> : <Eye size={16} strokeWidth={1.5} />}
        </button>
      </div>
      {showStrength && <PasswordStrengthMeter password={value} />}
    </Field>
  )
}

function AuthShell({
  code,
  title,
  description,
  children,
  footer,
}: {
  code: string
  title: string
  description: string
  children: React.ReactNode
  footer: React.ReactNode
}) {
  return (
    <div className="shell tactical-grid flex min-h-[calc(100vh-64px)] items-center justify-center py-16">
      <div className="panel reticle enter-subtle w-full max-w-[440px] p-8">
        <div className="mb-6 flex items-center justify-between">
          <div className="flex items-center gap-2.5 text-[14px] font-medium text-ink">
            <BrandMark size={20} />
            <span>Cordon</span>
          </div>
          <span className="font-mono text-[11px] text-muted">{code}</span>
        </div>
        <h1 className="text-2xl font-medium">{title}</h1>
        <p className="mt-2 text-[14px] text-secondary">{description}</p>
        <div className="mt-6">{children}</div>
        <div className="mt-6 border-t border-line pt-5 text-[13px] text-secondary">{footer}</div>
      </div>
    </div>
  )
}

export function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const from = (location.state as { from?: string } | null)?.from ?? '/dashboard'

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setError('')
    if (!email.trim() || !password) {
      setError('Enter your email and password.')
      return
    }
    setSubmitting(true)
    try {
      await login(email.trim(), password)
      navigate(from, { replace: true })
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthShell
      code="auth/login"
      title="Log in to Cordon"
      description="Continue your training and review your saved progress"
      footer={
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span>
            New here? <Link to="/register" className="link font-medium">Create an account</Link>
          </span>
          <Link to="/reset-password" className="text-xs text-muted transition-colors hover:text-ink">
            Reset password
          </Link>
        </div>
      }
    >
      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        {error && <Alert tone="danger">{error}</Alert>}
        <Field label="Email" id="login-email">
          <input
            id="login-email"
            type="email"
            className="field"
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </Field>
        <PasswordField
          id="login-password"
          value={password}
          onChange={setPassword}
          autoComplete="current-password"
        />
        <button type="submit" disabled={submitting} className="btn btn-primary mt-2 w-full">
          {submitting ? 'Signing in' : 'Log in'}
        </button>
      </form>
    </AuthShell>
  )
}

export function RegisterPage() {
  const { register } = useAuth()
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [avatarKey, setAvatarKey] = useState('crosshair')
  const [error, setError] = useState('')
  const [fields, setFields] = useState<Record<string, string>>({})
  const [createdEmail, setCreatedEmail] = useState('')
  const [submitting, setSubmitting] = useState(false)

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setError('')
    setFields({})
    if (fullName.trim().length < 2) {
      setFields({ full_name: 'Enter your full name.' })
      return
    }
    if (password.length < 8) {
      setFields({ password: 'Use at least 8 characters.' })
      return
    }
    setSubmitting(true)
    try {
      const user = await register(fullName.trim(), email.trim(), password, avatarKey)
      setCreatedEmail(user.email)
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message)
        setFields(err.fields)
      } else {
        setError(errorMessage(err))
      }
    } finally {
      setSubmitting(false)
    }
  }

  if (createdEmail) {
    return (
      <AuthShell
        code="auth/verified"
        title="Account created"
        description="Your account is ready. Sign in to start your first scenario"
        footer={<Link to="/login" className="btn btn-primary w-full">Go to log in</Link>}
      >
        <Alert tone="success" title="Account ready">
          Cordon created an account for {createdEmail}. Scenarios never ask for real passwords, codes or payment details.
        </Alert>
      </AuthShell>
    )
  }

  return (
    <AuthShell
      code="auth/register"
      title="Create your account"
      description="Save your XP, badges, attempts and opt-in analysis history"
      footer={
        <>
          Already have an account? <Link to="/login" className="link font-medium">Log in</Link>
        </>
      }
    >
      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        {error && <Alert tone="danger">{error}</Alert>}
        <Field label="Full name" id="reg-name" error={fields.full_name}>
          <input
            id="reg-name"
            className="field"
            autoComplete="name"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            aria-invalid={Boolean(fields.full_name)}
            required
          />
        </Field>
        <Field label="Email" id="reg-email" error={fields.email}>
          <input
            id="reg-email"
            type="email"
            className="field"
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            aria-invalid={Boolean(fields.email)}
            required
          />
        </Field>
        <PasswordField
          id="reg-password"
          value={password}
          onChange={setPassword}
          error={fields.password}
          autoComplete="new-password"
          showStrength
        />
        <div>
          <p className="label">Profile glyph</p>
          <div className="grid grid-cols-6 gap-2">
            {AVATAR_OPTIONS.map((opt) => (
              <button
                key={opt.key}
                type="button"
                onClick={() => setAvatarKey(opt.key)}
                aria-label={`Select ${opt.label} glyph`}
                aria-pressed={avatarKey === opt.key}
                className={`flex items-center justify-center rounded-[2px] border p-1 transition-colors ${
                  avatarKey === opt.key ? 'border-accent bg-accent-soft' : 'border-line bg-rail hover:border-line-strong'
                }`}
              >
                <AvatarGlyph avatarKey={opt.key} initials="ID" size={28} />
              </button>
            ))}
          </div>
        </div>
        <button type="submit" disabled={submitting} className="btn btn-primary mt-2 w-full">
          {submitting ? 'Creating account' : 'Create account'}
        </button>
      </form>
    </AuthShell>
  )
}

export function ResetPasswordPage() {
  const [step, setStep] = useState<'request' | 'confirm' | 'done'>('request')
  const [email, setEmail] = useState('')
  const [token, setToken] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  async function handleRequest(event: FormEvent) {
    event.preventDefault()
    setError('')
    setMessage('')
    if (!email.trim()) {
      setError('Enter your registered email.')
      return
    }
    setSubmitting(true)
    try {
      const res = await api<{ message: string; expires_in_minutes: number; dev_reset_token?: string | null }>(
        '/auth/password-reset/request',
        { method: 'POST', body: JSON.stringify({ email: email.trim() }) },
      )
      setMessage(res.message)
      if (res.dev_reset_token) {
        setToken(res.dev_reset_token)
      }
      setStep('confirm')
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  async function handleConfirm(event: FormEvent) {
    event.preventDefault()
    setError('')
    if (token.trim().length < 16) {
      setError('Enter the reset token issued for your account.')
      return
    }
    if (newPassword.length < 8) {
      setError('Use at least 8 characters for your new password.')
      return
    }
    setSubmitting(true)
    try {
      await api('/auth/password-reset/confirm', {
        method: 'POST',
        body: JSON.stringify({ token: token.trim(), new_password: newPassword }),
      })
      setStep('done')
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  if (step === 'done') {
    return (
      <AuthShell
        code="auth/reset"
        title="Password updated"
        description="Your existing sessions have been cleared for security"
        footer={<Link to="/login" className="btn btn-primary w-full">Return to log in</Link>}
      >
        <Alert tone="success">Sign in with your new password.</Alert>
      </AuthShell>
    )
  }

  return (
    <AuthShell
      code="auth/reset"
      title="Reset password"
      description="Request a single-use reset token, then set a new Argon2id-hashed password"
      footer={<Link to="/login" className="link font-medium">Back to log in</Link>}
    >
      {step === 'request' ? (
        <form onSubmit={handleRequest} className="space-y-4" noValidate>
          {error && <Alert tone="danger">{error}</Alert>}
          <Field label="Registered email" id="reset-email">
            <input
              id="reset-email"
              type="email"
              className="field"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              autoComplete="email"
              required
            />
          </Field>
          <button type="submit" disabled={submitting} className="btn btn-primary w-full">
            {submitting ? 'Issuing token' : 'Request reset token'}
          </button>
        </form>
      ) : (
        <form onSubmit={handleConfirm} className="space-y-4" noValidate>
          {message && (
            <Alert tone="info" title="Token requested">
              {message}
              {token && (
                <p className="mt-1.5 font-mono text-[11px] text-accent-ink break-all">
                  Local dev token pre-filled (no SMTP configured in development).
                </p>
              )}
            </Alert>
          )}
          {error && <Alert tone="danger">{error}</Alert>}
          <Field label="Reset token" id="reset-token">
            <input
              id="reset-token"
              className="field font-mono text-xs"
              value={token}
              onChange={(e) => setToken(e.target.value)}
              required
            />
          </Field>
          <PasswordField
            label="New password"
            id="reset-new-password"
            value={newPassword}
            onChange={setNewPassword}
            autoComplete="new-password"
            showStrength
          />
          <button type="submit" disabled={submitting} className="btn btn-primary w-full">
            {submitting ? 'Updating password' : 'Update password'}
          </button>
        </form>
      )}
    </AuthShell>
  )
}

import { useState, type ReactNode } from 'react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import {
  Activity,
  BarChart3,
  BookOpen,
  ClipboardCheck,
  Cpu,
  Database,
  FileSearch,
  FileText,
  Layers,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  ShieldAlert,
  ShieldCheck,
  Sun,
  Trophy,
  Users,
  X,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'
import { AvatarGlyph, BrandMark, LoadingState } from './UI'

const learnerLinks = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/scenarios', label: 'Simulations', icon: Layers },
  { to: '/analyser', label: 'Threat analyser', icon: FileSearch },
  { to: '/detection', label: 'Detection lab', icon: Activity },
  { to: '/assessments', label: 'Assessments', icon: ClipboardCheck },
  { to: '/deepfake', label: 'Deepfake lab', icon: ShieldAlert },
  { to: '/modules', label: 'Security modules', icon: BookOpen },
  { to: '/leaderboard', label: 'Leaderboard', icon: Trophy },
  { to: '/learn', label: 'Field guides', icon: BookOpen },
]

const adminLinks = [
  { to: '/admin', label: 'Overview', icon: ShieldCheck, end: true },
  { to: '/admin/scenarios', label: 'Scenarios', icon: Layers, end: false },
  { to: '/admin/analytics', label: 'Analytics', icon: BarChart3, end: false },
  { to: '/admin/users', label: 'Users', icon: Users, end: false },
  { to: '/admin/datasets', label: 'Datasets', icon: Database, end: false },
  { to: '/admin/models', label: 'ML models', icon: Cpu, end: false },
  { to: '/admin/threats', label: 'Threats', icon: ShieldAlert, end: false },
  { to: '/admin/audit-logs', label: 'Audit logs', icon: FileText, end: false },
]

function initials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean)
  if (parts.length === 0) return 'U'
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase()
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase()
}

function ThemeToggleButton({ compact = false }: { compact?: boolean }) {
  const { theme, toggleTheme } = useTheme()
  const isDark = theme === 'dark'
  const label = isDark ? 'Switch to light mode' : 'Switch to dark mode'

  if (compact) {
    return (
      <button
        type="button"
        onClick={toggleTheme}
        aria-label={label}
        title={label}
        className="inline-flex h-8 w-8 items-center justify-center rounded-control border border-line-strong bg-surface text-ink transition-colors hover:border-muted hover:bg-raised"
      >
        {isDark ? <Sun size={15} strokeWidth={1.5} aria-hidden="true" /> : <Moon size={15} strokeWidth={1.5} aria-hidden="true" />}
      </button>
    )
  }

  return (
    <button
      type="button"
      onClick={toggleTheme}
      aria-label={label}
      className="nav-item w-full text-secondary hover:text-ink"
    >
      {isDark ? (
        <Sun size={16} strokeWidth={1.5} className="shrink-0 text-muted" aria-hidden="true" />
      ) : (
        <Moon size={16} strokeWidth={1.5} className="shrink-0 text-muted" aria-hidden="true" />
      )}
      <span>{isDark ? 'Light mode' : 'Dark mode'}</span>
    </button>
  )
}

export function Layout() {
  const { user, loading, logout } = useAuth()
  const [menuOpen, setMenuOpen] = useState(false)
  const navigate = useNavigate()
  const location = useLocation()

  const isPublicChrome =
    location.pathname === '/' ||
    location.pathname === '/login' ||
    location.pathname === '/register' ||
    location.pathname === '/reset-password' ||
    (!user && (location.pathname.startsWith('/learn') || location.pathname.startsWith('/deepfake')))

  const useSidebar = Boolean(user) && !isPublicChrome

  const topLinks = user
    ? [
        { to: '/dashboard', label: 'Dashboard' },
        { to: '/scenarios', label: 'Simulations' },
        { to: '/analyser', label: 'Analyser' },
        { to: '/detection', label: 'Detection' },
        { to: '/assessments', label: 'Assessments' },
        { to: '/deepfake', label: 'Deepfake' },
        { to: '/modules', label: 'Modules' },
        { to: '/learn', label: 'Guides' },
        ...(user.role === 'admin' ? [{ to: '/admin', label: 'Admin' }] : []),
      ]
    : [
        { to: '/deepfake', label: 'Deepfake lab' },
        { to: '/learn', label: 'Guides' },
      ]

  async function handleLogout() {
    await logout()
    setMenuOpen(false)
    navigate('/')
  }

  if (useSidebar && user) {
    return (
      <div className="flex min-h-screen bg-canvas">
        <a className="skip-link" href="#main">Skip to main content</a>

        <aside
          aria-label="Sidebar"
          className="sticky top-0 hidden h-screen w-[248px] shrink-0 flex-col border-r border-line bg-rail md:flex"
        >
          <div className="flex h-16 items-center justify-between border-b border-line px-4">
            <Link to="/" className="flex items-center gap-2.5 px-2 text-[15px] font-medium tracking-[-0.01em] text-ink">
              <BrandMark size={22} />
              <span>Cordon</span>
            </Link>
            <span className="font-mono text-[11px] text-muted">G12</span>
          </div>

          <nav aria-label="Main navigation" className="flex-1 overflow-y-auto px-3 py-4">
            <p className="px-3 pb-2 text-[12px] text-muted">Operations</p>
            <div className="space-y-0.5">
              {learnerLinks.map((link) => {
                const Icon = link.icon
                return (
                  <NavLink
                    key={link.to}
                    to={link.to}
                    className={({ isActive }) => `nav-item ${isActive ? 'nav-item-active' : ''}`}
                  >
                    <Icon size={16} strokeWidth={1.5} className="shrink-0 text-muted" aria-hidden="true" />
                    <span className="truncate">{link.label}</span>
                  </NavLink>
                )
              })}
            </div>

            {user.role === 'admin' && (
              <div className="mt-6">
                <p className="px-3 pb-2 text-[12px] text-muted">Administration</p>
                <div className="space-y-0.5">
                  {adminLinks.map((link) => {
                    const Icon = link.icon
                    return (
                      <NavLink
                        key={link.to}
                        to={link.to}
                        end={link.end}
                        className={({ isActive }) => `nav-item ${isActive ? 'nav-item-active' : ''}`}
                      >
                        <Icon size={16} strokeWidth={1.5} className="shrink-0 text-muted" aria-hidden="true" />
                        <span className="truncate">{link.label}</span>
                      </NavLink>
                    )
                  })}
                </div>
              </div>
            )}
          </nav>

          <div className="border-t border-line p-3">
            <Link
              to="/profile"
              className="flex items-center gap-2.5 rounded-control px-2 py-2 transition-colors hover:bg-ghost-hover"
            >
              <AvatarGlyph avatarKey={user.avatar_key} initials={initials(user.full_name)} size={30} />
              <div className="min-w-0 flex-1">
                <p className="truncate text-[13px] font-medium text-ink">{user.full_name}</p>
                <p className="truncate font-mono text-[11px] text-muted tabular-nums">
                  Lvl {user.level ?? 1} · {user.xp ?? 0} XP
                </p>
              </div>
            </Link>
            <div className="mt-1 space-y-0.5">
              <ThemeToggleButton />
              <button
                type="button"
                onClick={handleLogout}
                className="nav-item w-full text-muted hover:text-ink"
              >
                <LogOut size={16} strokeWidth={1.5} className="shrink-0" aria-hidden="true" />
                <span>Sign out</span>
              </button>
            </div>
          </div>
        </aside>

        <div className="flex min-w-0 flex-1 flex-col">
          <header className="sticky top-0 z-40 flex h-14 items-center justify-between border-b border-line bg-rail px-4 md:hidden">
            <Link to="/" className="flex items-center gap-2.5 text-[15px] font-medium text-ink" onClick={() => setMenuOpen(false)}>
              <BrandMark size={20} />
              <span>Cordon</span>
            </Link>
            <div className="flex items-center gap-2">
              <ThemeToggleButton compact />
              <button
                type="button"
                className="inline-flex h-10 w-10 items-center justify-center rounded-control border border-line bg-surface text-ink"
                aria-expanded={menuOpen}
                aria-controls="mobile-nav"
                aria-label={menuOpen ? 'Close menu' : 'Open menu'}
                onClick={() => setMenuOpen((v) => !v)}
              >
                {menuOpen ? <X size={18} strokeWidth={1.5} /> : <Menu size={18} strokeWidth={1.5} />}
              </button>
            </div>
          </header>

          {menuOpen && (
            <nav id="mobile-nav" aria-label="Mobile navigation" className="border-b border-line bg-rail px-4 py-4 md:hidden">
              <p className="px-3 pb-2 text-xs text-muted">Operations</p>
              <div className="space-y-0.5">
                {learnerLinks.map((link) => {
                  const Icon = link.icon
                  return (
                    <NavLink
                      key={link.to}
                      to={link.to}
                      onClick={() => setMenuOpen(false)}
                      className={({ isActive }) => `nav-item h-10 ${isActive ? 'nav-item-active' : ''}`}
                    >
                      <Icon size={16} strokeWidth={1.5} className="shrink-0 text-muted" aria-hidden="true" />
                      <span>{link.label}</span>
                    </NavLink>
                  )
                })}
              </div>
              {user.role === 'admin' && (
                <div className="mt-4">
                  <p className="px-3 pb-2 text-xs text-muted">Administration</p>
                  <div className="space-y-0.5">
                    {adminLinks.map((link) => {
                      const Icon = link.icon
                      return (
                        <NavLink
                          key={link.to}
                          to={link.to}
                          end={link.end}
                          onClick={() => setMenuOpen(false)}
                          className={({ isActive }) => `nav-item h-10 ${isActive ? 'nav-item-active' : ''}`}
                        >
                          <Icon size={16} strokeWidth={1.5} className="shrink-0 text-muted" aria-hidden="true" />
                          <span>{link.label}</span>
                        </NavLink>
                      )
                    })}
                  </div>
                </div>
              )}
              <div className="mt-4 border-t border-line pt-4">
                <Link
                  to="/profile"
                  onClick={() => setMenuOpen(false)}
                  className="nav-item h-10 text-secondary"
                >
                  {user.full_name} ({user.role})
                </Link>
                <button type="button" onClick={handleLogout} className="btn btn-secondary mt-2 w-full">
                  <LogOut size={16} strokeWidth={1.5} aria-hidden="true" />
                  Sign out
                </button>
              </div>
            </nav>
          )}

          <main id="main" className="flex-1">
            <Outlet />
          </main>

          <footer className="border-t border-line bg-canvas">
            <div className="app-shell flex flex-col gap-2 py-5 text-xs text-muted sm:flex-row sm:items-center sm:justify-between">
              <p>Cordon · Group G12 (A.Y. 2026–27) · Fictional scenarios and reserved example domains only</p>
              <Link to="/learn" className="transition-colors hover:text-ink">Field guides</Link>
            </div>
          </footer>
        </div>
      </div>
    )
  }

  return (
    <div className="flex min-h-screen flex-col bg-canvas">
      <a className="skip-link" href="#main">Skip to main content</a>
      <header className="sticky top-0 z-40 border-b border-line bg-canvas">
        <div className="shell flex h-16 items-center justify-between gap-6">
          <div className="flex items-center gap-5">
            <Link
              to="/"
              className="flex items-center gap-2.5 text-[15px] font-medium tracking-[-0.01em] text-ink"
              onClick={() => setMenuOpen(false)}
            >
              <BrandMark size={22} />
              <span>Cordon</span>
            </Link>

            <span className="hidden h-4 w-px bg-line md:block" aria-hidden="true" />

            <nav aria-label="Main navigation" className="hidden items-center gap-1 md:flex">
              {topLinks.map((link) => (
                <NavLink
                  key={link.to}
                  to={link.to}
                  className={({ isActive }) =>
                    `rounded-control px-3 py-1.5 text-[13px] font-medium transition-colors ${
                      isActive ? 'bg-raised text-ink' : 'text-secondary hover:text-ink'
                    }`
                  }
                >
                  {link.label}
                </NavLink>
              ))}
            </nav>
          </div>

          <div className="hidden items-center gap-2.5 md:flex">
            <ThemeToggleButton compact />
            {loading ? (
              <span className="px-2 font-mono text-xs text-muted">Checking session</span>
            ) : user ? (
              <>
                <Link to="/profile" className="px-2 py-1 text-[13px] text-secondary transition-colors hover:text-ink">
                  {user.full_name}
                </Link>
                <button type="button" onClick={handleLogout} className="btn btn-secondary btn-sm">
                  <LogOut size={14} strokeWidth={1.5} aria-hidden="true" />
                  Sign out
                </button>
              </>
            ) : (
              <>
                <Link to="/login" className="px-2 py-1 text-[13px] font-medium text-secondary transition-colors hover:text-ink">
                  Log in
                </Link>
                <Link to="/register" className="btn btn-secondary btn-sm">
                  Start training
                </Link>
              </>
            )}
          </div>

          <div className="flex items-center gap-2 md:hidden">
            <ThemeToggleButton compact />
            <button
              type="button"
              className="inline-flex h-10 w-10 items-center justify-center rounded-control border border-line bg-surface text-ink"
              aria-expanded={menuOpen}
              aria-controls="mobile-nav"
              aria-label={menuOpen ? 'Close menu' : 'Open menu'}
              onClick={() => setMenuOpen((v) => !v)}
            >
              {menuOpen ? <X size={18} strokeWidth={1.5} /> : <Menu size={18} strokeWidth={1.5} />}
            </button>
          </div>
        </div>

        {menuOpen && (
          <nav id="mobile-nav" aria-label="Mobile navigation" className="border-t border-line bg-rail md:hidden">
            <div className="shell flex flex-col gap-1 py-4">
              {topLinks.map((link) => (
                <NavLink
                  key={link.to}
                  to={link.to}
                  onClick={() => setMenuOpen(false)}
                  className={({ isActive }) => `nav-item h-10 ${isActive ? 'nav-item-active' : ''}`}
                >
                  {link.label}
                </NavLink>
              ))}
              <div className="mt-3 border-t border-line pt-3">
                {user ? (
                  <>
                    <Link to="/profile" onClick={() => setMenuOpen(false)} className="nav-item h-10 text-secondary">
                      {user.full_name} ({user.role})
                    </Link>
                    <button type="button" onClick={handleLogout} className="btn btn-secondary mt-2 w-full">
                      <LogOut size={16} strokeWidth={1.5} aria-hidden="true" />
                      Sign out
                    </button>
                  </>
                ) : (
                  <div className="flex flex-col gap-2">
                    <Link to="/login" onClick={() => setMenuOpen(false)} className="btn btn-secondary">Log in</Link>
                    <Link to="/register" onClick={() => setMenuOpen(false)} className="btn btn-primary">Start training</Link>
                  </div>
                )}
              </div>
            </div>
          </nav>
        )}
      </header>

      <main id="main" className="flex-1">
        <Outlet />
      </main>

      <footer className="border-t border-line bg-rail">
        <div className="shell grid gap-8 py-12 text-xs text-muted md:grid-cols-[1.4fr_0.8fr_0.8fr]">
          <div>
            <div className="flex items-center gap-2 text-[14px] font-medium text-ink">
              <BrandMark size={18} />
              <span>Cordon</span>
            </div>
            <p className="mt-3 max-w-[46ch] leading-relaxed text-secondary">
              Social-engineering awareness simulator and local ML threat analyser. Built by Group G12 for
              the AI/ML and Cybersecurity internship project, A.Y. 2026–27.
            </p>
            <p className="mt-3 font-mono text-[11px] text-muted">
              Educational simulator only · Fictional entities · Zero live phishing delivery
            </p>
          </div>
          <div>
            <p className="mb-3 font-medium text-ink">Platform</p>
            <ul className="space-y-2">
              <li><Link to="/register" className="transition-colors hover:text-ink">Create account</Link></li>
              <li><Link to="/scenarios" className="transition-colors hover:text-ink">Simulation centre</Link></li>
              <li><Link to="/analyser" className="transition-colors hover:text-ink">Threat analyser</Link></li>
              <li><Link to="/deepfake" className="transition-colors hover:text-ink">Deepfake awareness</Link></li>
            </ul>
          </div>
          <div>
            <p className="mb-3 font-medium text-ink">Resources</p>
            <ul className="space-y-2">
              <li><Link to="/learn" className="transition-colors hover:text-ink">Field guides</Link></li>
              <li><Link to="/leaderboard" className="transition-colors hover:text-ink">Leaderboard</Link></li>
              <li><Link to="/dashboard" className="transition-colors hover:text-ink">Dashboard</Link></li>
            </ul>
          </div>
        </div>
      </footer>
    </div>
  )
}

export function RequireAuth({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth()
  if (loading) return <div className="shell"><LoadingState label="Checking your session" /></div>
  if (!user) {
    return (
      <div className="shell py-16">
        <div className="panel reticle max-w-[480px] p-8">
          <p className="font-mono text-[11px] text-accent-ink">AUTH-401</p>
          <h1 className="mt-2 text-2xl font-medium">Sign in to continue</h1>
          <p className="mt-2 text-[14px] text-secondary">
            Your progress, XP, badges and analysis history are private to your account.
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link to="/login" className="btn btn-primary">Log in</Link>
            <Link to="/register" className="btn btn-secondary">Create an account</Link>
          </div>
        </div>
      </div>
    )
  }
  return <>{children}</>
}

export function RequireAdmin({ children }: { children: ReactNode }) {
  return (
    <RequireAuth>
      <AdminGate>{children}</AdminGate>
    </RequireAuth>
  )
}

function AdminGate({ children }: { children: ReactNode }) {
  const { user } = useAuth()
  if (user?.role !== 'admin') {
    return (
      <div className="app-shell">
        <div className="panel reticle max-w-[480px] p-8">
          <p className="font-mono text-[11px] text-negative-ink">RBAC-403</p>
          <h1 className="mt-2 text-2xl font-medium">Administrator access required</h1>
          <p className="mt-2 text-[14px] text-secondary">
            Only administrator accounts can open this area.
          </p>
          <Link to="/dashboard" className="btn btn-secondary mt-6">Back to dashboard</Link>
        </div>
      </div>
    )
  }
  return <>{children}</>
}

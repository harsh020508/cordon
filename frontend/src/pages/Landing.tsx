import { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  CheckCircle2,
  MailWarning,
  MessageSquareWarning,
  PhoneCall,
  QrCode,
  ShieldAlert,
  UserX,
  Users,
  XCircle,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { StatusDot, categoryLabel } from '../components/UI'

interface ShowcaseCase {
  id: string
  ref: string
  category: string
  difficulty: string
  title: string
  channel: string
  fromPrefix: string
  fromHighlight: string
  subject: string
  body: string
  prompt: string
  options: { key: 'A' | 'B'; text: string; isCorrect: boolean }[]
  evidence: { label: string; detail: string }[]
}

const showcaseCases: ShowcaseCase[] = [
  {
    id: 'bank-change',
    ref: 'CASE-04',
    category: 'Impersonation',
    difficulty: 'Medium',
    title: "The Vendor's Bank Change",
    channel: 'Email',
    fromPrefix: 'billing@',
    fromHighlight: 'cedarwood-invoices.example.net',
    subject: 'Urgent bank detail update for invoice 8821',
    body: "Our bank account has changed effective immediately. Please send this week's payment to the new account and do not call your account manager until Friday.",
    prompt: 'What should you do before changing payment details?',
    options: [
      { key: 'A', text: 'Call the vendor on the number already in your records', isCorrect: true },
      { key: 'B', text: 'Update the bank details and send today’s payment', isCorrect: false },
    ],
    evidence: [
      { label: 'Payment redirection', detail: 'Changed bank details always need verification over an independent channel.' },
      { label: 'Blocked contact', detail: 'Telling you not to call your account manager removes your normal safeguard.' },
    ],
  },
  {
    id: 'vishing-bank',
    ref: 'CASE-17',
    category: 'Vishing',
    difficulty: 'Easy',
    title: 'The Fake Bank Fraud Desk Call',
    channel: 'Voice call',
    fromPrefix: 'Caller ID · ',
    fromHighlight: 'Cedar Credit Fraud (spoofable)',
    subject: 'Card block cancellation code requested',
    body: 'I can stop the 840 payment right now, but our system just texted a 6-digit cancellation code to your phone. Read it back and stay on the line.',
    prompt: 'What should you do on this call?',
    options: [
      { key: 'A', text: 'Hang up and call the number printed on the back of your card', isCorrect: true },
      { key: 'B', text: 'Read out the 6-digit code quickly so the payment is blocked', isCorrect: false },
    ],
    evidence: [
      { label: 'OTP interception', detail: 'Fraud desks never ask you to read back a one-time SMS code.' },
      { label: 'Keep-on-line pressure', detail: 'Asking you not to hang up prevents independent verification.' },
    ],
  },
  {
    id: 'qr-sticker',
    ref: 'CASE-23',
    category: 'QR-code scams',
    difficulty: 'Easy',
    title: 'The Cafe Menu Payment Sticker',
    channel: 'QR exhibit',
    fromPrefix: 'Preview · ',
    fromHighlight: 'pay-harborcafe-orders.example.net',
    subject: 'Sticker overlay pasted on laminated table card',
    body: 'Enter card number and CVV — contactless terminal temporarily offline. Please complete payment directly from this QR form.',
    prompt: 'What is the safest way to pay?',
    options: [
      { key: 'A', text: 'Close the preview, alert staff and pay at the counter terminal', isCorrect: true },
      { key: 'B', text: 'Enter card details because the page mentions your table number', isCorrect: false },
    ],
    evidence: [
      { label: 'Tampered placard', detail: 'Misaligned stickers over genuine QR codes redirect victims to fake forms.' },
      { label: 'Terminal-offline lure', detail: 'Forcing raw card entry removes chip and contactless protection.' },
    ],
  },
]

const attackVectors = [
  {
    key: 'phishing',
    code: 'VEC-01',
    icon: MailWarning,
    count: '5 scenarios',
    text: 'Lookalike payroll, invoice, IT alert and executive emails built around urgency and domain spoofing.',
  },
  {
    key: 'smishing',
    code: 'VEC-02',
    icon: MessageSquareWarning,
    count: '5 scenarios',
    text: 'Short delivery fees, bank fraud texts, collect-request refund traps and SIM-swap OTP pretexts.',
  },
  {
    key: 'vishing',
    code: 'VEC-03',
    icon: PhoneCall,
    count: '5 scenarios',
    text: 'Scripted phone dialogues covering bank fraud desks, remote support scams and MFA push fatigue, with optional browser text-to-speech.',
  },
  {
    key: 'impersonation',
    code: 'VEC-04',
    icon: UserX,
    count: '5 scenarios',
    text: 'Fake HR policy notices, recruiter cheque scams, helpdesk chats and supplier bank-change pretexts.',
  },
  {
    key: 'suspicious_link',
    code: 'VEC-05',
    icon: QrCode,
    count: '5 scenarios',
    text: 'Noticeboard QR traps, cafe payment stickers, parking meter decals and deceptive subdomain URLs.',
  },
  {
    key: 'social_media',
    code: 'VEC-06',
    icon: Users,
    count: '5 scenarios',
    text: 'Giveaway DMs, cloned friend profiles, guaranteed-return crypto pitches and task-based job scams.',
  },
]

const demoTelemetryRows = [
  { code: 'SIG-104', vector: 'Phishing email', cue: 'Lookalike domain', risk: 86, tier: 'High' },
  { code: 'SIG-109', vector: 'Vishing call', cue: 'OTP request', risk: 79, tier: 'High' },
  { code: 'SIG-112', vector: 'QR sticker', cue: 'Card-entry form', risk: 64, tier: 'Medium' },
  { code: 'SIG-118', vector: 'Social DM', cue: 'Advance shipping fee', risk: 72, tier: 'High' },
]

function TacticalRadarMonitor() {
  const [selectedIdx, setSelectedIdx] = useState(0)
  const active = demoTelemetryRows[selectedIdx]

  return (
    <div className="panel reticle overflow-hidden">
      <div className="flex items-center justify-between border-b border-line bg-rail px-4 py-2.5">
        <div className="flex items-center gap-2 font-mono text-[11px] text-secondary">
          <StatusDot tone="accent" />
          <span>Threat monitor</span>
        </div>
        <span className="tag tag-warning">Demonstration data</span>
      </div>

      <div className="grid gap-0 sm:grid-cols-[240px_1fr]">
        <div className="flex flex-col items-center justify-center border-b border-line bg-rail p-5 sm:border-b-0 sm:border-r">
          <svg viewBox="0 0 240 240" className="h-[208px] w-[208px]" aria-label="Decorative demonstration radar visual">
            <circle cx="120" cy="120" r="96" fill="none" stroke="var(--line-strong)" strokeWidth="1" />
            <circle cx="120" cy="120" r="64" fill="none" stroke="var(--line)" strokeWidth="1" strokeDasharray="3 3" />
            <circle cx="120" cy="120" r="32" fill="none" stroke="var(--line)" strokeWidth="1" />
            <line x1="120" y1="16" x2="120" y2="224" stroke="var(--line)" strokeWidth="1" />
            <line x1="16" y1="120" x2="224" y2="120" stroke="var(--line)" strokeWidth="1" />
            <g className="radar-sweep">
              <path d="M120 120 L120 24 A96 96 0 0 1 198 64 Z" fill="var(--accent-soft)" />
              <line x1="120" y1="120" x2="120" y2="24" stroke="var(--accent)" strokeWidth="1.25" />
            </g>
            {/* Static demo blips corresponding to attack vectors */}
            <rect x="160" y="64" width="6" height="6" fill={selectedIdx === 0 ? 'var(--accent)' : 'var(--ink-muted)'} />
            <rect x="148" y="148" width="6" height="6" fill={selectedIdx === 1 ? 'var(--accent)' : 'var(--ink-muted)'} />
            <rect x="74" y="138" width="6" height="6" fill={selectedIdx === 2 ? 'var(--accent)' : 'var(--ink-muted)'} />
            <rect x="86" y="72" width="6" height="6" fill={selectedIdx === 3 ? 'var(--accent)' : 'var(--ink-muted)'} />
            <circle cx="120" cy="120" r="2.5" fill="var(--ink)" />
          </svg>
          <div className="mt-2 flex w-full items-center justify-between font-mono text-[11px] text-muted tabular-nums">
            <span>6 vectors</span>
            <span>30 scenarios</span>
          </div>
        </div>

        <div className="flex flex-col justify-between p-5">
          <div>
            <p className="font-mono text-[11px] text-muted">Sample signal feed (click row to inspect)</p>
            <div className="mt-3 divide-y divide-line border-y border-line">
              {demoTelemetryRows.map((row, idx) => {
                const isSelected = idx === selectedIdx
                return (
                  <button
                    key={row.code}
                    type="button"
                    onClick={() => setSelectedIdx(idx)}
                    className={`flex w-full items-center justify-between gap-3 px-2 py-2.5 text-left transition-colors ${
                      isSelected ? 'bg-accent-soft text-ink' : 'text-secondary hover:bg-ghost-hover hover:text-ink'
                    }`}
                  >
                    <div className="min-w-0">
                      <span className={`font-mono text-[11px] ${isSelected ? 'text-accent-ink' : 'text-muted'}`}>{row.code}</span>
                      <span className="ml-2 text-[13px]">{row.vector}</span>
                    </div>
                    <span className="shrink-0 font-mono text-[11px] tabular-nums text-muted">
                      {row.risk}/100
                    </span>
                  </button>
                )
              })}
            </div>
          </div>

          <div className="mt-4 grid grid-cols-[1.4fr_0.9fr_0.7fr] gap-3 border-t border-line pt-4">
            <div>
              <p className="text-[11px] text-muted">Primary cue</p>
              <p className="mt-1 text-[12px] font-medium text-ink">{active.cue}</p>
            </div>
            <div>
              <p className="text-[11px] text-muted">Demo risk</p>
              <p className="mt-1 font-mono text-[14px] font-medium tabular-nums text-accent-ink">
                {active.risk}/100
              </p>
            </div>
            <div>
              <p className="text-[11px] text-muted">Tier</p>
              <p className={`mt-1 font-mono text-[12px] ${active.tier === 'High' ? 'text-negative-ink' : 'text-warn-ink'}`}>
                {active.tier}
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export function Landing() {
  const { user } = useAuth()
  const startTo = user ? '/scenarios' : '/register'

  const [activeCaseId, setActiveCaseId] = useState(showcaseCases[0].id)
  const [selectedOption, setSelectedOption] = useState<'A' | 'B' | null>(null)

  const activeCase = showcaseCases.find((c) => c.id === activeCaseId) ?? showcaseCases[0]
  const chosen = selectedOption ? activeCase.options.find((o) => o.key === selectedOption) : null

  return (
    <div className="bg-canvas text-ink">
      {/* Hero section */}
      <section className="tactical-grid border-b border-line">
        <div className="shell grid min-h-[580px] items-center gap-12 py-16 lg:grid-cols-[0.95fr_1.05fr] lg:gap-14 lg:py-20">
          <div className="enter-subtle max-w-[560px]">
            <p className="font-mono text-[12px] text-muted">
              Group G12 · A.Y. 2026–27 · Social-engineering trainer
            </p>
            <h1 className="mt-4 text-[40px] font-medium leading-[1.03] tracking-[-0.032em] text-ink sm:text-[52px] lg:text-[58px]">
              Human is the new attack surface.
            </h1>
            <p className="mt-5 max-w-[46ch] text-[16px] leading-[1.6] text-secondary sm:text-[18px]">
              Think before you trust. Learn before you click. Practise spotting phishing, vishing, QR traps and impersonation with trained ML classifiers.
            </p>
            <div className="mt-8 flex flex-col gap-3 sm:flex-row sm:items-center">
              <Link to={startTo} className="btn btn-primary btn-lg w-full sm:w-auto">
                Start training
                <ArrowRight size={16} strokeWidth={1.5} aria-hidden="true" />
              </Link>
              <a href="#simulations" className="btn btn-secondary btn-lg w-full sm:w-auto">
                Explore simulations
              </a>
            </div>
            <p className="mt-6 font-mono text-[11px] text-muted">
              Fictional scenarios only · Reserved example domains · Zero live phishing delivery
            </p>
          </div>

          <div className="enter-subtle">
            <TacticalRadarMonitor />
          </div>
        </div>
      </section>

      {/* Interactive scenario exhibit */}
      <section id="simulations" className="border-b border-line py-16 sm:py-20">
        <div className="shell">
          <div className="mb-8 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <p className="font-mono text-[11px] text-muted">Interactive exhibit</p>
              <h2 className="mt-1.5 text-[28px] font-medium sm:text-[32px]">Inspect a live scenario before registering</h2>
            </div>
            <span className="font-mono text-[11px] text-muted">30 full scenarios inside the trainer</span>
          </div>

          <div className="panel-elevated reticle overflow-hidden">
            <div className="flex items-center justify-between border-b border-line bg-rail px-5 py-3">
              <div className="flex items-center gap-3">
                <span className="font-mono text-xs text-ink">{activeCase.ref}</span>
                <span className="h-3 w-px bg-line-strong" aria-hidden="true" />
                <span className="text-xs text-secondary">{activeCase.category}</span>
              </div>
              <span className="inline-flex items-center gap-1.5 font-mono text-xs text-secondary">
                <StatusDot tone="warn" />
                {activeCase.difficulty}
              </span>
            </div>

            <div className="grid lg:grid-cols-[248px_1fr]">
              <aside className="border-b border-line bg-rail p-3 lg:border-b-0 lg:border-r">
                <p className="px-2.5 pb-2 pt-1 font-mono text-[11px] text-muted">Sample queue</p>
                <div className="flex flex-col gap-1" role="tablist" aria-label="Sample scenarios">
                  {showcaseCases.map((item) => {
                    const active = item.id === activeCase.id
                    return (
                      <button
                        key={item.id}
                        type="button"
                        role="tab"
                        aria-selected={active}
                        onClick={() => { setActiveCaseId(item.id); setSelectedOption(null) }}
                        className={`flex w-full flex-col items-start rounded-control px-3 py-2.5 text-left transition-colors ${
                          active
                            ? 'bg-raised text-ink shadow-[var(--active-nav-shadow)]'
                            : 'text-secondary hover:bg-ghost-hover hover:text-ink'
                        }`}
                      >
                        <span className="font-mono text-[11px] text-muted">{item.ref} · {item.channel}</span>
                        <span className="mt-0.5 text-[13px] font-medium">{item.title}</span>
                      </button>
                    )
                  })}
                </div>
              </aside>

              <div className="grid gap-6 p-5 sm:p-6 xl:grid-cols-[1.2fr_0.8fr] xl:gap-8">
                <div className="min-w-0">
                  <h3 className="text-[16px] font-medium text-ink">{activeCase.title}</h3>
                  <div className="mt-3 overflow-hidden rounded-control border border-line bg-rail">
                    <dl className="divide-y divide-line font-mono text-xs">
                      <div className="flex gap-4 px-4 py-2">
                        <dt className="w-16 shrink-0 text-muted">Source</dt>
                        <dd className="min-w-0 break-all text-secondary">
                          {activeCase.fromPrefix}
                          <span className="border-b border-warn text-ink">{activeCase.fromHighlight}</span>
                        </dd>
                      </div>
                      <div className="flex gap-4 px-4 py-2">
                        <dt className="w-16 shrink-0 text-muted">Subject</dt>
                        <dd className="min-w-0 break-words text-ink">{activeCase.subject}</dd>
                      </div>
                    </dl>
                    <div className="border-t border-line px-4 py-4 font-mono text-[13px] leading-[1.65] text-secondary">
                      {activeCase.body}
                    </div>
                  </div>
                </div>

                <div className="flex flex-col justify-between">
                  <div>
                    <p className="text-[13px] font-medium text-ink">{activeCase.prompt}</p>
                    <div className="mt-3 space-y-2" role="group" aria-label="Try choosing an action">
                      {activeCase.options.map((opt) => {
                        const isPicked = selectedOption === opt.key
                        const toneClass = !isPicked
                          ? 'border-line bg-rail text-secondary hover:border-line-strong hover:text-ink'
                          : opt.isCorrect
                            ? 'border-positive-line bg-positive-soft text-ink'
                            : 'border-negative-line bg-negative-soft text-ink'
                        return (
                          <button
                            key={opt.key}
                            type="button"
                            onClick={() => setSelectedOption(opt.key)}
                            aria-pressed={isPicked}
                            className={`flex w-full items-start gap-3 rounded-control border px-3 py-2.5 text-left text-[13px] leading-relaxed transition-colors ${toneClass}`}
                          >
                            <span className="mt-0.5 inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-[2px] border border-line-strong bg-surface font-mono text-[11px] text-secondary">
                              {opt.key}
                            </span>
                            <span>{opt.text}</span>
                          </button>
                        )
                      })}
                    </div>
                  </div>

                  <div className="mt-5 border-t border-line pt-4">
                    <div className="flex items-center justify-between gap-3">
                      <p className="inline-flex items-center gap-1.5 text-xs font-medium text-ink">
                        {chosen ? (
                          chosen.isCorrect ? (
                            <>
                              <CheckCircle2 size={14} strokeWidth={1.5} className="text-positive" aria-hidden="true" />
                              <span className="text-positive-ink">Correct decision</span>
                            </>
                          ) : (
                            <>
                              <XCircle size={14} strokeWidth={1.5} className="text-negative" aria-hidden="true" />
                              <span className="text-negative-ink">Unsafe decision</span>
                            </>
                          )
                        ) : (
                          <span>Evidence revealed after submitting</span>
                        )}
                      </p>
                      {chosen && (
                        <button type="button" onClick={() => setSelectedOption(null)} className="text-xs text-muted hover:text-ink">
                          Reset
                        </button>
                      )}
                    </div>
                    <ul className="mt-3 space-y-2 text-xs leading-relaxed text-secondary">
                      {activeCase.evidence.map((ev) => (
                        <li key={ev.label} className="border-l-2 border-warn pl-3">
                          <span className="font-medium text-ink">{ev.label}:</span> {ev.detail}
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* How it works */}
      <section className="border-b border-line py-16 sm:py-20">
        <div className="shell">
          <div className="grid gap-px overflow-hidden rounded-card border border-line bg-line md:grid-cols-3">
            {[
              { step: '01', title: 'Inspect the message', body: 'Read fictional emails, texts, voice transcripts, QR previews and social DMs inside a closed simulator with zero live links.' },
              { step: '02', title: 'Commit to one action', body: 'Choose how you would respond. Answer keys stay strictly on the server and retries never duplicate XP or inflate totals.' },
              { step: '03', title: 'Audit the warning signs', body: 'Review exact manipulation cues, unlock achievement badges and follow rule-based recommendations into your weakest category.' },
            ].map((item) => (
              <div key={item.step} className="bg-surface p-7">
                <p className="font-mono text-xs text-accent-ink">{item.step}</p>
                <h2 className="mt-3 text-[18px] font-medium text-ink">{item.title}</h2>
                <p className="mt-2.5 text-[14px] leading-relaxed text-secondary">{item.body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Six attack categories */}
      <section className="border-b border-line py-16 sm:py-20">
        <div className="shell">
          <div className="grid gap-10 lg:grid-cols-[0.65fr_1.35fr] lg:items-start">
            <div>
              <p className="font-mono text-[11px] text-muted">Attack categories</p>
              <h2 className="mt-1.5 text-[28px] font-medium sm:text-[32px]">Thirty original scenarios across six vectors</h2>
              <p className="mt-3 max-w-[36ch] text-[14px] leading-relaxed text-secondary">
                Five fictional drills per category spanning Easy, Medium and Hard difficulty tiers,
                plus a separate Audio Deepfake Lab for multilingual voice manipulation literacy.
              </p>
              <Link to="/deepfake" className="btn btn-secondary mt-6">
                <ShieldAlert size={15} strokeWidth={1.5} aria-hidden="true" />
                Open deepfake lab
              </Link>
            </div>

            <div className="divide-y divide-line border-y border-line">
              {attackVectors.map((vec) => {
                const Icon = vec.icon
                return (
                  <div key={vec.key} className="grid gap-3 py-5 sm:grid-cols-[200px_1fr_auto] sm:items-center sm:gap-6">
                    <div className="flex items-center gap-3">
                      <Icon size={16} strokeWidth={1.5} className="shrink-0 text-muted" aria-hidden="true" />
                      <div>
                        <p className="text-[14px] font-medium text-ink">{categoryLabel(vec.key)}</p>
                        <p className="font-mono text-[11px] text-muted">{vec.code}</p>
                      </div>
                    </div>
                    <p className="text-[13px] leading-relaxed text-secondary">{vec.text}</p>
                    <span className="font-mono text-[11px] text-muted tabular-nums">{vec.count}</span>
                  </div>
                )
              })}
            </div>
          </div>
        </div>
      </section>

      {/* Dual-model ML preview */}
      <section className="border-b border-line py-16 sm:py-20">
        <div className="shell grid gap-12 lg:grid-cols-[0.9fr_1.1fr] lg:items-center lg:gap-16">
          <div>
            <p className="font-mono text-[11px] text-muted">ML threat analyser</p>
            <h2 className="mt-1.5 text-[28px] font-medium sm:text-[32px]">Two trained classifiers, separate from rule checks</h2>
            <p className="mt-3 max-w-[44ch] text-[14px] leading-relaxed text-secondary">
              Paste suspicious emails or SMS text to inspect Logistic Regression and Random Forest
              scores side by side, plus inline suspicious-phrase highlights and grouped manipulation cues.
            </p>
            <p className="mt-3 max-w-[44ch] text-[14px] leading-relaxed text-secondary">
              Evaluated on a leakage-safe 80/20 split of 17,500 cleaned email records. Submitted text
              is never stored without explicit opt-in consent.
            </p>
            <Link to={user ? '/analyser' : '/register'} className="btn btn-secondary mt-7">
              Open threat analyser
            </Link>
          </div>

          <div className="panel-elevated reticle overflow-hidden">
            <div className="flex items-center justify-between border-b border-line bg-rail px-5 py-3 font-mono text-[11px] text-muted">
              <span>Held-out evaluation metrics (v2)</span>
              <span>3,500 test rows</span>
            </div>
            <div className="divide-y divide-line">
              {[
                { name: 'TF-IDF + Logistic Regression', acc: '98.60%', prec: '98.83%', rec: '97.39%', f1: '98.11%', bar: 98.6 },
                { name: 'TF-IDF + Random Forest', acc: '96.57%', prec: '96.84%', rec: '93.87%', f1: '95.33%', bar: 96.57 },
              ].map((m) => (
                <div key={m.name} className="p-5">
                  <div className="flex items-baseline justify-between gap-4">
                    <p className="text-[14px] font-medium text-ink">{m.name}</p>
                    <p className="font-mono text-[16px] font-medium tabular-nums text-accent-ink">{m.acc}</p>
                  </div>
                  <div className="mt-3 h-1.5 w-full overflow-hidden bg-raised">
                    <div className="h-full bg-accent" style={{ width: `${m.bar}%` }} />
                  </div>
                  <div className="mt-3 grid grid-cols-3 gap-4 font-mono text-[11px] text-muted tabular-nums">
                    <span>Precision: <span className="text-secondary">{m.prec}</span></span>
                    <span>Recall: <span className="text-secondary">{m.rec}</span></span>
                    <span>F1 score: <span className="text-secondary">{m.f1}</span></span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Why it matters + Project intro */}
      <section className="border-b border-line py-16 sm:py-20">
        <div className="shell grid gap-10 lg:grid-cols-2 lg:gap-14">
          <div className="panel p-7">
            <p className="font-mono text-[11px] text-muted">Why awareness matters</p>
            <h2 className="mt-2 text-[22px] font-medium text-ink">Technical firewalls cannot patch human urgency</h2>
            <p className="mt-3 text-[14px] leading-relaxed text-secondary">
              Social engineering succeeds by compressing decision time with authority, fear, curiosity or
              secrecy. Practising recognition on realistic examples builds the reflex to pause and verify
              through an independent channel before sharing codes, credentials or payments.
            </p>
          </div>
          <div className="panel p-7">
            <p className="font-mono text-[11px] text-muted">Project overview</p>
            <h2 className="mt-2 text-[22px] font-medium text-ink">Group G12 internship build (A.Y. 2026–27)</h2>
            <p className="mt-3 text-[14px] leading-relaxed text-secondary">
              Cordon separates frontend UX, FastAPI + SQLAlchemy backend services, and scikit-learn NLP
              pipelines into modular layers. Passwords use Argon2id hashing, sessions use revocable HS256
              JWTs, and administrator analytics report aggregate database records only.
            </p>
          </div>
        </div>
      </section>

      {/* Final CTA */}
      <section className="py-16 sm:py-20">
        <div className="shell flex flex-col gap-6 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <h2 className="text-[28px] font-medium sm:text-[32px]">Ready to inspect your first case?</h2>
            <p className="mt-2 max-w-[44ch] text-[14px] text-secondary">
              Create a learner account to track XP, streaks, badges and category accuracy, or read the public guides first.
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <Link to="/learn" className="btn btn-secondary btn-lg">Read field guides</Link>
            <Link to={startTo} className="btn btn-primary btn-lg">
              {user ? 'Open simulations' : 'Create account'}
              <ArrowRight size={16} strokeWidth={1.5} aria-hidden="true" />
            </Link>
          </div>
        </div>
      </section>
    </div>
  )
}

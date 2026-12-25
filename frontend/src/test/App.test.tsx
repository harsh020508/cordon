import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import App, { queryClient } from '../App'

const learner = {
  id: 'user-1',
  full_name: 'Test Learner',
  email: 'learner@example.com',
  role: 'learner',
  is_active: true,
  created_at: '2026-12-24T10:00:00',
}
const admin = { ...learner, full_name: 'Test Admin', email: 'admin@example.com', role: 'admin' }

const scenario = {
  id: '11111111-1111-4111-8111-111111111111',
  title: 'The Payroll Freeze',
  slug: 'the-payroll-freeze',
  description: 'An email says payroll is frozen unless you confirm your bank details.',
  category: 'phishing',
  difficulty: 'beginner',
  fictional_context: 'You work at a fictional design firm.',
  message_content: 'URGENT: confirm your bank details at https://example.com/verify',
  decision_prompt: 'What is your safest next move?',
  status: 'published',
  completed: false,
  options: [
    { id: 'opt-a', option_key: 'A', option_text: 'Ignore the link and verify with HR.' },
    { id: 'opt-b', option_key: 'B', option_text: 'Click the link and confirm details.' },
  ],
}

const emptyDashboard = {
  completed: 0,
  correct: 0,
  total_points: 0,
  accuracy: null,
  by_category: [],
  recent_attempts: [],
  recommended_next: null,
  progress_over_time: [],
}

const populatedDashboard = {
  completed: 2,
  correct: 1,
  total_points: 100,
  accuracy: 50.0,
  by_category: [{ category: 'phishing', completed: 2, correct: 1, accuracy: 50.0 }],
  recent_attempts: [
    {
      id: 'attempt-1',
      scenario_id: scenario.id,
      scenario_title: scenario.title,
      category: 'phishing',
      difficulty: 'beginner',
      is_correct: true,
      score: 100,
      completed_at: '2026-12-24T10:00:00',
    },
  ],
  recommended_next: {
    scenario_id: scenario.id,
    title: scenario.title,
    category: 'phishing',
    difficulty: 'beginner',
    reason: 'Practise this category again.',
  },
  progress_over_time: [{ date: '2026-12-24', completed: 2, correct: 1 }],
}

function json(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
}

function mockApi(handler: (path: string, init: RequestInit) => Response | undefined) {
  vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL, init: RequestInit = {}) => {
    const url = typeof input === 'string' ? input : input.toString()
    const path = url.replace(/^https?:\/\/[^/]+/, '').replace(/^\/api\/v1/, '')
    return handler(path, init) ?? json({ error: { code: 'NOT_FOUND', message: `Unhandled ${path}` } }, 404)
  }))
}

function navigate(path: string) {
  window.history.pushState({}, '', path)
}

beforeEach(() => {
  queryClient.clear()
  sessionStorage.clear()
  vi.unstubAllGlobals()
  navigate('/')
})

describe('Cordon frontend', () => {
  it('renders the landing page headline and copy', async () => {
    mockApi(() => json({ error: { code: 'AUTH_REQUIRED', message: 'Sign in to continue.' } }, 401))
    render(<App />)
    expect(screen.getByRole('heading', { name: 'Human is the new attack surface.' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /Start training/ })).toHaveAttribute('href', '/register')
  })

  it('validates registration before calling the API', async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const path = input.toString().replace(/^https?:\/\/[^/]+/, '').replace(/^\/api\/v1/, '')
      return path === '/auth/me'
        ? json({ error: { code: 'AUTH_REQUIRED', message: 'Sign in to continue.' } }, 401)
        : json({}, 201)
    })
    vi.stubGlobal('fetch', fetchMock)
    navigate('/register')
    const user = userEvent.setup()
    render(<App />)
    await user.click(screen.getByRole('button', { name: 'Create account' }))
    expect(screen.getByText('Enter your full name.')).toBeInTheDocument()
    expect(fetchMock.mock.calls.filter(([url]) => String(url).includes('/auth/register'))).toHaveLength(0)
  })

  it('logs in and redirects to the dashboard', async () => {
    let signedIn = false
    mockApi((path) => {
      if (path === '/auth/login') {
        signedIn = true
        return json(learner)
      }
      if (path === '/auth/me') return signedIn ? json(learner) : json({ error: { code: 'AUTH_REQUIRED', message: 'Sign in to continue.' } }, 401)
      if (path === '/dashboard') return json(emptyDashboard)
      return undefined
    })
    navigate('/login')
    const user = userEvent.setup()
    render(<App />)
    await user.type(screen.getByLabelText('Email'), 'learner@example.com')
    await user.type(screen.getByLabelText('Password'), 'StrongPass123!')
    await user.click(screen.getByRole('button', { name: 'Log in' }))
    expect(await screen.findByRole('heading', { name: 'Your dashboard' })).toBeInTheDocument()
    expect(screen.getByText('No attempts yet')).toBeInTheDocument()
    expect(screen.getByText('—')).toBeInTheDocument()
  })

  it('protects learner routes until signed in', async () => {
    mockApi((path) => {
      if (path === '/auth/me') return json({ error: { code: 'AUTH_REQUIRED', message: 'Sign in to continue.' } }, 401)
      return undefined
    })
    navigate('/dashboard')
    render(<App />)
    expect(await screen.findByRole('heading', { name: 'Sign in to continue' })).toBeInTheDocument()
  })

  it('shows real dashboard values when attempts exist', async () => {
    mockApi((path) => {
      if (path === '/auth/me') return json(learner)
      if (path === '/dashboard') return json(populatedDashboard)
      return undefined
    })
    navigate('/dashboard')
    render(<App />)
    expect(await screen.findByText('50.0%')).toBeInTheDocument()
    expect(screen.getByText('Practise this category again.')).toBeInTheDocument()
    expect(screen.getAllByText('The Payroll Freeze').length).toBeGreaterThan(0)
  })

  it('submits a scenario decision and shows feedback', async () => {
    let postBody = ''
    mockApi((path, init) => {
      if (path === '/auth/me') return json(learner)
      if (path === `/scenarios/${scenario.id}`) return json(scenario)
      if (path === `/scenarios/${scenario.id}/attempts` && init.method === 'POST') {
        postBody = String(init.body)
        return json({
          id: 'attempt-1',
          scenario_id: scenario.id,
          scenario_title: scenario.title,
          is_correct: true,
          score: 100,
          selected_option_id: 'opt-a',
          selected_option_text: 'Ignore the link and verify with HR.',
          selected_feedback: 'Correct. Verify through HR.',
          correct_option_id: 'opt-a',
          correct_option_text: 'Ignore the link and verify with HR.',
          explanation: 'A real payroll problem can be checked through HR.',
          warning_signs: [{ id: 'ind-1', indicator_text: 'Short deadline', explanation: 'Rushes you.' }],
          recommended_action: 'Ask HR in person.',
          completed_at: '2026-12-24T10:00:00',
          duplicate: false,
        })
      }
      if (path.startsWith('/dashboard')) return json(populatedDashboard)
      return undefined
    })
    navigate(`/train/${scenario.id}`)
    const user = userEvent.setup()
    render(<App />)
    expect(await screen.findByRole('heading', { name: scenario.title })).toBeInTheDocument()
    const submit = screen.getByRole('button', { name: 'Submit decision' })
    expect(submit).toBeDisabled()
    await user.click(screen.getByRole('radio', { name: /Ignore the link/ }))
    expect(submit).toBeEnabled()
    await user.click(submit)
    expect(await screen.findByText('Correct decision')).toBeInTheDocument()
    expect(screen.getByText('Short deadline')).toBeInTheDocument()
    expect(JSON.parse(postBody).option_id).toBe('opt-a')
  })

  it('validates analyser input and shows separated results', async () => {
    mockApi((path, init) => {
      if (path === '/auth/me') return json(learner)
      if (path === '/analysis/me') return json({ items: [], total: 0, page: 1, page_size: 10 })
      if (path === '/analysis' && init.method === 'POST') {
        return json({
          classification: 'likely_phishing',
          model_label: 'phishing',
          model_score: 0.7029,
          score_note: 'Uncalibrated logistic regression score. Not a calibrated probability.',
          indicators: [{ code: 'urgency', label: 'Urgency or deadline pressure', detail: 'Short deadline.' }],
          explanation: 'The model score leans toward phishing examples.',
          recommended_actions: ['Verify independently.'],
          disclaimer: 'Educational estimate only.',
          saved_history_id: null,
        })
      }
      return undefined
    })
    navigate('/analyser')
    const user = userEvent.setup()
    render(<App />)
    await screen.findByRole('button', { name: 'Analyse message' })
    await user.click(screen.getByRole('button', { name: 'Analyse message' }))
    expect(screen.getByText('Paste at least 10 characters of message text.')).toBeInTheDocument()
    await user.type(screen.getByLabelText('Message body'), 'URGENT: confirm your password now at https://example.com')
    await user.click(screen.getByRole('button', { name: 'Analyse message' }))
    expect(await screen.findByText('Likely phishing')).toBeInTheDocument()
    expect(screen.getByText('Separate heuristic checks (1)')).toBeInTheDocument()
    expect(screen.getByText('Urgency or deadline pressure')).toBeInTheDocument()
  })

  it('blocks non-admin users from admin routes', async () => {
    mockApi((path) => (path === '/auth/me' ? json(learner) : undefined))
    navigate('/admin')
    render(<App />)
    expect(await screen.findByRole('heading', { name: 'Administrator access required' })).toBeInTheDocument()
  })

  it('validates the admin scenario form', async () => {
    mockApi((path) => (path === '/auth/me' ? json(admin) : undefined))
    navigate('/admin/scenarios/new')
    const user = userEvent.setup()
    render(<App />)
    expect(await screen.findByRole('heading', { name: 'New scenario' })).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Save draft' }))
    expect(screen.getByText('Check the highlighted fields')).toBeInTheDocument()
    expect(screen.getByText('Use at least 5 characters.')).toBeInTheDocument()
  })

  it('toggles mobile navigation with an accessible button', async () => {
    mockApi((path) => (path === '/auth/me' ? json(learner) : undefined))
    const user = userEvent.setup()
    render(<App />)
    const toggle = screen.getByRole('button', { name: 'Open menu' })
    expect(toggle).toHaveAttribute('aria-expanded', 'false')
    await user.click(toggle)
    expect(screen.getByRole('button', { name: 'Close menu' })).toHaveAttribute('aria-expanded', 'true')
    expect(screen.getByRole('navigation', { name: 'Mobile navigation' })).toBeInTheDocument()
  })

  it('shows only playable languages in the audio Deepfake Lab selector', async () => {
    localStorage.clear()
    mockApi((path) => {
      if (path === '/auth/me') return json(learner)
      if (path === '/deepfake/languages') {
        return json([
          {
            code: 'en', name: 'English', native_name: 'English', group: 'indian',
            direction: 'ltr', voice_support: true, available: true,
            voice_count: 10, total_count: 10, status: 'available',
          },
          {
            code: 'hi', name: 'Hindi', native_name: 'हिन्दी', group: 'indian',
            direction: 'ltr', voice_support: true, available: true,
            voice_count: 10, total_count: 10, status: 'available',
          },
          {
            code: 'pa', name: 'Punjabi', native_name: 'ਪੰਜਾਬੀ', group: 'indian',
            direction: 'ltr', voice_support: false, available: false,
            voice_count: 0, total_count: 0, status: 'pending_tts',
          },
          {
            code: 'es', name: 'Spanish', native_name: 'Español', group: 'international',
            direction: 'ltr', voice_support: true, available: false,
            voice_count: 0, total_count: 0, status: 'planned',
          },
        ])
      }
      if (path.startsWith('/deepfake/progress')) {
        return json({
          total_completed: 0, total_correct: 0, total_cases: 10,
          voice_completed: 0, languages_practised: [], by_language: [],
        })
      }
      if (path.startsWith('/deepfake?')) {
        return json([
          {
            id: 'df-1', slug: 'voice-bank-security-call', title: 'नकली बैंक सुरक्षा ओटीपी कॉल',
            media_type: 'voice', difficulty: 'beginner', description: 'Polished bank OTP scam call.',
            language: 'hi', available_languages: ['en', 'hi'], speaker_name: 'Marcus Patel',
            speaker_role: 'Fraud Prevention Desk', organization: 'Cedar Credit Union', is_synthetic: true,
            duration_seconds: 18, completed: false, last_is_correct: null,
          },
        ])
      }
      return undefined
    })

    navigate('/deepfake')
    const user = userEvent.setup()
    render(<App />)

    expect(await screen.findByText('Test Learner')).toBeInTheDocument()
    expect(await screen.findByText('Choose your investigation language')).toBeInTheDocument()
    const hindiBtn = await screen.findByRole('button', { name: /हिन्दी/ })
    expect(screen.queryByText(/Punjabi/)).not.toBeInTheDocument()
    expect(screen.queryByText(/Spanish/)).not.toBeInTheDocument()

    await user.click(hindiBtn)
    const enterBtn = await screen.findByRole('button', { name: /ऑडियो लैब में प्रवेश करें/ })
    await user.click(enterBtn)
    expect(await screen.findByText('नकली बैंक सुरक्षा ओटीपी कॉल')).toBeInTheDocument()
  })
})

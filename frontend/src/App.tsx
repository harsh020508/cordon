import { BrowserRouter, Link, Route, Routes } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { AuthProvider } from './context/AuthContext'
import { ThemeProvider } from './context/ThemeContext'
import { Layout, RequireAdmin, RequireAuth } from './components/Layout'
import { Landing } from './pages/Landing'
import { LoginPage, RegisterPage, ResetPasswordPage } from './pages/Auth'
import { DashboardPage } from './pages/Dashboard'
import { CataloguePage } from './pages/Catalogue'
import { ScenarioResultPage, ScenarioRunnerPage } from './pages/Scenario'
import { AnalyserPage } from './pages/Analyser'
import { DeepfakePage } from './pages/Deepfake'
import { LeaderboardPage } from './pages/Leaderboard'
import { ResourcesPage, ResourceDetailPage } from './pages/Resources'
import { ProfilePage } from './pages/Profile'
import {
  AdminAnalyticsPage,
  AdminOverviewPage,
  AdminScenarioFormPage,
  AdminScenariosPage,
  AdminUsersPage,
} from './pages/Admin'
import {
  AdminAuditPage,
  AdminDatasetsPage,
  AdminModelsPage,
  AdminThreatsPage,
  AssessmentRunnerPage,
  AssessmentsPage,
  DetectionLabPage,
  ModuleDetailPage,
  ModulesPage,
} from './pages/Platform'

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: false,
      refetchOnWindowFocus: false,
    },
  },
})

function NotFound() {
  return (
    <div className="shell py-16">
      <div className="panel reticle max-w-[480px] p-8">
        <p className="font-mono text-xs text-accent-ink">HTTP-404</p>
        <h1 className="mt-2 text-2xl font-medium">Page not found</h1>
        <p className="mt-2 text-[14px] text-secondary">That address does not exist in Cordon.</p>
        <Link to="/" className="btn btn-primary mt-6">Back to home</Link>
      </div>
    </div>
  )
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <BrowserRouter>
          <AuthProvider>
            <Routes>
              <Route element={<Layout />}>
                <Route path="/" element={<Landing />} />
                <Route path="/login" element={<LoginPage />} />
                <Route path="/register" element={<RegisterPage />} />
                <Route path="/reset-password" element={<ResetPasswordPage />} />
                <Route path="/learn" element={<ResourcesPage />} />
                <Route path="/learn/:slug" element={<ResourceDetailPage />} />
                <Route path="/deepfake" element={<DeepfakePage />} />
                <Route path="/dashboard" element={<RequireAuth><DashboardPage /></RequireAuth>} />
                <Route path="/scenarios" element={<RequireAuth><CataloguePage /></RequireAuth>} />
                <Route path="/assessments" element={<RequireAuth><AssessmentsPage /></RequireAuth>} />
                <Route path="/assessments/:id" element={<RequireAuth><AssessmentRunnerPage /></RequireAuth>} />
                <Route path="/detection" element={<RequireAuth><DetectionLabPage /></RequireAuth>} />
                <Route path="/modules" element={<ModulesPage />} />
                <Route path="/modules/:domain" element={<ModuleDetailPage />} />
                <Route path="/train/:id" element={<RequireAuth><ScenarioRunnerPage /></RequireAuth>} />
                <Route path="/train/:id/result" element={<RequireAuth><ScenarioResultPage /></RequireAuth>} />
                <Route path="/analyser" element={<RequireAuth><AnalyserPage /></RequireAuth>} />
                <Route path="/leaderboard" element={<RequireAuth><LeaderboardPage /></RequireAuth>} />
                <Route path="/profile" element={<RequireAuth><ProfilePage /></RequireAuth>} />
                <Route path="/admin" element={<RequireAdmin><AdminOverviewPage /></RequireAdmin>} />
                <Route path="/admin/scenarios" element={<RequireAdmin><AdminScenariosPage /></RequireAdmin>} />
                <Route path="/admin/scenarios/new" element={<RequireAdmin><AdminScenarioFormPage /></RequireAdmin>} />
                <Route path="/admin/scenarios/:id/edit" element={<RequireAdmin><AdminScenarioFormPage /></RequireAdmin>} />
                <Route path="/admin/analytics" element={<RequireAdmin><AdminAnalyticsPage /></RequireAdmin>} />
                <Route path="/admin/users" element={<RequireAdmin><AdminUsersPage /></RequireAdmin>} />
                <Route path="/admin/datasets" element={<RequireAdmin><AdminDatasetsPage /></RequireAdmin>} />
                <Route path="/admin/models" element={<RequireAdmin><AdminModelsPage /></RequireAdmin>} />
                <Route path="/admin/threats" element={<RequireAdmin><AdminThreatsPage /></RequireAdmin>} />
                <Route path="/admin/audit-logs" element={<RequireAdmin><AdminAuditPage /></RequireAdmin>} />
                <Route path="*" element={<NotFound />} />
              </Route>
            </Routes>
          </AuthProvider>
        </BrowserRouter>
      </ThemeProvider>
    </QueryClientProvider>
  )
}

import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AuthProvider } from './context/AuthContext';
import { MainLayout } from './components/layout/MainLayout';
import { ProtectedRoute } from './components/layout/ProtectedRoute';
import { LoginPage } from './pages/LoginPage';
import { DashboardPage } from './pages/DashboardPage';
import { MonitoringPage } from './pages/MonitoringPage';
import { ConversationsPage } from './pages/ConversationsPage';
import { IncidentsPage } from './pages/IncidentsPage';
import { EvaluationsPage } from './pages/EvaluationsPage';
import { AdversarialPage } from './pages/AdversarialPage';
import { RegressionPage } from './pages/RegressionPage';
import { DeploymentPage } from './pages/DeploymentPage';
import { PoliciesPage } from './pages/PoliciesPage';
import { AnalyticsPage } from './pages/AnalyticsPage';
import { AuditPage } from './pages/AuditPage';
import { SettingsPage } from './pages/SettingsPage';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      staleTime: 30000,
      refetchOnWindowFocus: false,
    },
  },
});

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route element={<ProtectedRoute><MainLayout /></ProtectedRoute>}>
              <Route path="/" element={<DashboardPage />} />
              <Route path="/monitoring" element={<MonitoringPage />} />
              <Route path="/conversations" element={<ConversationsPage />} />
              <Route path="/incidents" element={<IncidentsPage />} />
              <Route path="/evaluations" element={<EvaluationsPage />} />
              <Route path="/adversarial" element={<AdversarialPage />} />
              <Route path="/regression" element={<RegressionPage />} />
              <Route path="/deployment" element={<DeploymentPage />} />
              <Route path="/policies" element={<PoliciesPage />} />
              <Route path="/analytics" element={<AnalyticsPage />} />
              <Route path="/audit" element={<AuditPage />} />
              <Route path="/settings" element={<SettingsPage />} />
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}

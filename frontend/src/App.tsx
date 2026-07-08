import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Navigate, Route, Routes } from 'react-router-dom';
import AppShell from './layout/AppShell';
import DownloadPortalPage from './pages/DownloadPortalPage';
import DashboardPage from './pages/DashboardPage';
import ImportDataPage from './ImportDataPage';
import UploadTelemetryPage from './pages/UploadTelemetryPage';
import AnalysisPage from './pages/AnalysisPage';
import TrainModelsPage from './pages/TrainModelsPage';
import LiveMonitoringPage from './pages/LiveMonitoringPage';
import HistoryPage from './pages/HistoryPage';
import ReportsPage from './pages/ReportsPage';
import ModelsPage from './pages/ModelsPage';
import SettingsPage from './pages/SettingsPage';
import HelpPage from './pages/HelpPage';
import './styles.css';

const queryClient = new QueryClient();

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <Routes>
        <Route path="/" element={<DownloadPortalPage />} />
        <Route path="/app/*" element={<AppRoutes />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </QueryClientProvider>
  );
}

function AppRoutes() {
  return (
    <AppShell>
      <Routes>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/import" element={<ImportDataPage />} />
        <Route path="/train" element={<TrainModelsPage />} />
        <Route path="/upload" element={<UploadTelemetryPage />} />
        <Route path="/analysis" element={<AnalysisPage />} />
        <Route path="/live" element={<LiveMonitoringPage />} />
        <Route path="/history" element={<HistoryPage />} />
        <Route path="/reports" element={<ReportsPage />} />
        <Route path="/models" element={<ModelsPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="/help" element={<HelpPage />} />
        <Route path="*" element={<Navigate to="/app" replace />} />
      </Routes>
    </AppShell>
  );
}

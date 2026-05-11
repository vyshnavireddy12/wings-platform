
import { Routes, Route, Navigate } from 'react-router-dom';
import { LandingPage } from './pages/LandingPage';
import { AppShell } from './components/layout/AppShell';
import { ObservabilityTab } from './pages/tabs/ObservabilityTab';
import { CostIntelligenceTab } from './pages/tabs/CostIntelligenceTab';
import { SecurityGovernanceTab } from './pages/tabs/SecurityGovernanceTab';
import { RCATab } from './pages/tabs/RCATab';
import { ActionCenterTab } from './pages/tabs/ActionCenterTab';

function App() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      
      <Route path="/dashboard" element={<AppShell />}>
        <Route index element={<Navigate to="observability" replace />} />
        <Route path="observability" element={<ObservabilityTab />} />
        <Route path="cost" element={<CostIntelligenceTab />} />
        <Route path="security" element={<SecurityGovernanceTab />} />
        <Route path="rca" element={<RCATab />} />
        <Route path="actions" element={<ActionCenterTab />} />
      </Route>
      
      {/* Fallback */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default App;

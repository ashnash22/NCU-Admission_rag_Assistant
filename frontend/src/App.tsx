import React from 'react';
import { Routes, Route } from 'react-router-dom';
import { AppLayout } from './components/AppLayout';
import { Dashboard } from './pages/Dashboard';
import { Assistant } from './pages/Assistant';
import { Programmes } from './pages/Programmes';
import { Fees } from './pages/Fees';
import { Eligibility } from './pages/Eligibility';
import { Requirements } from './pages/Requirements';
import { AdminDashboard } from './pages/AdminDashboard';
import { AccessDenied } from './pages/AccessDenied';

export const App: React.FC = () => {
  return (
    <Routes>
      <Route path="/" element={<AppLayout />}>
        <Route index element={<Dashboard />} />
        <Route path="assistant" element={<Assistant />} />
        <Route path="programmes" element={<Programmes />} />
        <Route path="fees" element={<Fees />} />
        <Route path="eligibility" element={<Eligibility />} />
        <Route path="requirements" element={<Requirements />} />
        <Route path="admin" element={<AdminDashboard />} />
        <Route path="access-denied" element={<AccessDenied />} />
        <Route path="*" element={<Dashboard />} />
      </Route>
    </Routes>
  );
};

export default App;

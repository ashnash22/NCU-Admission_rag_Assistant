import React, { useState, useEffect } from 'react';
import { Outlet } from 'react-router-dom';
import { Sidebar } from './Sidebar';
import { TopNav } from './TopNav';
import { MobileDrawer } from './MobileDrawer';
import { LoginModal } from '../pages/LoginModal';
import { api } from '../services/api';

export const AppLayout: React.FC = () => {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [loginOpen, setLoginOpen] = useState(false);
  const [userRole, setUserRole] = useState<string>('APPLICANT');

  useEffect(() => {
    const key = sessionStorage.getItem('ncu_api_key');
    if (!key) {
      setUserRole('APPLICANT');
      return;
    }
    api.whoami(key)
      .then((res) => setUserRole(res.authenticated ? res.role : 'APPLICANT'))
      .catch(() => setUserRole('APPLICANT'));
  }, [loginOpen]);

  return (
    <div style={{ display: 'flex', minHeight: '100vh', backgroundColor: 'var(--color-bg-app)' }}>
      {/* Desktop Sidebar */}
      <div className="desktop-sidebar-container">
        <Sidebar onOpenLogin={() => setLoginOpen(true)} userRole={userRole} />
      </div>

      {/* Mobile Drawer */}
      <MobileDrawer isOpen={mobileOpen} onClose={() => setMobileOpen(false)} userRole={userRole} />

      {/* Main Content Area */}
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', minWidth: 0 }}>
        <TopNav onToggleMobileNav={() => setMobileOpen(true)} userRole={userRole} />
        <main style={{ flex: 1, padding: '1.5rem', maxWidth: '1400px', width: '100%', margin: '0 auto' }}>
          <Outlet context={{ userRole, onOpenLogin: () => setLoginOpen(true) }} />
        </main>
      </div>

      {/* Auth / API Key Modal */}
      <LoginModal
        isOpen={loginOpen}
        onClose={() => setLoginOpen(false)}
        onRoleChanged={(role) => setUserRole(role)}
      />
    </div>
  );
};

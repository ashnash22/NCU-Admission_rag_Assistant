import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  MessageSquare,
  Compass,
  CreditCard,
  CheckCircle2,
  FileText,
  ShieldAlert,
  KeyRound,
  GraduationCap
} from 'lucide-react';
import { Badge } from './Badge';

interface SidebarProps {
  onOpenLogin: () => void;
  userRole: string;
}

export const Sidebar: React.FC<SidebarProps> = ({ onOpenLogin, userRole }) => {
  const navItems = [
    { to: '/', label: 'Student Dashboard', icon: <LayoutDashboard size={18} /> },
    { to: '/assistant', label: 'AI Admission Assistant', icon: <MessageSquare size={18} /> },
    { to: '/programmes', label: 'Explore Programmes', icon: <Compass size={18} /> },
    { to: '/fees', label: 'Fees & Scholarships', icon: <CreditCard size={18} /> },
    { to: '/eligibility', label: 'Eligibility Checker', icon: <CheckCircle2 size={18} /> },
    { to: '/requirements', label: 'Admission Requirements', icon: <FileText size={18} /> },
    { to: '/admin', label: 'Admin Dashboard', icon: <ShieldAlert size={18} />, adminOnly: true },
  ];

  return (
    <aside
      style={{
        width: '260px',
        backgroundColor: 'var(--color-primary-dark)',
        color: '#ffffff',
        display: 'flex',
        flexDirection: 'column',
        height: '100vh',
        position: 'sticky',
        top: 0,
        boxShadow: '2px 0 8px rgba(0,0,0,0.15)',
        zIndex: 50,
      }}
    >
      {/* Brand Header */}
      <div
        style={{
          padding: '1.25rem 1.5rem',
          borderBottom: '1px solid rgba(255,255,255,0.1)',
          display: 'flex',
          alignItems: 'center',
          gap: '0.75rem',
        }}
      >
        <div
          style={{
            backgroundColor: 'var(--color-accent)',
            borderRadius: 'var(--radius-md)',
            padding: '0.4rem',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <GraduationCap size={24} color="#ffffff" />
        </div>
        <div>
          <h1 style={{ fontSize: '1.05rem', fontWeight: 700, lineHeight: 1.2, letterSpacing: '-0.01em' }}>
            The NorthCap Univ.
          </h1>
          <span style={{ fontSize: '0.725rem', color: '#93c5fd', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
            Admission Intelligence
          </span>
        </div>
      </div>

      {/* Navigation Links */}
      <nav style={{ flex: 1, padding: '1rem 0.75rem', display: 'flex', flexDirection: 'column', gap: '0.25rem', overflowY: 'auto' }}>
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === '/'}
            style={({ isActive }) => ({
              display: 'flex',
              alignItems: 'center',
              gap: '0.75rem',
              padding: '0.625rem 0.875rem',
              borderRadius: 'var(--radius-md)',
              fontSize: '0.875rem',
              fontWeight: 500,
              color: isActive ? '#ffffff' : '#cbd5e1',
              backgroundColor: isActive ? 'rgba(255,255,255,0.15)' : 'transparent',
              textDecoration: 'none',
              transition: 'background-color 0.15s ease, color 0.15s ease',
            })}
          >
            {item.icon}
            <span>{item.label}</span>
            {item.adminOnly && (
              <span style={{ marginLeft: 'auto', fontSize: '0.625rem', padding: '1px 5px', borderRadius: '4px', backgroundColor: '#b45309', color: '#fff' }}>
                ADMIN
              </span>
            )}
          </NavLink>
        ))}
      </nav>

      {/* Role & Auth Bar */}
      <div
        style={{
          padding: '1rem 1.25rem',
          borderTop: '1px solid rgba(255,255,255,0.1)',
          backgroundColor: 'rgba(0,0,0,0.2)',
          display: 'flex',
          flexDirection: 'column',
          gap: '0.5rem',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Session Role:</span>
          <Badge variant={userRole === 'ADMINISTRATOR' ? 'conflict' : 'primary'} size="sm">
            {userRole}
          </Badge>
        </div>
        <button
          onClick={onOpenLogin}
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '0.5rem',
            padding: '0.45rem',
            backgroundColor: 'rgba(255,255,255,0.1)',
            border: '1px solid rgba(255,255,255,0.2)',
            borderRadius: 'var(--radius-sm)',
            color: '#f8fafc',
            fontSize: '0.8125rem',
            cursor: 'pointer',
          }}
        >
          <KeyRound size={14} />
          <span>{userRole === 'ADMINISTRATOR' ? 'Manage API Key' : 'Authorize Officer / Admin'}</span>
        </button>
      </div>
    </aside>
  );
};

import React from 'react';
import { NavLink } from 'react-router-dom';
import { X, GraduationCap, LayoutDashboard, MessageSquare, Compass, CreditCard, CheckCircle2, FileText, ShieldAlert } from 'lucide-react';

interface MobileDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  userRole: string;
}

export const MobileDrawer: React.FC<MobileDrawerProps> = ({ isOpen, onClose, userRole }) => {
  if (!isOpen) return null;

  const navItems = [
    { to: '/', label: 'Student Dashboard', icon: <LayoutDashboard size={18} /> },
    { to: '/assistant', label: 'AI Admission Assistant', icon: <MessageSquare size={18} /> },
    { to: '/programmes', label: 'Explore Programmes', icon: <Compass size={18} /> },
    { to: '/fees', label: 'Fees & Scholarships', icon: <CreditCard size={18} /> },
    { to: '/eligibility', label: 'Eligibility Checker', icon: <CheckCircle2 size={18} /> },
    { to: '/requirements', label: 'Admission Requirements', icon: <FileText size={18} /> },
    { to: '/admin', label: 'Admin Dashboard', icon: <ShieldAlert size={18} /> },
  ];

  return (
    <div
      style={{
        position: 'fixed',
        inset: 0,
        zIndex: 100,
        backgroundColor: 'rgba(15, 23, 42, 0.6)',
        display: 'flex',
      }}
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        style={{
          width: '280px',
          backgroundColor: 'var(--color-primary-dark)',
          color: '#ffffff',
          height: '100%',
          display: 'flex',
          flexDirection: 'column',
          padding: '1rem',
          boxShadow: 'var(--shadow-lg)',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1.5rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <GraduationCap size={22} color="var(--color-accent)" />
            <span style={{ fontWeight: 700, fontSize: '1rem' }}>NCU Portal</span>
          </div>
          <button
            onClick={onClose}
            aria-label="Close mobile navigation drawer"
            style={{ background: 'none', border: 'none', color: '#cbd5e1', cursor: 'pointer' }}
          >
            <X size={22} />
          </button>
        </div>

        <nav style={{ display: 'flex', flexDirection: 'column', gap: '0.35rem' }}>
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={onClose}
              end={item.to === '/'}
              style={({ isActive }) => ({
                display: 'flex',
                alignItems: 'center',
                gap: '0.75rem',
                padding: '0.75rem',
                borderRadius: 'var(--radius-md)',
                color: isActive ? '#ffffff' : '#cbd5e1',
                backgroundColor: isActive ? 'rgba(255,255,255,0.15)' : 'transparent',
                textDecoration: 'none',
                fontSize: '0.9rem',
              })}
            >
              {item.icon}
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>
      </div>
    </div>
  );
};

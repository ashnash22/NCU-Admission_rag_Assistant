import React, { useEffect, useState } from 'react';
import { Menu, Activity, ShieldCheck } from 'lucide-react';
import { api } from '../services/api';
import { Badge } from './Badge';

interface TopNavProps {
  onToggleMobileNav: () => void;
  userRole: string;
}

export const TopNav: React.FC<TopNavProps> = ({ onToggleMobileNav, userRole }) => {
  const [healthStatus, setHealthStatus] = useState<string>('CHECKING');
  const [uptime, setUptime] = useState<number>(0);

  useEffect(() => {
    api.getHealth()
      .then((h) => {
        setHealthStatus(h.status);
        setUptime(h.uptime_seconds);
      })
      .catch(() => setHealthStatus('DEGRADED'));
  }, []);

  return (
    <header
      style={{
        height: '60px',
        backgroundColor: '#ffffff',
        borderBottom: '1px solid var(--color-border)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '0 1.5rem',
        position: 'sticky',
        top: 0,
        zIndex: 40,
        boxShadow: 'var(--shadow-sm)',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
        <button
          onClick={onToggleMobileNav}
          aria-label="Toggle navigation menu"
          className="mobile-nav-toggle"
          style={{
            display: 'none',
            background: 'none',
            border: 'none',
            cursor: 'pointer',
            padding: '0.25rem',
            color: 'var(--color-primary-dark)',
          }}
        >
          <Menu size={22} />
        </button>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <span style={{ fontWeight: 600, color: 'var(--color-primary-dark)', fontSize: '0.95rem' }}>
            Official Admission Intelligence System
          </span>
          <span style={{ color: 'var(--color-text-muted)', fontSize: '0.8rem' }}>• Academic Session 2026-27</span>
        </div>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.8125rem' }}>
          <Activity size={15} color={healthStatus === 'HEALTHY' ? '#16a34a' : '#d97706'} />
          <span style={{ color: 'var(--color-text-muted)' }}>Engine:</span>
          <Badge variant={healthStatus === 'HEALTHY' ? 'verified' : 'conflict'} size="sm">
            {healthStatus}
          </Badge>
        </div>

        <div style={{ height: '24px', width: '1px', backgroundColor: 'var(--color-border)' }} />

        <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', fontSize: '0.8125rem' }}>
          <ShieldCheck size={16} color="var(--color-primary)" />
          <span style={{ fontWeight: 600, color: 'var(--color-primary)' }}>RAG Grounded</span>
        </div>
      </div>
    </header>
  );
};

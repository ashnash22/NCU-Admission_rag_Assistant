import React from 'react';
import { AlertCircle, CheckCircle, Info, AlertTriangle } from 'lucide-react';

export interface AlertProps {
  title?: string;
  children: React.ReactNode;
  variant?: 'info' | 'warning' | 'success' | 'danger';
}

export const Alert: React.FC<AlertProps> = ({
  title,
  children,
  variant = 'info',
}) => {
  const configs = {
    info: {
      bg: 'var(--color-primary-subtle)',
      color: 'var(--color-primary)',
      border: '#bfdbfe',
      icon: <Info size={18} color="var(--color-primary)" />,
    },
    warning: {
      bg: 'var(--color-conflict-bg)',
      color: '#92400e',
      border: 'var(--color-conflict-border)',
      icon: <AlertTriangle size={18} color="#b45309" />,
    },
    success: {
      bg: 'var(--color-verified-bg)',
      color: '#15803d',
      border: 'var(--color-verified-border)',
      icon: <CheckCircle size={18} color="#16a34a" />,
    },
    danger: {
      bg: 'var(--color-abstention-bg)',
      color: '#b91c1c',
      border: 'var(--color-abstention-border)',
      icon: <AlertCircle size={18} color="#dc2626" />,
    },
  };

  const current = configs[variant];

  return (
    <div
      style={{
        display: 'flex',
        gap: '0.75rem',
        padding: '0.875rem 1rem',
        backgroundColor: current.bg,
        border: `1px solid ${current.border}`,
        borderRadius: 'var(--radius-md)',
        color: current.color,
      }}
      role="alert"
    >
      <div style={{ flexShrink: 0, marginTop: '2px' }}>{current.icon}</div>
      <div style={{ fontSize: '0.875rem' }}>
        {title && <div style={{ fontWeight: 600, marginBottom: '0.25rem' }}>{title}</div>}
        <div>{children}</div>
      </div>
    </div>
  );
};

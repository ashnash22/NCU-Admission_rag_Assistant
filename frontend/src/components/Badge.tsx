import React from 'react';

export interface BadgeProps {
  children: React.ReactNode;
  variant?: 'verified' | 'conflict' | 'abstention' | 'primary' | 'neutral' | 'gold';
  size?: 'sm' | 'md';
  icon?: React.ReactNode;
}

export const Badge: React.FC<BadgeProps> = ({
  children,
  variant = 'neutral',
  size = 'md',
  icon,
}) => {
  const variantStyles: Record<string, React.CSSProperties> = {
    verified: {
      backgroundColor: 'var(--color-verified-bg)',
      color: 'var(--color-verified)',
      border: '1px solid var(--color-verified-border)',
    },
    conflict: {
      backgroundColor: 'var(--color-conflict-bg)',
      color: 'var(--color-conflict)',
      border: '1px solid var(--color-conflict-border)',
    },
    abstention: {
      backgroundColor: 'var(--color-abstention-bg)',
      color: 'var(--color-abstention)',
      border: '1px solid var(--color-abstention-border)',
    },
    primary: {
      backgroundColor: 'var(--color-primary-subtle)',
      color: 'var(--color-primary)',
      border: '1px solid #bfdbfe',
    },
    gold: {
      backgroundColor: '#fef3c7',
      color: '#92400e',
      border: '1px solid #fde68a',
    },
    neutral: {
      backgroundColor: 'var(--color-bg-muted)',
      color: 'var(--color-text-muted)',
      border: '1px solid var(--color-border)',
    },
  };

  const sizeStyles: Record<string, React.CSSProperties> = {
    sm: { padding: '0.125rem 0.5rem', fontSize: '0.6875rem' },
    md: { padding: '0.25rem 0.625rem', fontSize: '0.75rem' },
  };

  return (
    <span
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: '0.35rem',
        fontWeight: 600,
        borderRadius: 'var(--radius-full)',
        lineHeight: 1,
        letterSpacing: '0.025em',
        textTransform: 'uppercase',
        ...variantStyles[variant],
        ...sizeStyles[size],
      }}
    >
      {icon}
      {children}
    </span>
  );
};

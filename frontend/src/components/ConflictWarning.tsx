import React from 'react';
import { Conflict } from '../types';
import { AlertTriangle, ShieldCheck } from 'lucide-react';
import { Badge } from './Badge';

export const ConflictWarning: React.FC<{ conflict: Conflict }> = ({ conflict }) => {
  const isResolved = Boolean(conflict.authoritative_resolution);

  return (
    <div
      style={{
        backgroundColor: '#fffbeb',
        border: '1px solid #fde68a',
        borderRadius: 'var(--radius-md)',
        padding: '0.875rem 1rem',
        margin: '0.75rem 0',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <AlertTriangle size={18} color="#b45309" />
          <span style={{ fontWeight: 700, color: '#92400e', fontSize: '0.875rem' }}>
            OFFICIAL SOURCE DISCREPANCY DETECTED
          </span>
        </div>
        {isResolved && (
          <Badge variant="verified" size="sm" icon={<ShieldCheck size={12} />}>
            University Reconciled Standard
          </Badge>
        )}
      </div>

      <div style={{ fontSize: '0.8125rem', color: '#78350f', lineHeight: 1.5, marginBottom: '0.5rem' }}>
        Contradictory records exist in official university publications for{' '}
        <strong>{conflict.programme} ({conflict.field_name})</strong>. In strict compliance with institutional governance, contradictory values are preserved without averaging:
      </div>

      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
          gap: '0.5rem',
          backgroundColor: '#ffffff',
          padding: '0.625rem',
          borderRadius: 'var(--radius-sm)',
          border: '1px solid #fef3c7',
          fontSize: '0.8125rem',
        }}
      >
        <div>
          <div style={{ color: '#92400e', fontWeight: 600 }}>Source Record A:</div>
          <div>{conflict.source_a?.source_name || 'Document A'}</div>
          <div style={{ fontWeight: 700, color: 'var(--color-text-main)' }}>
            Value: {conflict.source_a?.value ? String(conflict.source_a.value) : 'N/A'}
          </div>
        </div>
        <div>
          <div style={{ color: '#92400e', fontWeight: 600 }}>Source Record B:</div>
          <div>{conflict.source_b?.source_name || 'Document B'}</div>
          <div style={{ fontWeight: 700, color: 'var(--color-text-main)' }}>
            Value: {conflict.source_b?.value ? String(conflict.source_b.value) : 'N/A'}
          </div>
        </div>
      </div>

      {isResolved && (
        <div
          style={{
            marginTop: '0.5rem',
            padding: '0.5rem 0.75rem',
            backgroundColor: '#f0fdf4',
            border: '1px solid #bbf7d0',
            borderRadius: 'var(--radius-sm)',
            fontSize: '0.8125rem',
            color: '#166534',
          }}
        >
          <strong>Authoritative Directive:</strong>{' '}
          {typeof conflict.authoritative_resolution === 'string'
            ? conflict.authoritative_resolution
            : conflict.authoritative_resolution?.decision || JSON.stringify(conflict.authoritative_resolution)}
        </div>
      )}
    </div>
  );
};

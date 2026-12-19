import React from 'react';
import { ShieldAlert, ArrowLeft } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Card } from '../components/Card';
import { Button } from '../components/Button';

export const AccessDenied: React.FC = () => {
  return (
    <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '60vh' }}>
      <Card padding="lg" style={{ maxWidth: '480px', textAlign: 'center' }}>
        <div style={{ display: 'inline-flex', padding: '1rem', backgroundColor: '#fee2e2', borderRadius: '50%', marginBottom: '1rem' }}>
          <ShieldAlert size={36} color="#dc2626" />
        </div>
        <h1 style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--color-primary-dark)', marginBottom: '0.5rem' }}>
          Access Denied (403 Forbidden)
        </h1>
        <p style={{ color: 'var(--color-text-muted)', fontSize: '0.875rem', lineHeight: 1.6, marginBottom: '1.5rem' }}>
          The requested administrative endpoint or dashboard requires elevated privileges. Applicants and public users are strictly restricted from inspecting internal security audit trails and administrative controls.
        </p>
        <Link to="/">
          <Button variant="primary" leftIcon={<ArrowLeft size={16} />}>
            Return to Dashboard
          </Button>
        </Link>
      </Card>
    </div>
  );
};

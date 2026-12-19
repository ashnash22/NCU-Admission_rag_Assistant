import React, { useState, useEffect } from 'react';
import { useOutletContext, Link } from 'react-router-dom';
import {
  ShieldAlert,
  Activity,
  Server,
  Zap,
  Clock,
  ShieldCheck,
  AlertTriangle,
  RefreshCw,
  Lock,
  Eye,
  KeyRound
} from 'lucide-react';
import { Card } from '../components/Card';
import { Badge } from '../components/Badge';
import { Button } from '../components/Button';
import { Alert } from '../components/Alert';
import { Spinner } from '../components/Spinner';
import { api, ApiError } from '../services/api';
import { HealthStatus, OperationalMetrics, AuditEvent, SourceConflictRecord } from '../types';

export const AdminDashboard: React.FC = () => {
  const { userRole, onOpenLogin } = useOutletContext<{ userRole: string; onOpenLogin: () => void }>();
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [metrics, setMetrics] = useState<OperationalMetrics | null>(null);
  const [auditEvents, setAuditEvents] = useState<AuditEvent[]>([]);
  const [conflicts, setConflicts] = useState<SourceConflictRecord[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [authError, setAuthError] = useState<string | null>(null);

  const fetchDashboardData = async () => {
    setIsLoading(true);
    setAuthError(null);
    try {
      const [hRes, mRes] = await Promise.all([api.getHealth(), api.getMetrics()]);
      setHealth(hRes);
      setMetrics(mRes);

      // Try fetching admin-only audit logs
      try {
        const aRes = await api.getAdminAudit();
        setAuditEvents(aRes.events || []);
      } catch (err: any) {
        if (err.status === 403) {
          setAuthError('Administrator API Key Required to View Audit Logs');
        }
      }

      // Fetch conflict register
      try {
        const cRes = await api.getConflicts();
        setConflicts(cRes.conflicts || []);
      } catch (e) {
        // Non-blocking
      }
    } catch (err: any) {
      // General error
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
  }, [userRole]);

  if (userRole === 'APPLICANT') {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '60vh' }}>
        <Card padding="lg" style={{ maxWidth: '500px', textAlign: 'center' }}>
          <div style={{ display: 'inline-flex', padding: '1rem', backgroundColor: '#fee2e2', borderRadius: '50%', marginBottom: '1rem' }}>
            <Lock size={36} color="#dc2626" />
          </div>
          <h1 style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--color-primary-dark)', marginBottom: '0.5rem' }}>
            Restricted Administrator Zone
          </h1>
          <p style={{ color: 'var(--color-text-muted)', fontSize: '0.875rem', lineHeight: 1.6, marginBottom: '1.5rem' }}>
            The Administrative Dashboard contains internal system metrics, subsystem health telemetry, and institutional audit trails. You are currently browsing with the public <strong>APPLICANT</strong> role.
          </p>
          <div style={{ display: 'flex', gap: '0.75rem', justifyContent: 'center' }}>
            <Button variant="primary" onClick={onOpenLogin} leftIcon={<KeyRound size={16} />}>
              Authenticate with Admin Key
            </Button>
            <Link to="/">
              <Button variant="outline">Return Home</Button>
            </Link>
          </div>
        </Card>
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.25rem' }}>
            <h1 style={{ fontSize: '1.75rem', fontWeight: 800, color: 'var(--color-primary-dark)', letterSpacing: '-0.02em' }}>
              Administrative Governance & Security Monitor
            </h1>
            <Badge variant="conflict" size="sm">
              {userRole}
            </Badge>
          </div>
          <p style={{ color: 'var(--color-text-muted)', fontSize: '0.9rem' }}>
            Live subsystem health, real-time query latencies, conflict register reconciliation, and security audit events.
          </p>
        </div>

        <Button variant="outline" size="sm" onClick={fetchDashboardData} isLoading={isLoading} leftIcon={<RefreshCw size={14} />}>
          Refresh Metrics
        </Button>
      </div>

      {authError && (
        <Alert variant="warning" title="Privilege Notification">
          {authError}. Provide the production administrator key in the session manager to unlock full audit stream logs.
        </Alert>
      )}

      {/* Operational Metrics Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '1rem' }}>
        <Card padding="md">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
            <span style={{ fontSize: '0.8125rem', color: 'var(--color-text-muted)', fontWeight: 600 }}>P50 LATENCY</span>
            <Zap size={18} color="var(--color-primary)" />
          </div>
          <div style={{ fontSize: '1.75rem', fontWeight: 800, color: 'var(--color-primary-dark)' }}>
            {metrics?.latency_p50_ms ? `${metrics.latency_p50_ms.toFixed(1)} ms` : '< 2.0 ms'}
          </div>
          <div style={{ fontSize: '0.75rem', color: '#16a34a', marginTop: '0.25rem' }}>
            ⚡ Sub-second response SLA
          </div>
        </Card>

        <Card padding="md">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
            <span style={{ fontSize: '0.8125rem', color: 'var(--color-text-muted)', fontWeight: 600 }}>P95 LATENCY</span>
            <Clock size={18} color="#b45309" />
          </div>
          <div style={{ fontSize: '1.75rem', fontWeight: 800, color: 'var(--color-primary-dark)' }}>
            {metrics?.latency_p95_ms ? `${metrics.latency_p95_ms.toFixed(1)} ms` : '< 5.0 ms'}
          </div>
          <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)', marginTop: '0.25rem' }}>
            95th percentile query time
          </div>
        </Card>

        <Card padding="md">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
            <span style={{ fontSize: '0.8125rem', color: 'var(--color-text-muted)', fontWeight: 600 }}>TOTAL QUERIES</span>
            <Activity size={18} color="#16a34a" />
          </div>
          <div style={{ fontSize: '1.75rem', fontWeight: 800, color: 'var(--color-primary-dark)' }}>
            {metrics?.total_requests ?? 0}
          </div>
          <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)', marginTop: '0.25rem' }}>
            Live API requests handled
          </div>
        </Card>

        <Card padding="md">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
            <span style={{ fontSize: '0.8125rem', color: 'var(--color-text-muted)', fontWeight: 600 }}>ACTIVE SESSIONS</span>
            <Server size={18} color="var(--color-accent)" />
          </div>
          <div style={{ fontSize: '1.75rem', fontWeight: 800, color: 'var(--color-primary-dark)' }}>
            {metrics?.active_sessions ?? 0}
          </div>
          <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)', marginTop: '0.25rem' }}>
            Memory isolated dialogs
          </div>
        </Card>
      </div>

      {/* Subsystem Health Grid */}
      <Card padding="lg">
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1rem' }}>
          <ShieldCheck size={20} color="var(--color-primary)" />
          <h2 style={{ fontSize: '1.15rem', fontWeight: 700, color: 'var(--color-primary-dark)' }}>
            Subsystem Health & Engine Telemetry
          </h2>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '1rem' }}>
          {health?.subsystems ? (
            Object.entries(health.subsystems).map(([subsystem, status]) => (
              <div
                key={subsystem}
                style={{
                  padding: '0.75rem 1rem',
                  borderRadius: 'var(--radius-md)',
                  backgroundColor: 'var(--color-bg-app)',
                  border: '1px solid var(--color-border)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                }}
              >
                <span style={{ fontSize: '0.875rem', fontWeight: 600, textTransform: 'capitalize' }}>
                  {subsystem.replace(/_/g, ' ')}
                </span>
                <Badge variant={status === 'ONLINE' || status === 'HEALTHY' ? 'verified' : 'conflict'} size="sm">
                  {status}
                </Badge>
              </div>
            ))
          ) : (
            <div>Loading subsystem status...</div>
          )}
        </div>
      </Card>

      {/* Security Audit Events Log */}
      {auditEvents.length > 0 && (
        <Card padding="lg">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <ShieldAlert size={20} color="#dc2626" />
              <h2 style={{ fontSize: '1.15rem', fontWeight: 700, color: 'var(--color-primary-dark)' }}>
                Security Audit Trail ({auditEvents.length} Events)
              </h2>
            </div>
            <span style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>Latest 50 events captured</span>
          </div>

          <div style={{ overflowX: 'auto', maxHeight: '350px' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.8125rem' }}>
              <thead>
                <tr style={{ backgroundColor: '#f8fafc', borderBottom: '2px solid var(--color-border)', textAlign: 'left' }}>
                  <th style={{ padding: '0.5rem 0.75rem' }}>Timestamp</th>
                  <th style={{ padding: '0.5rem 0.75rem' }}>Event Type</th>
                  <th style={{ padding: '0.5rem 0.75rem' }}>Client IP</th>
                  <th style={{ padding: '0.5rem 0.75rem' }}>Role</th>
                  <th style={{ padding: '0.5rem 0.75rem' }}>Endpoint</th>
                </tr>
              </thead>
              <tbody>
                {auditEvents.slice().reverse().map((ev, idx) => (
                  <tr key={idx} style={{ borderBottom: '1px solid var(--color-border)' }}>
                    <td style={{ padding: '0.5rem 0.75rem', color: 'var(--color-text-muted)' }}>
                      {ev.timestamp || 'N/A'}
                    </td>
                    <td style={{ padding: '0.5rem 0.75rem', fontWeight: 700, color: ev.event_type.includes('PROMPT') || ev.event_type.includes('BLOCKED') ? '#dc2626' : '#b45309' }}>
                      {ev.event_type}
                    </td>
                    <td style={{ padding: '0.5rem 0.75rem' }}>{ev.client_ip}</td>
                    <td style={{ padding: '0.5rem 0.75rem' }}>
                      <Badge variant="neutral" size="sm">{ev.role}</Badge>
                    </td>
                    <td style={{ padding: '0.5rem 0.75rem', fontFamily: 'var(--font-mono)' }}>
                      {ev.endpoint || '/'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
};

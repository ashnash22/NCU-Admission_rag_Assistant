import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  MessageSquare,
  Compass,
  CreditCard,
  CheckCircle2,
  AlertTriangle,
  ArrowRight,
  ShieldCheck,
  Building,
  GraduationCap
} from 'lucide-react';
import { Card } from '../components/Card';
import { Badge } from '../components/Badge';
import { Button } from '../components/Button';
import { api } from '../services/api';
import { ServiceInfo } from '../types';

export const Dashboard: React.FC = () => {
  const [serviceInfo, setServiceInfo] = useState<ServiceInfo | null>(null);

  useEffect(() => {
    api.getInfo().then(setServiceInfo).catch(() => {});
  }, []);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      {/* Welcome Banner */}
      <div
        style={{
          background: 'linear-gradient(135deg, var(--color-primary-dark) 0%, var(--color-primary) 100%)',
          color: '#ffffff',
          borderRadius: 'var(--radius-xl)',
          padding: '2rem',
          boxShadow: 'var(--shadow-md)',
          display: 'flex',
          flexDirection: 'column',
          gap: '1rem',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <Badge variant="gold" size="md">
            Academic Session 2026-27
          </Badge>
          <Badge variant="verified" size="md" icon={<ShieldCheck size={12} />}>
            Verified Grounded RAG
          </Badge>
        </div>
        <h1 style={{ fontSize: '1.75rem', fontWeight: 800, letterSpacing: '-0.02em', lineHeight: 1.2 }}>
          NCU University Admission Intelligence Portal
        </h1>
        <p style={{ color: '#bfdbfe', maxWidth: '750px', fontSize: '0.95rem', lineHeight: 1.6 }}>
          Explore official admission criteria, verified fee schedules, scholarship percentages, and institutional guidelines
          for The NorthCap University. All query responses are strictly grounded in official documents with source citations.
        </p>
        <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap', marginTop: '0.5rem' }}>
          <Link to="/assistant">
            <Button variant="gold" size="md" rightIcon={<ArrowRight size={16} />}>
              Launch AI Assistant
            </Button>
          </Link>
          <Link to="/programmes">
            <Button variant="outline" size="md" style={{ color: '#fff', borderColor: 'rgba(255,255,255,0.4)' }}>
              Explore Programmes
            </Button>
          </Link>
        </div>
      </div>

      {/* Quick Action Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '1.25rem' }}>
        <Card padding="md">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '0.75rem' }}>
            <div style={{ padding: '0.5rem', backgroundColor: 'var(--color-primary-subtle)', borderRadius: 'var(--radius-md)' }}>
              <MessageSquare size={20} color="var(--color-primary)" />
            </div>
            <div>
              <h3 style={{ fontSize: '1rem', fontWeight: 600 }}>Interactive Assistant</h3>
              <span style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>Multi-turn Q&A</span>
            </div>
          </div>
          <p style={{ fontSize: '0.85rem', color: 'var(--color-text-muted)', marginBottom: '1rem' }}>
            Ask natural language questions on seat intakes, entrance exams, refund schedules, and school policies.
          </p>
          <Link to="/assistant">
            <Button variant="outline" size="sm" rightIcon={<ArrowRight size={14} />}>Open Assistant</Button>
          </Link>
        </Card>

        <Card padding="md">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '0.75rem' }}>
            <div style={{ padding: '0.5rem', backgroundColor: '#fef3c7', borderRadius: 'var(--radius-md)' }}>
              <CreditCard size={20} color="#b45309" />
            </div>
            <div>
              <h3 style={{ fontSize: '1rem', fontWeight: 600 }}>Fees & Scholarships</h3>
              <span style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>Reconciled Standards</span>
            </div>
          </div>
          <p style={{ fontSize: '0.85rem', color: 'var(--color-text-muted)', marginBottom: '1rem' }}>
            View authoritative annual fees (₹3,27,500 for BTech CSE, ₹4,12,000 for ECE) and transparent conflict logs.
          </p>
          <Link to="/fees">
            <Button variant="outline" size="sm" rightIcon={<ArrowRight size={14} />}>View Fee Schedule</Button>
          </Link>
        </Card>

        <Card padding="md">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '0.75rem' }}>
            <div style={{ padding: '0.5rem', backgroundColor: '#dcfce7', borderRadius: 'var(--radius-md)' }}>
              <CheckCircle2 size={20} color="#15803d" />
            </div>
            <div>
              <h3 style={{ fontSize: '1rem', fontWeight: 600 }}>Eligibility Checker</h3>
              <span style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>Guided Evaluation</span>
            </div>
          </div>
          <p style={{ fontSize: '0.85rem', color: 'var(--color-text-muted)', marginBottom: '1rem' }}>
            Validate your qualification, board, percentage, and entrance scores against official admission criteria.
          </p>
          <Link to="/eligibility">
            <Button variant="outline" size="sm" rightIcon={<ArrowRight size={14} />}>Check Eligibility</Button>
          </Link>
        </Card>
      </div>

      {/* Supported Schools Overview */}
      <Card padding="lg">
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1rem' }}>
          <Building size={20} color="var(--color-primary)" />
          <h2 style={{ fontSize: '1.25rem', fontWeight: 700 }}>Constituent Schools & Faculties</h2>
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '1rem' }}>
          {serviceInfo?.supported_schools.map((school) => (
            <div
              key={school}
              style={{
                padding: '1rem',
                borderRadius: 'var(--radius-md)',
                backgroundColor: 'var(--color-bg-app)',
                border: '1px solid var(--color-border)',
                display: 'flex',
                alignItems: 'center',
                gap: '0.75rem',
              }}
            >
              <GraduationCap size={20} color="var(--color-primary-light)" />
              <span style={{ fontWeight: 600, fontSize: '0.875rem' }}>{school}</span>
            </div>
          )) || <div>Loading school metadata...</div>}
        </div>
      </Card>
    </div>
  );
};

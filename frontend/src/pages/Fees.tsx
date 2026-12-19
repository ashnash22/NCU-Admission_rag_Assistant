import React, { useState } from 'react';
import {
  CreditCard,
  Award,
  RotateCcw,
  AlertTriangle,
  ShieldCheck,
  Building,
  HelpCircle,
  FileText
} from 'lucide-react';
import { Card } from '../components/Card';
import { Badge } from '../components/Badge';
import { Alert } from '../components/Alert';

const AUTHORITATIVE_FEES = [
  { programme: 'BTech Computer Science & Engineering (CSE)', tuition: 262000, development: 65500, fee: 327500, source: 'SOET Policy Table 15.1 (Page 13)' },
  { programme: 'BTech Electronics & Communication (ECE Semiconductor)', tuition: 329600, development: 82400, fee: 412000, source: 'SOET Policy Table 15.1 (Page 13)' },
  { programme: 'BTech Robotics & Artificial Intelligence', tuition: 262000, development: 65500, fee: 327500, source: 'SOET Policy Table 15.1 (Page 13)' },
  { programme: 'Bachelor of Computer Applications (BCA)', tuition: 132000, development: 33000, fee: 165000, source: 'SOET Policy Table 15.1 (Page 13)' },
  { programme: 'MTech Computer Science & Engineering', tuition: 152400, development: 38100, fee: 190500, source: 'SOET Policy Table 15.1 (Page 13)' },
  { programme: 'Master of Computer Applications (MCA)', tuition: 152400, development: 38100, fee: 190500, source: 'SOET Policy Table 15.1 (Page 13)' },
  { programme: 'Master of Business Administration (MBA)', tuition: 371200, development: 92800, fee: 464000, source: 'SOB Policy Table 14.1 (Page 8)' },
  { programme: 'Bachelor of Business Administration (BBA General)', tuition: 192800, development: 48200, fee: 241000, source: 'SOM Policy Table 14.1 (Page 10)' },
  { programme: 'BA (Hons) Psychology', tuition: 100000, development: 25000, fee: 125000, source: 'SOM Policy Table 14.1 (Page 10)' },
  { programme: 'BBA-LL.B (Hons) 5-Year Integrated', tuition: 170400, development: 42600, fee: 213000, source: 'SOL Policy Table 14.1 (Page 8)' },
  { programme: 'LL.B (3-Year)', tuition: 140000, development: 35000, fee: 175000, source: 'SOL Policy Table 14.1 (Page 8)' },
];

const SCHOLARSHIPS = [
  { criteria: '95% & above in 10+2 / Qualifying Exam', waiver: '100% Tuition Fee Waiver', seats: 'Limited merit quota' },
  { criteria: '90% to 94.99% in Qualifying Exam', waiver: '50% Tuition Fee Waiver', seats: 'Merit basis' },
  { criteria: '85% to 89.99% in Qualifying Exam', waiver: '25% Tuition Fee Waiver', seats: 'Merit basis' },
  { criteria: 'NCU Alumni / Sibling Concession', waiver: '10% Tuition Fee Concession', seats: 'Institutional continuity' },
  { criteria: 'Haryana Domicile Fee Concession', waiver: '25% to 100% Fee Concession', seats: 'Subject to state rules' },
];

const REFUND_TIERS = [
  { timeline: '15 days or more before formally notified last date', refund: '100% Refund', deduction: 'Maximum ₹1,000 as processing fee' },
  { timeline: 'Less than 15 days before formally notified last date', refund: '90% Refund', deduction: '10% deduction of total fees' },
  { timeline: '15 days or less after formally notified last date', refund: '80% Refund', deduction: '20% deduction of total fees' },
  { timeline: '30 days or less, but more than 15 days after last date', refund: '50% Refund', deduction: '50% deduction of total fees' },
  { timeline: 'More than 30 days after formally notified last date', refund: 'No Refund (0%)', deduction: '100% retention' },
];

export const Fees: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'fees' | 'scholarships' | 'refunds'>('fees');

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      <div>
        <h1 style={{ fontSize: '1.75rem', fontWeight: 800, color: 'var(--color-primary-dark)', letterSpacing: '-0.02em' }}>
          Fees, Scholarships & Institutional Refund Policies
        </h1>
        <p style={{ color: 'var(--color-text-muted)', fontSize: '0.9rem' }}>
          Authoritative annual tuition figures (Academic Session 2026-27), merit scholarship percentages, and UGC-compliant fee refund rules.
        </p>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '0.5rem', borderBottom: '1px solid var(--color-border)', paddingBottom: '0.5rem' }}>
        <button
          onClick={() => setActiveTab('fees')}
          style={{
            padding: '0.5rem 1rem',
            borderRadius: 'var(--radius-md)',
            fontWeight: 600,
            fontSize: '0.875rem',
            border: 'none',
            cursor: 'pointer',
            backgroundColor: activeTab === 'fees' ? 'var(--color-primary)' : 'transparent',
            color: activeTab === 'fees' ? '#fff' : 'var(--color-text-muted)',
          }}
        >
          Tuition Fee Schedule (2026-27)
        </button>
        <button
          onClick={() => setActiveTab('scholarships')}
          style={{
            padding: '0.5rem 1rem',
            borderRadius: 'var(--radius-md)',
            fontWeight: 600,
            fontSize: '0.875rem',
            border: 'none',
            cursor: 'pointer',
            backgroundColor: activeTab === 'scholarships' ? 'var(--color-primary)' : 'transparent',
            color: activeTab === 'scholarships' ? '#fff' : 'var(--color-text-muted)',
          }}
        >
          Merit Scholarships & Concessions
        </button>
        <button
          onClick={() => setActiveTab('refunds')}
          style={{
            padding: '0.5rem 1rem',
            borderRadius: 'var(--radius-md)',
            fontWeight: 600,
            fontSize: '0.875rem',
            border: 'none',
            cursor: 'pointer',
            backgroundColor: activeTab === 'refunds' ? 'var(--color-primary)' : 'transparent',
            color: activeTab === 'refunds' ? '#fff' : 'var(--color-text-muted)',
          }}
        >
          UGC Fee Refund Policy
        </button>
      </div>

      {/* Tab 1: Fees */}
      {activeTab === 'fees' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
          <Alert variant="info" title="Official 2026-27 Policy-Grounded Fee Schedule">
            All figures below are sourced exclusively from the four approved 2026-27 NCU Admission Policies (SOET, SOB, SOL, SOM&amp;LS) with verified Tuition + Development fee breakdowns and a refundable ₹10,000 caution money deposit.
          </Alert>

          <Card padding="none">
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.875rem' }}>
                <thead>
                  <tr style={{ backgroundColor: '#f8fafc', borderBottom: '2px solid var(--color-border)', textAlign: 'left' }}>
                    <th style={{ padding: '0.75rem 1rem' }}>Academic Programme</th>
                    <th style={{ padding: '0.75rem 1rem' }}>Tuition / Dev Breakdown</th>
                    <th style={{ padding: '0.75rem 1rem' }}>Total Annual Fee (INR)</th>
                    <th style={{ padding: '0.75rem 1rem' }}>Verification &amp; Source</th>
                  </tr>
                </thead>
                <tbody>
                  {AUTHORITATIVE_FEES.map((item, idx) => (
                    <tr key={idx} style={{ borderBottom: '1px solid var(--color-border)' }}>
                      <td style={{ padding: '0.75rem 1rem', fontWeight: 600, color: 'var(--color-primary-dark)' }}>
                        {item.programme}
                      </td>
                      <td style={{ padding: '0.75rem 1rem', fontSize: '0.8125rem', color: 'var(--color-text-muted)' }}>
                        Tuition: ₹{item.tuition.toLocaleString()} + Dev: ₹{item.development.toLocaleString()}
                      </td>
                      <td style={{ padding: '0.75rem 1rem', fontWeight: 700, color: '#15803d' }}>
                        ₹{item.fee.toLocaleString()}
                      </td>
                      <td style={{ padding: '0.75rem 1rem', fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>
                        <Badge variant="verified" size="sm" icon={<ShieldCheck size={12} />}>
                          {item.source}
                        </Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      )}

      {/* Tab 2: Scholarships */}
      {activeTab === 'scholarships' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
          <Alert variant="info" title="Merit Scholarship Verification">
            Scholarships are awarded during admission based on aggregate percentage in the qualifying examination. Continued eligibility requires maintaining minimum CGPA criteria in subsequent semesters.
          </Alert>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1rem' }}>
            {SCHOLARSHIPS.map((s, i) => (
              <Card key={i} padding="md" style={{ borderLeft: '4px solid var(--color-accent)' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem' }}>
                  <Award size={20} color="#b45309" />
                  <span style={{ fontWeight: 700, color: '#92400e', fontSize: '1rem' }}>{s.waiver}</span>
                </div>
                <div style={{ fontSize: '0.875rem', color: 'var(--color-text-main)', marginBottom: '0.5rem' }}>
                  <strong>Eligibility:</strong> {s.criteria}
                </div>
                <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>
                  <strong>Terms:</strong> {s.seats}
                </div>
              </Card>
            ))}
          </div>
        </div>
      )}

      {/* Tab 3: UGC Refund Policy */}
      {activeTab === 'refunds' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
          <Alert variant="info" title="UGC Guideline Compliance">
            NCU strictly enforces the University Grants Commission (UGC) Fee Refund Policy for higher educational institutions upon formal withdrawal of admission.
          </Alert>

          <Card padding="none">
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.875rem' }}>
                <thead>
                  <tr style={{ backgroundColor: '#f8fafc', borderBottom: '2px solid var(--color-border)', textAlign: 'left' }}>
                    <th style={{ padding: '0.75rem 1rem' }}>Withdrawal Timeline (Relative to Formally Notified Last Date)</th>
                    <th style={{ padding: '0.75rem 1rem' }}>Percentage Refund</th>
                    <th style={{ padding: '0.75rem 1rem' }}>Permissible Deduction</th>
                  </tr>
                </thead>
                <tbody>
                  {REFUND_TIERS.map((tier, idx) => (
                    <tr key={idx} style={{ borderBottom: '1px solid var(--color-border)' }}>
                      <td style={{ padding: '0.75rem 1rem', fontWeight: 600 }}>{tier.timeline}</td>
                      <td style={{ padding: '0.75rem 1rem', fontWeight: 700, color: idx === 0 ? '#15803d' : idx === 4 ? '#dc2626' : '#b45309' }}>
                        {tier.refund}
                      </td>
                      <td style={{ padding: '0.75rem 1rem', fontSize: '0.8125rem', color: 'var(--color-text-muted)' }}>
                        {tier.deduction}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      )}
    </div>
  );
};

import React from 'react';
import { FileCheck, CheckCircle2, AlertCircle, Clock, ShieldCheck, HelpCircle } from 'lucide-react';
import { Card } from '../components/Card';
import { Badge } from '../components/Badge';
import { Alert } from '../components/Alert';

const MANDATORY_DOCUMENTS = [
  { name: '10th Marksheet & Certificate', purpose: 'Proof of date of birth and secondary examination record' },
  { name: '12th (10+2) Marksheet & Certificate', purpose: 'Qualifying examination marks verification' },
  { name: 'Graduation Degree & Consolidated Marksheets', purpose: 'Required strictly for Master programmes (MBA, MTech)' },
  { name: 'National Entrance Test Scorecard', purpose: 'JEE Main, CUET, CLAT, CAT, or GATE scorecard (if applicable)' },
  { name: 'Transfer Certificate (TC) / Migration Certificate', purpose: 'Issued by the previous school, board, or university' },
  { name: 'Character Certificate', purpose: 'Issued by Head of the Institution last attended' },
  { name: 'Medical Fitness Certificate', purpose: 'Certified by a Registered Medical Practitioner' },
  { name: 'Passport Size Photographs', purpose: '5 recent color photographs with white background' },
  { name: 'AIU Equivalence Certificate', purpose: 'Mandatory strictly for Foreign Board candidates (IB / Cambridge)' },
];

const ADMISSION_STEPS = [
  { step: '01', title: 'Submit Online Application', desc: 'Register at the official NCU admissions portal and complete programme selection.' },
  { step: '02', title: 'Upload Verified Credentials', desc: 'Provide academic transcripts, qualifying entrance scores, and personal identity documents.' },
  { step: '03', title: 'Merit Assessment & Counseling', desc: 'Applications are evaluated against minimum criteria and entrance examination merit lists.' },
  { step: '04', title: 'Provisional Offer & Fee Deposit', desc: 'Secure admission by depositing semester tuition fees in accordance with the 2026-27 schedule.' },
  { step: '05', title: 'Physical Verification & Enrollment', desc: 'Verify original documents at the NCU Gurugram campus to finalize student enrollment.' },
];

export const Requirements: React.FC = () => {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      <div>
        <h1 style={{ fontSize: '1.75rem', fontWeight: 800, color: 'var(--color-primary-dark)', letterSpacing: '-0.02em' }}>
          Admission Requirements & Institutional Procedures
        </h1>
        <p style={{ color: 'var(--color-text-muted)', fontSize: '0.9rem' }}>
          Mandatory document verification checklist, application stages, and official policies for Academic Year 2026-27.
        </p>
      </div>

      {/* 5-Step Admission Roadmap */}
      <Card padding="lg">
        <h2 style={{ fontSize: '1.15rem', fontWeight: 700, color: 'var(--color-primary-dark)', marginBottom: '1rem' }}>
          Official 5-Step Admission Lifecycle
        </h2>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1rem' }}>
          {ADMISSION_STEPS.map((s) => (
            <div
              key={s.step}
              style={{
                padding: '1rem',
                borderRadius: 'var(--radius-md)',
                backgroundColor: 'var(--color-bg-app)',
                border: '1px solid var(--color-border)',
                display: 'flex',
                flexDirection: 'column',
                gap: '0.5rem',
              }}
            >
              <span style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--color-accent)' }}>
                {s.step}
              </span>
              <strong style={{ fontSize: '0.9rem', color: 'var(--color-text-main)' }}>{s.title}</strong>
              <p style={{ fontSize: '0.8rem', color: 'var(--color-text-muted)', lineHeight: 1.5 }}>
                {s.desc}
              </p>
            </div>
          ))}
        </div>
      </Card>

      {/* Mandatory Document Checklist */}
      <Card padding="lg">
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1rem' }}>
          <FileCheck size={20} color="var(--color-primary)" />
          <h2 style={{ fontSize: '1.15rem', fontWeight: 700, color: 'var(--color-primary-dark)' }}>
            Mandatory Documents for Verification
          </h2>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '1rem' }}>
          {MANDATORY_DOCUMENTS.map((doc, idx) => (
            <div
              key={idx}
              style={{
                padding: '0.875rem',
                borderRadius: 'var(--radius-md)',
                border: '1px solid var(--color-border)',
                display: 'flex',
                alignItems: 'flex-start',
                gap: '0.75rem',
              }}
            >
              <CheckCircle2 size={18} color="#16a34a" style={{ flexShrink: 0, marginTop: '2px' }} />
              <div>
                <strong style={{ fontSize: '0.875rem', color: 'var(--color-text-main)' }}>{doc.name}</strong>
                <p style={{ fontSize: '0.775rem', color: 'var(--color-text-muted)', marginTop: '2px' }}>
                  {doc.purpose}
                </p>
              </div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
};

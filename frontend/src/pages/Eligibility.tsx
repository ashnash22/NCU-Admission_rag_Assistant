import React, { useState } from 'react';
import { CheckCircle2, AlertCircle, HelpCircle, ArrowRight, ShieldCheck, GraduationCap } from 'lucide-react';
import { Card } from '../components/Card';
import { Button } from '../components/Button';
import { Alert } from '../components/Alert';
import { Badge } from '../components/Badge';

export const Eligibility: React.FC = () => {
  const [programme, setProgramme] = useState('btech-cse');
  const [board, setBoard] = useState('CBSE');
  const [stream, setStream] = useState('PCM');
  const [percentage, setPercentage] = useState('');
  const [examName, setExamName] = useState('JEE Main');
  const [examScore, setExamScore] = useState('');
  const [evalResult, setEvalResult] = useState<{
    status: 'MEETS' | 'NOT_MET' | 'INSUFFICIENT';
    title: string;
    description: string;
    accepted_exams: string[];
  } | null>(null);

  const handleEvaluate = (e: React.FormEvent) => {
    e.preventDefault();
    const pct = parseFloat(percentage);

    if (isNaN(pct) || pct <= 0) {
      setEvalResult({
        status: 'INSUFFICIENT',
        title: 'Insufficient Academic Information',
        description: 'Please enter a valid aggregate percentage from your 10+2 or qualifying examination.',
        accepted_exams: [],
      });
      return;
    }

    if (programme === 'btech-cse' || programme === 'btech-ece') {
      if (stream !== 'PCM') {
        setEvalResult({
          status: 'NOT_MET',
          title: 'Mandatory Subject Combination Not Satisfied',
          description: 'BTech admissions strictly require Physics, Mathematics, and Chemistry/CS in 10+2.',
          accepted_exams: ['JEE Main', 'CUET-UG', 'NCU Entrance Test'],
        });
      } else if (pct < 50) {
        setEvalResult({
          status: 'NOT_MET',
          title: 'Minimum Percentage Not Met',
          description: 'Documented minimum requirement for BTech is 50% aggregate marks in 10+2 with PCM.',
          accepted_exams: ['JEE Main', 'CUET-UG', 'NCU Entrance Test'],
        });
      } else {
        setEvalResult({
          status: 'MEETS',
          title: 'Meets Documented Eligibility Criteria',
          description: 'Your 10+2 percentage and PCM subject combination meet the official NCU eligibility criteria. Note: JEE Main is NOT mandatory; candidates can also qualify via CUET-UG or NCU Entrance Test.',
          accepted_exams: ['JEE Main', 'CUET-UG', 'NCU Entrance Test'],
        });
      }
    } else if (programme === 'bba-llb') {
      if (pct < 50) {
        setEvalResult({
          status: 'NOT_MET',
          title: 'Minimum Aggregate Requirement Not Met',
          description: 'BBA-LL.B (Hons) requires at least 50% aggregate marks in 10+2.',
          accepted_exams: ['CLAT', 'LSAT-India', 'CUET-UG', 'AILET', 'NCU Law Test'],
        });
      } else {
        setEvalResult({
          status: 'MEETS',
          title: 'Meets Documented Eligibility Criteria',
          description: 'Your aggregate percentage satisfies the academic criteria. Recognized entrance exams include CLAT, LSAT-India, AILET, CUET-UG, and NCU Entrance Test.',
          accepted_exams: ['CLAT', 'LSAT-India', 'CUET-UG', 'AILET', 'NCU Law Test'],
        });
      }
    } else if (programme === 'mba') {
      if (pct < 50) {
        setEvalResult({
          status: 'NOT_MET',
          title: 'Graduation Minimum Requirement Not Met',
          description: 'MBA requires minimum 50% aggregate marks in graduation.',
          accepted_exams: ['CAT', 'MAT', 'XAT', 'GMAT', 'CMAT', 'NMAT', 'CUET-PG', 'NCU Test'],
        });
      } else {
        setEvalResult({
          status: 'MEETS',
          title: 'Meets Documented Eligibility Criteria',
          description: 'Satisfies bachelor degree requirement. Recognized entrance exams include CAT, MAT, XAT, GMAT, CMAT, NMAT, CUET-PG, and NCU Entrance Test.',
          accepted_exams: ['CAT', 'MAT', 'XAT', 'GMAT', 'CMAT', 'NMAT', 'CUET-PG', 'NCU Test'],
        });
      }
    } else {
      if (pct >= 50) {
        setEvalResult({
          status: 'MEETS',
          title: 'Meets General Eligibility Criteria',
          description: 'Your qualifications satisfy the documented baseline requirement of 50% aggregate marks.',
          accepted_exams: ['CUET-UG', 'Merit-Based'],
        });
      } else {
        setEvalResult({
          status: 'NOT_MET',
          title: 'Below 50% Benchmark',
          description: 'Documented admission policies require minimum 50% in qualifying examinations.',
          accepted_exams: ['Merit-Based'],
        });
      }
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem', maxWidth: '900px' }}>
      <div>
        <h1 style={{ fontSize: '1.75rem', fontWeight: 800, color: 'var(--color-primary-dark)', letterSpacing: '-0.02em' }}>
          Interactive Eligibility Checker
        </h1>
        <p style={{ color: 'var(--color-text-muted)', fontSize: '0.9rem' }}>
          Evaluate your qualifications against official NCU admission ordinances. No unofficial predictions — evaluation is strictly deterministic.
        </p>
      </div>

      <Card padding="lg">
        <form onSubmit={handleEvaluate} style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '1rem' }}>
            <div>
              <label style={{ display: 'block', fontWeight: 600, fontSize: '0.875rem', marginBottom: '0.35rem' }}>
                Target Programme:
              </label>
              <select
                value={programme}
                onChange={(e) => setProgramme(e.target.value)}
                style={{ width: '100%', padding: '0.5rem', borderRadius: 'var(--radius-md)', border: '1px solid var(--color-border)', backgroundColor: '#fff' }}
              >
                <option value="btech-cse">BTech Computer Science & Engineering</option>
                <option value="btech-ece">BTech Electronics & Communication</option>
                <option value="bba-llb">BBA-LL.B (Hons) 5-Year Integrated</option>
                <option value="mba">Master of Business Administration (MBA)</option>
                <option value="bca">Bachelor of Computer Applications (BCA)</option>
                <option value="bba">Bachelor of Business Administration (BBA)</option>
                <option value="ba-psychology">BA (Hons) Psychology</option>
              </select>
            </div>

            <div>
              <label style={{ display: 'block', fontWeight: 600, fontSize: '0.875rem', marginBottom: '0.35rem' }}>
                Recognized Board / University:
              </label>
              <select
                value={board}
                onChange={(e) => setBoard(e.target.value)}
                style={{ width: '100%', padding: '0.5rem', borderRadius: 'var(--radius-md)', border: '1px solid var(--color-border)', backgroundColor: '#fff' }}
              >
                <option value="CBSE">Central Board of Secondary Education (CBSE)</option>
                <option value="ICSE">Council for Indian School Certificate (CISCE / ISC)</option>
                <option value="Haryana">Haryana Board of School Education</option>
                <option value="State">Other State Recognized Board</option>
                <option value="Foreign">Foreign Board (IB / Cambridge - AIU certificate required)</option>
              </select>
            </div>

            <div>
              <label style={{ display: 'block', fontWeight: 600, fontSize: '0.875rem', marginBottom: '0.35rem' }}>
                Subject Combination:
              </label>
              <select
                value={stream}
                onChange={(e) => setStream(e.target.value)}
                style={{ width: '100%', padding: '0.5rem', borderRadius: 'var(--radius-md)', border: '1px solid var(--color-border)', backgroundColor: '#fff' }}
              >
                <option value="PCM">Physics, Chemistry, Mathematics (PCM)</option>
                <option value="PCB">Physics, Chemistry, Biology (PCB)</option>
                <option value="Commerce">Commerce with Mathematics</option>
                <option value="Arts">Humanities / Arts</option>
                <option value="Graduation">Graduation in Any Stream (for PG)</option>
              </select>
            </div>

            <div>
              <label style={{ display: 'block', fontWeight: 600, fontSize: '0.875rem', marginBottom: '0.35rem' }}>
                Qualifying Examination Marks / Percentage:
              </label>
              <input
                type="number"
                step="0.1"
                min="0"
                max="100"
                value={percentage}
                onChange={(e) => setPercentage(e.target.value)}
                placeholder="e.g. 78.5"
                required
                style={{ width: '100%', padding: '0.5rem', borderRadius: 'var(--radius-md)', border: '1px solid var(--color-border)' }}
              />
            </div>

            <div>
              <label style={{ display: 'block', fontWeight: 600, fontSize: '0.875rem', marginBottom: '0.35rem' }}>
                Entrance Examination:
              </label>
              <select
                value={examName}
                onChange={(e) => setExamName(e.target.value)}
                style={{ width: '100%', padding: '0.5rem', borderRadius: 'var(--radius-md)', border: '1px solid var(--color-border)', backgroundColor: '#fff' }}
              >
                <option value="JEE Main">JEE Main</option>
                <option value="CUET-UG">CUET-UG</option>
                <option value="CLAT">CLAT / LSAT-India</option>
                <option value="CAT">CAT / MAT / CMAT</option>
                <option value="NCU Test">NCU Entrance Test</option>
                <option value="None">None (Merit Basis)</option>
              </select>
            </div>

            <div>
              <label style={{ display: 'block', fontWeight: 600, fontSize: '0.875rem', marginBottom: '0.35rem' }}>
                Entrance Score / Percentile (Optional):
              </label>
              <input
                type="text"
                value={examScore}
                onChange={(e) => setExamScore(e.target.value)}
                placeholder="e.g. 84.2 Percentile"
                style={{ width: '100%', padding: '0.5rem', borderRadius: 'var(--radius-md)', border: '1px solid var(--color-border)' }}
              />
            </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '0.5rem' }}>
            <Button type="submit" variant="primary" rightIcon={<ArrowRight size={16} />}>
              Evaluate Documented Eligibility
            </Button>
          </div>
        </form>
      </Card>

      {/* Evaluation Result */}
      {evalResult && (
        <Card padding="lg" style={{ borderLeft: evalResult.status === 'MEETS' ? '5px solid #16a34a' : '5px solid #dc2626' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem' }}>
            {evalResult.status === 'MEETS' ? (
              <CheckCircle2 size={24} color="#16a34a" />
            ) : (
              <AlertCircle size={24} color="#dc2626" />
            )}
            <h3 style={{ fontSize: '1.15rem', fontWeight: 700, color: 'var(--color-primary-dark)' }}>
              {evalResult.title}
            </h3>
          </div>

          <p style={{ fontSize: '0.9rem', color: 'var(--color-text-muted)', lineHeight: 1.6, marginBottom: '0.75rem' }}>
            {evalResult.description}
          </p>

          {evalResult.accepted_exams.length > 0 && (
            <div>
              <strong style={{ fontSize: '0.8125rem' }}>Officially Accepted Entrance Options:</strong>
              <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', marginTop: '0.35rem' }}>
                {evalResult.accepted_exams.map((ex) => (
                  <Badge key={ex} variant="neutral">{ex}</Badge>
                ))}
              </div>
            </div>
          )}

          <div style={{ marginTop: '1rem', fontSize: '0.75rem', color: 'var(--color-text-muted)', borderTop: '1px solid var(--color-border)', paddingTop: '0.5rem' }}>
            * Disclaimer: This evaluation is generated from published eligibility guidelines. Official seat confirmation is contingent upon physical verification of original marksheets and certificates by the University Admission Committee.
          </div>
        </Card>
      )}
    </div>
  );
};

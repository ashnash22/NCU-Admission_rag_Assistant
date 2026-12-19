import React, { useState, useEffect, useMemo } from 'react';
import {
  Search,
  Filter,
  Layers,
  GraduationCap,
  Clock,
  CreditCard,
  CheckCircle2,
  AlertTriangle,
  ArrowRight,
  X,
  FileCheck,
  ShieldCheck
} from 'lucide-react';
import { Card } from '../components/Card';
import { Button } from '../components/Button';
import { Badge } from '../components/Badge';
import { Modal } from '../components/Modal';
import { api } from '../services/api';
import { Programme } from '../types';

// Fallback authoritative catalogue aligned with the 4 approved 2026-27 admission policies
const DEFAULT_PROGRAMMES: Programme[] = [
  {
    id: 'btech-cse',
    name: 'BTech Computer Science & Engineering',
    school: 'School of Engineering and Technology (SOET)',
    degree_level: 'UG',
    duration_years: 4,
    annual_fee_inr: 327500,
    historical_fees: [],
    eligibility_summary: 'Minimum 50% aggregate marks in 10+2 with Physics, Mathematics and Chemistry/CS.',
    accepted_exams: ['JEE Main', 'CUET-UG', 'NCU Entrance Test'],
    intake: '400 seats (SOET Admission Policy Table 2.1)',
    has_conflict: false,
  },
  {
    id: 'btech-ece',
    name: 'BTech Electronics & Communication Engineering',
    school: 'School of Engineering and Technology (SOET)',
    degree_level: 'UG',
    duration_years: 4,
    annual_fee_inr: 412000,
    historical_fees: [],
    eligibility_summary: 'Minimum 50% in 10+2 with PCM subjects from recognized board.',
    accepted_exams: ['JEE Main', 'CUET-UG', 'NCU Entrance Test'],
    intake: '30 seats (SOET Admission Policy Table 2.1)',
    has_conflict: false,
  },
  {
    id: 'bba-llb',
    name: 'BBA-LL.B (Hons) Integrated Law',
    school: 'School of Law (SOL)',
    degree_level: 'Integrated',
    duration_years: 5,
    annual_fee_inr: 213000,
    historical_fees: [],
    eligibility_summary: '10+2 examination in any stream with minimum 50% aggregate marks.',
    accepted_exams: ['CLAT', 'LSAT-India', 'CUET-UG', 'AILET'],
    intake: '100 seats (SOL Admission Policy Table 2.1)',
    has_conflict: false,
  },
  {
    id: 'mba',
    name: 'Master of Business Administration (MBA)',
    school: 'School of Business (SOB)',
    degree_level: 'PG',
    duration_years: 2,
    annual_fee_inr: 464000,
    historical_fees: [],
    eligibility_summary: 'Bachelor degree in any discipline with minimum 50% aggregate marks.',
    accepted_exams: ['CAT', 'MAT', 'XAT', 'GMAT', 'CMAT', 'NMAT', 'CUET-PG'],
    intake: '120 seats (SOB Admission Policy Table 2.1)',
    has_conflict: false,
  },
  {
    id: 'bca',
    name: 'Bachelor of Computer Applications (BCA)',
    school: 'School of Engineering and Technology (SOET)',
    degree_level: 'UG',
    duration_years: 3,
    annual_fee_inr: 165000,
    eligibility_summary: '10+2 examination with minimum 50% marks having English and Mathematics.',
    accepted_exams: ['CUET-UG', 'Merit-Based (10+2)'],
    intake: '60 seats (SOET Admission Policy Table 2.3)',
    has_conflict: false,
  },
  {
    id: 'bba',
    name: 'Bachelor of Business Administration (BBA)',
    school: 'School of Management and Liberal Studies (SOM)',
    degree_level: 'UG',
    duration_years: 3,
    annual_fee_inr: 241000,
    eligibility_summary: '10+2 in any stream with minimum 50% aggregate marks.',
    accepted_exams: ['CUET-UG', 'Merit-Based'],
    intake: '60 seats General / 120 Total (SOM Admission Policy Table 2.1)',
    has_conflict: false,
  },
  {
    id: 'ba-psychology',
    name: 'BA (Hons) Psychology',
    school: 'School of Management and Liberal Studies (SOM)',
    degree_level: 'UG',
    duration_years: 3,
    annual_fee_inr: 125000,
    eligibility_summary: '10+2 in any stream from recognized board with 50% marks.',
    accepted_exams: ['CUET-UG', 'Merit-Based'],
    intake: '20 seats (SOM Admission Policy Table 2.1)',
    has_conflict: false,
  },
  {
    id: 'mtech-cse',
    name: 'MTech Computer Science & Engineering',
    school: 'School of Engineering and Technology (SOET)',
    degree_level: 'PG',
    duration_years: 2,
    annual_fee_inr: 190500,
    eligibility_summary: 'BTech/BE in CSE/IT or MCA/MSc CS with minimum 55% marks.',
    accepted_exams: ['GATE', 'CUET-PG', 'NCU Entrance Test'],
    intake: '20 seats (SOET Admission Policy Table 2.2)',
    has_conflict: false,
  },
];

export const Programmes: React.FC = () => {
  const [programmes, setProgrammes] = useState<Programme[]>(DEFAULT_PROGRAMMES);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedSchool, setSelectedSchool] = useState('ALL');
  const [selectedLevel, setSelectedLevel] = useState('ALL');
  const [comparisonList, setComparisonList] = useState<Programme[]>([]);
  const [detailModalProg, setDetailModalProg] = useState<Programme | null>(null);
  const [isCompareOpen, setIsCompareOpen] = useState(false);

  useEffect(() => {
    api.getProgrammes()
      .then((res) => {
        if (res.programmes && res.programmes.length > 0) {
          setProgrammes(res.programmes);
        }
      })
      .catch(() => {
        // Fallback already preloaded
      });
  }, []);

  const filteredProgrammes = useMemo(() => {
    return programmes.filter((prog) => {
      const matchesSearch =
        prog.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        prog.eligibility_summary.toLowerCase().includes(searchQuery.toLowerCase()) ||
        prog.school.toLowerCase().includes(searchQuery.toLowerCase());

      const matchesSchool =
        selectedSchool === 'ALL' || prog.school.toLowerCase().includes(selectedSchool.toLowerCase());

      const matchesLevel = selectedLevel === 'ALL' || prog.degree_level === selectedLevel;

      return matchesSearch && matchesSchool && matchesLevel;
    });
  }, [programmes, searchQuery, selectedSchool, selectedLevel]);

  const toggleCompare = (prog: Programme) => {
    if (comparisonList.some((p) => p.id === prog.id)) {
      setComparisonList((prev) => prev.filter((p) => p.id !== prog.id));
    } else {
      if (comparisonList.length >= 3) {
        alert('You can compare a maximum of 3 programmes simultaneously.');
        return;
      }
      setComparisonList((prev) => [...prev, prog]);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      {/* Header & Filter Controls */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
        <div>
          <h1 style={{ fontSize: '1.75rem', fontWeight: 800, color: 'var(--color-primary-dark)', letterSpacing: '-0.02em' }}>
            Academic Programmes & Degree Catalogue
          </h1>
          <p style={{ color: 'var(--color-text-muted)', fontSize: '0.9rem' }}>
            Official curricula, seat intakes, entrance exam eligibility, and authoritative fee structures across NCU schools.
          </p>
        </div>

        {/* Filter Bar */}
        <Card padding="md" style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', alignItems: 'center' }}>
          <div style={{ flex: '1 1 240px', position: 'relative' }}>
            <Search size={16} color="var(--color-text-muted)" style={{ position: 'absolute', left: '10px', top: '11px' }} />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search by programme name, exam, or keyword..."
              style={{
                width: '100%',
                padding: '0.5rem 0.5rem 0.5rem 2.25rem',
                borderRadius: 'var(--radius-md)',
                border: '1px solid var(--color-border)',
                fontSize: '0.875rem',
              }}
            />
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Filter size={16} color="var(--color-text-muted)" />
            <select
              value={selectedSchool}
              onChange={(e) => setSelectedSchool(e.target.value)}
              style={{
                padding: '0.5rem',
                borderRadius: 'var(--radius-md)',
                border: '1px solid var(--color-border)',
                fontSize: '0.875rem',
                backgroundColor: '#fff',
              }}
            >
              <option value="ALL">All Schools</option>
              <option value="SOET">School of Engineering (SOET)</option>
              <option value="SOM">School of Management (SOM)</option>
              <option value="SOL">School of Law (SOL)</option>
            </select>
          </div>

          <div>
            <select
              value={selectedLevel}
              onChange={(e) => setSelectedLevel(e.target.value)}
              style={{
                padding: '0.5rem',
                borderRadius: 'var(--radius-md)',
                border: '1px solid var(--color-border)',
                fontSize: '0.875rem',
                backgroundColor: '#fff',
              }}
            >
              <option value="ALL">All Degree Levels</option>
              <option value="UG">Undergraduate (UG)</option>
              <option value="PG">Postgraduate (PG)</option>
              <option value="Integrated">5-Year Integrated</option>
            </select>
          </div>

          {comparisonList.length > 0 && (
            <div style={{ marginLeft: 'auto' }}>
              <Button
                variant="gold"
                size="sm"
                onClick={() => setIsCompareOpen(true)}
                leftIcon={<Layers size={15} />}
              >
                Compare ({comparisonList.length}) Selected
              </Button>
            </div>
          )}
        </Card>
      </div>

      {/* Programme Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: '1.25rem' }}>
        {filteredProgrammes.map((prog) => {
          const isComparing = comparisonList.some((p) => p.id === prog.id);

          return (
            <Card
              key={prog.id}
              padding="lg"
              style={{
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'space-between',
                transition: 'transform 0.15s ease, box-shadow 0.15s ease',
              }}
            >
              <div>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
                  <Badge variant="primary" size="sm">{prog.degree_level}</Badge>
                  {prog.has_conflict && (
                    <Badge variant="conflict" size="sm" icon={<AlertTriangle size={11} />}>
                      Fee Discrepancy Resolved
                    </Badge>
                  )}
                </div>

                <h3 style={{ fontSize: '1.15rem', fontWeight: 700, color: 'var(--color-primary-dark)', marginBottom: '0.35rem' }}>
                  {prog.name}
                </h3>
                <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)', marginBottom: '0.75rem' }}>
                  {prog.school}
                </div>

                <div style={{ display: 'flex', gap: '1rem', marginBottom: '0.75rem', fontSize: '0.8125rem' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.3rem' }}>
                    <Clock size={14} color="var(--color-primary)" />
                    <span>{prog.duration_years} Years</span>
                  </div>
                  {prog.annual_fee_inr && (
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.3rem', fontWeight: 700, color: '#15803d' }}>
                      <CreditCard size={14} />
                      <span>₹{prog.annual_fee_inr.toLocaleString()} / yr</span>
                    </div>
                  )}
                </div>

                <p style={{ fontSize: '0.825rem', color: 'var(--color-text-muted)', lineHeight: 1.5, marginBottom: '0.75rem' }}>
                  {prog.eligibility_summary}
                </p>

                {prog.accepted_exams && (
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.35rem', marginBottom: '1rem' }}>
                    {prog.accepted_exams.map((exam) => (
                      <span
                        key={exam}
                        style={{
                          fontSize: '0.6875rem',
                          padding: '2px 6px',
                          borderRadius: '4px',
                          backgroundColor: '#f1f5f9',
                          color: '#334155',
                          fontWeight: 500,
                        }}
                      >
                        {exam}
                      </span>
                    ))}
                  </div>
                )}
              </div>

              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderTop: '1px solid var(--color-border)', paddingTop: '0.75rem' }}>
                <Button variant="ghost" size="sm" onClick={() => setDetailModalProg(prog)}>
                  View Details
                </Button>
                <button
                  onClick={() => toggleCompare(prog)}
                  style={{
                    fontSize: '0.75rem',
                    fontWeight: 600,
                    padding: '0.35rem 0.65rem',
                    borderRadius: 'var(--radius-sm)',
                    border: isComparing ? '1px solid var(--color-accent)' : '1px solid var(--color-border)',
                    backgroundColor: isComparing ? '#fef3c7' : '#ffffff',
                    color: isComparing ? '#92400e' : 'var(--color-text-muted)',
                    cursor: 'pointer',
                  }}
                >
                  {isComparing ? '✓ Selected' : '+ Compare'}
                </button>
              </div>
            </Card>
          );
        })}
      </div>

      {/* Programme Detail Modal */}
      {detailModalProg && (
        <Modal
          isOpen={Boolean(detailModalProg)}
          onClose={() => setDetailModalProg(null)}
          title={detailModalProg.name}
        >
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', fontSize: '0.875rem' }}>
            <div>
              <strong>Constituent School:</strong> {detailModalProg.school}
            </div>
            <div>
              <strong>Standard Duration:</strong> {detailModalProg.duration_years} Years ({detailModalProg.degree_level})
            </div>
            {detailModalProg.annual_fee_inr && (
              <div style={{ padding: '0.75rem', backgroundColor: '#f0fdf4', borderRadius: 'var(--radius-md)', border: '1px solid #bbf7d0' }}>
                <div style={{ color: '#166534', fontWeight: 700, fontSize: '1rem' }}>
                  Authoritative Annual Tuition Fee: ₹{detailModalProg.annual_fee_inr.toLocaleString()}
                </div>
                <div style={{ fontSize: '0.75rem', color: '#15803d' }}>
                  Reconciled Standard for Academic Year 2026-27
                </div>
              </div>
            )}
            {detailModalProg.intake && (
              <div>
                <strong>Intake / Available Capacity:</strong> {detailModalProg.intake}
              </div>
            )}
            <div>
              <strong>Documented Eligibility Criteria:</strong>
              <p style={{ marginTop: '0.25rem', color: 'var(--color-text-muted)', lineHeight: 1.5 }}>
                {detailModalProg.eligibility_summary}
              </p>
            </div>
            <div>
              <strong>Recognized National & Institutional Entrance Tests:</strong>
              <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', marginTop: '0.35rem' }}>
                {detailModalProg.accepted_exams?.map((ex) => (
                  <Badge key={ex} variant="neutral">{ex}</Badge>
                ))}
              </div>
            </div>
            {detailModalProg.historical_fees && (
              <div style={{ marginTop: '0.5rem', padding: '0.75rem', backgroundColor: '#fffbeb', borderRadius: 'var(--radius-md)', border: '1px solid #fde68a' }}>
                <div style={{ fontWeight: 700, color: '#92400e', marginBottom: '0.25rem' }}>
                  Historical Discrepant Records (Transparency Log):
                </div>
                {detailModalProg.historical_fees.map((hf, i) => (
                  <div key={i} style={{ fontSize: '0.75rem', color: '#78350f' }}>
                    • {hf.source}: ₹{hf.amount.toLocaleString()} ({hf.year})
                  </div>
                ))}
              </div>
            )}
          </div>
        </Modal>
      )}

      {/* Side-by-Side Comparison Modal */}
      {isCompareOpen && (
        <Modal
          isOpen={isCompareOpen}
          onClose={() => setIsCompareOpen(false)}
          title={`Programme Comparison Matrix (${comparisonList.length} Selected)`}
        >
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.8125rem' }}>
              <thead>
                <tr style={{ borderBottom: '2px solid var(--color-border)', textAlign: 'left' }}>
                  <th style={{ padding: '0.5rem', width: '120px' }}>Attribute</th>
                  {comparisonList.map((p) => (
                    <th key={p.id} style={{ padding: '0.5rem', color: 'var(--color-primary-dark)' }}>
                      {p.name}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                <tr style={{ borderBottom: '1px solid var(--color-border)' }}>
                  <td style={{ fontWeight: 600, padding: '0.5rem' }}>School</td>
                  {comparisonList.map((p) => (
                    <td key={p.id} style={{ padding: '0.5rem' }}>{p.school}</td>
                  ))}
                </tr>
                <tr style={{ borderBottom: '1px solid var(--color-border)' }}>
                  <td style={{ fontWeight: 600, padding: '0.5rem' }}>Degree / Duration</td>
                  {comparisonList.map((p) => (
                    <td key={p.id} style={{ padding: '0.5rem' }}>{p.degree_level} ({p.duration_years} Years)</td>
                  ))}
                </tr>
                <tr style={{ borderBottom: '1px solid var(--color-border)' }}>
                  <td style={{ fontWeight: 600, padding: '0.5rem' }}>Annual Fee</td>
                  {comparisonList.map((p) => (
                    <td key={p.id} style={{ padding: '0.5rem', fontWeight: 700, color: '#15803d' }}>
                      {p.annual_fee_inr ? `₹${p.annual_fee_inr.toLocaleString()}` : 'N/A'}
                    </td>
                  ))}
                </tr>
                <tr style={{ borderBottom: '1px solid var(--color-border)' }}>
                  <td style={{ fontWeight: 600, padding: '0.5rem' }}>Eligibility</td>
                  {comparisonList.map((p) => (
                    <td key={p.id} style={{ padding: '0.5rem', color: 'var(--color-text-muted)' }}>{p.eligibility_summary}</td>
                  ))}
                </tr>
                <tr style={{ borderBottom: '1px solid var(--color-border)' }}>
                  <td style={{ fontWeight: 600, padding: '0.5rem' }}>Entrance Tests</td>
                  {comparisonList.map((p) => (
                    <td key={p.id} style={{ padding: '0.5rem' }}>{p.accepted_exams?.join(', ')}</td>
                  ))}
                </tr>
              </tbody>
            </table>
          </div>
          <div style={{ marginTop: '1rem', display: 'flex', justifyContent: 'flex-end' }}>
            <Button variant="outline" size="sm" onClick={() => setComparisonList([])}>
              Clear Comparison
            </Button>
          </div>
        </Modal>
      )}
    </div>
  );
};

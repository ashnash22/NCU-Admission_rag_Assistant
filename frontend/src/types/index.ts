/**
 * types/index.ts — Complete TypeScript interfaces matching backend models.
 */

export type UserRole = 'APPLICANT' | 'ADMISSIONS_OFFICER' | 'ADMINISTRATOR' | 'REVIEWER';

export interface Citation {
  source_file: string;
  section?: string;
  page?: number | string;
  academic_year?: string;
  chunk_id?: string;
  programme?: string;
  snippet?: string;
}

export interface DiscrepantSource {
  source_name: string;
  value: string | number;
  academic_year?: string;
}

export interface Conflict {
  field_name: string;
  programme: string;
  source_a: DiscrepantSource;
  source_b: DiscrepantSource;
  nature_of_conflict?: string;
  authoritative_resolution?: string | {
    decision: string;
    reconciled_standard?: any;
    source?: string;
  };
}

export interface QueryResponse {
  query: string;
  answer: string;
  category?: string;
  citations: Citation[];
  conflicts: Conflict[];
  abstained: boolean;
  abstention_reason?: string;
  grounding_score?: number;
  latency_ms?: number;
  model_used?: string;
  provider_used?: string;
}

export interface ConversationResponse extends QueryResponse {
  session_id: string;
  turn_count: number;
  active_programme?: string | null;
}

export interface ChatMessage {
  id: string;
  sender: 'user' | 'assistant';
  text: string;
  timestamp: string;
  citations?: Citation[];
  conflicts?: Conflict[];
  abstained?: boolean;
  abstention_reason?: string;
  latency_ms?: number;
  grounding_score?: number;
  feedback?: 'positive' | 'negative' | null;
}

export interface Programme {
  id: string;
  name: string;
  school: string;
  degree_level: 'UG' | 'PG' | 'Integrated' | 'Doctoral';
  duration_years: number;
  annual_fee_inr?: number;
  historical_fees?: { source: string; amount: number; year: string }[];
  eligibility_summary: string;
  accepted_exams: string[];
  intake?: string | number;
  intake_note?: string;
  has_conflict: boolean;
}

export interface ServiceInfo {
  name: string;
  institution: string;
  version: string;
  supported_schools: string[];
  endpoints: { method: string; path: string; description: string }[];
}

export interface HealthStatus {
  status: string;
  uptime_seconds: number;
  timestamp: string;
  subsystems: Record<string, string>;
}

export interface OperationalMetrics {
  total_requests: number;
  active_sessions: number;
  latency_p50_ms: number;
  latency_p95_ms: number;
  latency_p99_ms: number;
  throughput_rps: number;
}

export interface AuditEvent {
  timestamp: string;
  event_type: string;
  client_ip: string;
  role: string;
  endpoint?: string;
  details?: Record<string, any>;
}

export interface SourceConflictRecord {
  conflict_id: string;
  field_name: string;
  programme: string;
  source_a: DiscrepantSource;
  source_b: DiscrepantSource;
  authoritative_resolution: {
    decision: string;
    authoritative_value: any;
    resolution_note: string;
  };
}

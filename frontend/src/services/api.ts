/**
 * services/api.ts — Centralized API Client with Timeout, Error Handling & Session Management.
 */

import {
  QueryResponse,
  ConversationResponse,
  HealthStatus,
  ServiceInfo,
  OperationalMetrics,
  AuditEvent,
  SourceConflictRecord,
  Programme
} from '../types';

const API_BASE = import.meta.env.VITE_API_BASE || '';
// 45 seconds: aligned with backend budget (BGE-M3 embedding ~3s + 2 retries * up to 20s timeout)
const REQUEST_TIMEOUT_MS = 45000;

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

async function fetchWithTimeout(url: string, options: RequestInit = {}): Promise<Response> {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  const apiKey = sessionStorage.getItem('ncu_api_key') || '';

  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string> || {}),
  };
  if (apiKey) {
    headers['X-API-Key'] = apiKey;
  }

  try {
    const res = await fetch(url, {
      ...options,
      headers,
      signal: controller.signal,
    });
    clearTimeout(timeoutId);
    return res;
  } catch (err: any) {
    clearTimeout(timeoutId);
    if (err.name === 'AbortError') {
      throw new ApiError('Request timed out after 45 seconds', 408);
    }
    throw new ApiError(err.message || 'Network connection failed', 0);
  }
}

export const api = {
  async getHealth(): Promise<HealthStatus> {
    const res = await fetchWithTimeout(`${API_BASE}/health`);
    if (!res.ok) throw new ApiError(`Health check failed: ${res.statusText}`, res.status);
    return res.json();
  },

  async whoami(overrideKey?: string): Promise<{ role: string; authenticated: boolean }> {
    const headers: Record<string, string> = {};
    if (overrideKey !== undefined) {
      headers['X-API-Key'] = overrideKey;
    }
    const res = await fetchWithTimeout(`${API_BASE}/api/v1/auth/whoami`, { headers });
    if (!res.ok) throw new ApiError(`Auth check failed: ${res.statusText}`, res.status);
    return res.json();
  },

  async getInfo(): Promise<ServiceInfo> {
    const res = await fetchWithTimeout(`${API_BASE}/api/v1/info`);
    if (!res.ok) throw new ApiError(`Info fetch failed: ${res.statusText}`, res.status);
    return res.json();
  },

  async getMetrics(): Promise<OperationalMetrics> {
    const res = await fetchWithTimeout(`${API_BASE}/api/v1/metrics`);
    if (!res.ok) throw new ApiError(`Metrics fetch failed: ${res.statusText}`, res.status);
    return res.json();
  },

  async query(queryText: string, programme?: string): Promise<QueryResponse> {
    const res = await fetchWithTimeout(`${API_BASE}/api/v1/query`, {
      method: 'POST',
      body: JSON.stringify({ query: queryText, programme }),
    });
    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new ApiError(errData.error || errData.message || `Query failed (${res.status})`, res.status);
    }
    return res.json();
  },

  async conversation(sessionId: string, message: string, programme?: string): Promise<ConversationResponse> {
    const res = await fetchWithTimeout(`${API_BASE}/api/v1/conversation`, {
      method: 'POST',
      body: JSON.stringify({ session_id: sessionId, message, programme }),
    });
    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new ApiError(errData.error || errData.message || `Conversation failed (${res.status})`, res.status);
    }
    return res.json();
  },

  async resetSession(sessionId: string): Promise<{ status: string; session_id: string }> {
    const res = await fetchWithTimeout(`${API_BASE}/api/v1/session/reset`, {
      method: 'POST',
      body: JSON.stringify({ session_id: sessionId }),
    });
    if (!res.ok) throw new ApiError(`Session reset failed: ${res.statusText}`, res.status);
    return res.json();
  },

  async getAdminAudit(): Promise<{ total_security_events: number; events: AuditEvent[] }> {
    const res = await fetchWithTimeout(`${API_BASE}/api/v1/admin/audit`);
    if (!res.ok) {
      if (res.status === 403) throw new ApiError('Access Denied: Requires Administrator Key', 403);
      throw new ApiError(`Audit logs fetch failed: ${res.statusText}`, res.status);
    }
    return res.json();
  },

  async getProgrammes(): Promise<{ programmes: Programme[] }> {
    const res = await fetchWithTimeout(`${API_BASE}/api/v1/programmes`);
    if (!res.ok) throw new ApiError(`Programmes fetch failed: ${res.statusText}`, res.status);
    return res.json();
  },

  async getConflicts(): Promise<{ total_conflicts: number; conflicts: SourceConflictRecord[] }> {
    const res = await fetchWithTimeout(`${API_BASE}/api/v1/conflicts`);
    if (!res.ok) throw new ApiError(`Conflicts fetch failed: ${res.statusText}`, res.status);
    return res.json();
  },

  async submitFeedback(data: { query: string; answer: string; rating: 'positive' | 'negative'; comment?: string }): Promise<{ status: string }> {
    const res = await fetchWithTimeout(`${API_BASE}/api/v1/feedback`, {
      method: 'POST',
      body: JSON.stringify(data),
    });
    if (!res.ok) throw new ApiError(`Feedback submission failed: ${res.statusText}`, res.status);
    return res.json();
  },
};

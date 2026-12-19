import React, { useState, useRef, useEffect } from 'react';
import {
  Send,
  RotateCcw,
  Copy,
  Check,
  ThumbsUp,
  ThumbsDown,
  Sparkles,
  ShieldCheck,
  AlertCircle,
  HelpCircle,
  Clock,
  Layers
} from 'lucide-react';
import { Card } from '../components/Card';
import { Button } from '../components/Button';
import { Badge } from '../components/Badge';
import { CitationCard } from '../components/CitationCard';
import { ConflictWarning } from '../components/ConflictWarning';
import { Spinner } from '../components/Spinner';
import { MarkdownRenderer } from '../components/MarkdownRenderer';
import { api } from '../services/api';
import { ChatMessage, Citation, Conflict } from '../types';

const PRESET_QUERIES = [
  'What is the annual tuition fee for BTech CSE?',
  'What entrance examinations are accepted for BBA-LL.B (Hons)?',
  'Is JEE Main score mandatory for BTech admissions?',
  'What is the proposed seat intake for BTech CSE?',
  'What is the university refund policy upon withdrawal of admission?',
  'What scholarships are offered for students scoring 95% and above?',
  'What are the recognized entrance exams for MBA?',
  'What is the annual fee for BTech ECE?'
];

const PROGRAMME_OPTIONS = [
  { value: '', label: 'All Programmes (Automatic Detection)' },
  { value: 'BTech CSE', label: 'BTech Computer Science & Engineering' },
  { value: 'BTech ECE', label: 'BTech Electronics & Communication' },
  { value: 'BBA-LL.B (Hons)', label: 'BBA-LL.B (Hons) Integrated Law' },
  { value: 'MBA', label: 'Master of Business Administration (MBA)' },
  { value: 'BCA', label: 'Bachelor of Computer Applications (BCA)' },
  { value: 'BBA', label: 'Bachelor of Business Administration (BBA)' },
  { value: 'BA (Hons) Psychology', label: 'BA (Hons) Psychology' },
];

export const Assistant: React.FC = () => {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: 'welcome',
      sender: 'assistant',
      text: 'Welcome to the NCU Admission Intelligence Assistant. I provide official, grounded admission guidance strictly backed by verified university publications. You may ask about tuition fees, eligibility requirements, entrance exams, or institutional refund policies.',
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    },
  ]);
  const [inputText, setInputText] = useState('');
  const [selectedProgramme, setSelectedProgramme] = useState('');
  const [academicYear, setAcademicYear] = useState('2026-27');
  const [sessionId, setSessionId] = useState<string>(() => {
    return 'session-' + Math.random().toString(36).substring(2, 9);
  });
  const [isLoading, setIsLoading] = useState(false);
  const isSubmittingRef = useRef(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading]);

  const handleSendMessage = async (textToSend?: string) => {
    const query = (textToSend || inputText).trim();
    if (!query || isLoading || isSubmittingRef.current) return;
    isSubmittingRef.current = true;

    const userMessage: ChatMessage = {
      id: 'usr-' + Date.now(),
      sender: 'user',
      text: query,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };

    setMessages((prev) => [...prev, userMessage]);
    if (!textToSend) setInputText('');
    setIsLoading(true);

    try {
      const response = await api.conversation(sessionId, query, selectedProgramme || undefined);

      const assistantMessage: ChatMessage = {
        id: 'ast-' + Date.now(),
        sender: 'assistant',
        text: response.answer,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        citations: response.citations,
        conflicts: response.conflicts,
        abstained: response.abstained,
        abstention_reason: response.abstention_reason,
        latency_ms: response.latency_ms,
        grounding_score: response.grounding_score,
      };

      setMessages((prev) => [...prev, assistantMessage]);
    } catch (err: any) {
      const errorMessage: ChatMessage = {
        id: 'err-' + Date.now(),
        sender: 'assistant',
        text: `Error connecting to Admission Intelligence Service: ${err.message || 'Unknown network error'}. Please retry.`,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        abstained: true,
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      isSubmittingRef.current = false;
      setIsLoading(false);
    }
  };

  const handleResetSession = async () => {
    try {
      await api.resetSession(sessionId);
    } catch (e) {
      // Ignore if session was already reset on server
    }
    const newSession = 'session-' + Math.random().toString(36).substring(2, 9);
    setSessionId(newSession);
    setMessages([
      {
        id: 'welcome-reset',
        sender: 'assistant',
        text: 'Session history has been reset. All context cleared. How may I assist you with NCU admissions?',
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      },
    ]);
  };

  const copyToClipboard = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const handleFeedback = async (msgId: string, rating: 'positive' | 'negative', msg: ChatMessage) => {
    setMessages((prev) =>
      prev.map((m) => (m.id === msgId ? { ...m, feedback: rating } : m))
    );
    try {
      await api.submitFeedback({
        query: messages.find((m, i) => m.id === msgId ? messages[i - 1]?.text : false)?.text || 'query',
        answer: msg.text,
        rating,
      });
    } catch (e) {
      // Non-blocking
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: 'calc(100vh - 110px)', gap: '1rem' }}>
      {/* Top Filter and Session Controls */}
      <Card padding="sm" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.75rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
            <label htmlFor="prog-select" style={{ fontSize: '0.8125rem', fontWeight: 600, color: 'var(--color-text-main)' }}>
              Target Programme:
            </label>
            <select
              id="prog-select"
              value={selectedProgramme}
              onChange={(e) => setSelectedProgramme(e.target.value)}
              style={{
                fontSize: '0.8125rem',
                padding: '0.35rem 0.5rem',
                borderRadius: 'var(--radius-sm)',
                border: '1px solid var(--color-border)',
                backgroundColor: '#ffffff',
              }}
            >
              {PROGRAMME_OPTIONS.map((p) => (
                <option key={p.value} value={p.value}>{p.label}</option>
              ))}
            </select>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
            <label htmlFor="year-select" style={{ fontSize: '0.8125rem', fontWeight: 600, color: 'var(--color-text-main)' }}>
              Academic Session:
            </label>
            <select
              id="year-select"
              value={academicYear}
              onChange={(e) => setAcademicYear(e.target.value)}
              style={{
                fontSize: '0.8125rem',
                padding: '0.35rem 0.5rem',
                borderRadius: 'var(--radius-sm)',
                border: '1px solid var(--color-border)',
                backgroundColor: '#ffffff',
              }}
            >
              <option value="2026-27">2026-27 (Official Active)</option>
              <option value="2025-26">2025-26 (Historical)</option>
            </select>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <span style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>
            Session: <code style={{ backgroundColor: 'var(--color-bg-muted)', padding: '1px 4px', borderRadius: '3px' }}>{sessionId}</code>
          </span>
          <Button variant="outline" size="sm" onClick={handleResetSession} leftIcon={<RotateCcw size={14} />}>
            New Conversation
          </Button>
        </div>
      </Card>

      {/* Chat Messages Container */}
      <div
        style={{
          flex: 1,
          backgroundColor: '#ffffff',
          borderRadius: 'var(--radius-lg)',
          border: '1px solid var(--color-border)',
          overflowY: 'auto',
          padding: '1.25rem',
          display: 'flex',
          flexDirection: 'column',
          gap: '1.25rem',
        }}
      >
        {messages.map((msg) => {
          const isUser = msg.sender === 'user';

          return (
            <div
              key={msg.id}
              style={{
                display: 'flex',
                flexDirection: 'column',
                alignItems: isUser ? 'flex-end' : 'flex-start',
                maxWidth: '100%',
              }}
            >
              {/* Message Bubble */}
              <div
                style={{
                  maxWidth: isUser ? '80%' : '90%',
                  backgroundColor: isUser ? 'var(--color-primary)' : '#f8fafc',
                  color: isUser ? '#ffffff' : 'var(--color-text-main)',
                  borderRadius: isUser ? '16px 16px 4px 16px' : '16px 16px 16px 4px',
                  padding: '1rem 1.25rem',
                  border: isUser ? 'none' : '1px solid var(--color-border)',
                  boxShadow: 'var(--shadow-sm)',
                  position: 'relative',
                }}
              >
                {/* Header info for assistant */}
                {!isUser && (
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.5rem', flexWrap: 'wrap', gap: '0.5rem' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                      <span style={{ fontWeight: 700, fontSize: '0.85rem', color: 'var(--color-primary-dark)' }}>
                        NCU Admission Assistant
                      </span>
                      {msg.abstained ? (
                        <Badge variant="abstention" size="sm">Verified Abstention</Badge>
                      ) : msg.citations && msg.citations.length > 0 ? (
                        <Badge variant="verified" size="sm" icon={<ShieldCheck size={11} />}>
                          Grounded & Verified
                        </Badge>
                      ) : null}
                    </div>

                    {msg.latency_ms !== undefined && (
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.3rem', fontSize: '0.725rem', color: 'var(--color-text-muted)' }}>
                        <Clock size={12} />
                        <span>{msg.latency_ms.toFixed(1)} ms</span>
                      </div>
                    )}
                  </div>
                )}

                {/* Message Text with Full Markdown, Table & Bullet Support */}
                <div style={{ fontSize: '0.925rem', lineHeight: 1.6 }}>
                  <MarkdownRenderer content={msg.text} />
                </div>

                {/* Conflict Warnings */}
                {!isUser && msg.conflicts && msg.conflicts.length > 0 && (
                  <div style={{ marginTop: '0.75rem' }}>
                    {msg.conflicts.map((cf, idx) => (
                      <ConflictWarning key={idx} conflict={cf} />
                    ))}
                  </div>
                )}

                {/* Citations Accordion */}
                {!isUser && msg.citations && msg.citations.length > 0 && (
                  <div style={{ marginTop: '0.75rem' }}>
                    <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--color-text-muted)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '0.35rem' }}>
                      Source Document Citations ({msg.citations.length})
                    </div>
                    {msg.citations.map((c, idx) => (
                      <CitationCard key={c.chunk_id || idx} citation={c} index={idx} />
                    ))}
                  </div>
                )}

                {/* Action Bar for Assistant */}
                {!isUser && (
                  <div
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'flex-end',
                      gap: '0.75rem',
                      marginTop: '0.75rem',
                      paddingTop: '0.5rem',
                      borderTop: '1px solid rgba(0,0,0,0.06)',
                      fontSize: '0.75rem',
                      color: 'var(--color-text-muted)',
                    }}
                  >
                    <span>{msg.timestamp}</span>
                    <button
                      onClick={() => copyToClipboard(msg.text, msg.id)}
                      aria-label="Copy response text"
                      style={{ background: 'none', border: 'none', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '0.25rem', color: 'inherit' }}
                    >
                      {copiedId === msg.id ? <Check size={13} color="#16a34a" /> : <Copy size={13} />}
                      <span>{copiedId === msg.id ? 'Copied' : 'Copy'}</span>
                    </button>
                    <button
                      onClick={() => handleFeedback(msg.id, 'positive', msg)}
                      aria-label="Helpful response"
                      style={{ background: 'none', border: 'none', cursor: 'pointer', color: msg.feedback === 'positive' ? '#16a34a' : 'inherit' }}
                    >
                      <ThumbsUp size={13} />
                    </button>
                    <button
                      onClick={() => handleFeedback(msg.id, 'negative', msg)}
                      aria-label="Not helpful response"
                      style={{ background: 'none', border: 'none', cursor: 'pointer', color: msg.feedback === 'negative' ? '#dc2626' : 'inherit' }}
                    >
                      <ThumbsDown size={13} />
                    </button>
                  </div>
                )}
              </div>
            </div>
          );
        })}

        {isLoading && (
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--color-text-muted)', padding: '0.5rem' }}>
            <Spinner size={18} />
            <span style={{ fontSize: '0.85rem' }}>Retrieving verified university documents & generating answer...</span>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Suggested Questions Chips */}
      <div style={{ display: 'flex', gap: '0.5rem', overflowX: 'auto', paddingBottom: '0.25rem' }}>
        {PRESET_QUERIES.map((q) => (
          <button
            key={q}
            onClick={() => handleSendMessage(q)}
            disabled={isLoading}
            style={{
              whiteSpace: 'nowrap',
              fontSize: '0.75rem',
              padding: '0.35rem 0.75rem',
              borderRadius: 'var(--radius-full)',
              backgroundColor: '#ffffff',
              border: '1px solid var(--color-border)',
              color: 'var(--color-text-muted)',
              cursor: isLoading ? 'not-allowed' : 'pointer',
              opacity: isLoading ? 0.6 : 1,
              transition: 'background-color 0.15s ease, opacity 0.15s ease',
            }}
            onMouseEnter={(e) => {
              if (!isLoading) e.currentTarget.style.backgroundColor = 'var(--color-bg-muted)';
            }}
            onMouseLeave={(e) => {
              if (!isLoading) e.currentTarget.style.backgroundColor = '#ffffff';
            }}
          >
            {q}
          </button>
        ))}
      </div>

      {/* Input Box */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          handleSendMessage();
        }}
        style={{ display: 'flex', gap: '0.5rem' }}
      >
        <input
          type="text"
          value={inputText}
          onChange={(e) => setInputText(e.target.value)}
          placeholder="Ask any question about NCU programmes, fees, eligibility, or entrance exams..."
          disabled={isLoading}
          style={{
            flex: 1,
            padding: '0.75rem 1rem',
            borderRadius: 'var(--radius-md)',
            border: '1px solid var(--color-border)',
            fontSize: '0.925rem',
            boxShadow: 'var(--shadow-sm)',
          }}
        />
        <Button
          type="submit"
          variant="primary"
          disabled={!inputText.trim() || isLoading}
          isLoading={isLoading}
          rightIcon={<Send size={16} />}
        >
          Send
        </Button>
      </form>
    </div>
  );
};

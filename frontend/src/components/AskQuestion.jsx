import React, { useState, useEffect, useRef } from 'react';
import { api } from '../services/api';
import {
  Send, AlertCircle, Layers, FileText, Clock,
  Search, CheckCircle, Loader2, ChevronRight,
  ShieldCheck, Brain, Eye, Sparkles, RotateCcw, X
} from 'lucide-react';

/* ── Markdown Renderer ─────────────────────────────────────── */
function MarkdownRenderer({ text }) {
  if (!text) return null;

  const parseInline = (content) => {
    const parts = content.split(/(\*\*.*?\*\*)/g);
    return parts.map((part, i) => {
      if (part.startsWith('**') && part.endsWith('**')) {
        return <strong key={i} style={{ color: 'var(--text-primary)', fontWeight: '600' }}>{part.slice(2, -2)}</strong>;
      }
      return part;
    });
  };

  const lines = text.split('\n');
  const elements = [];
  let listBuf = [];

  const flushList = (key) => {
    if (listBuf.length > 0) {
      elements.push(
        <ul key={`ul-${key}`} style={{ margin: '8px 0 14px 20px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
          {listBuf}
        </ul>
      );
      listBuf = [];
    }
  };

  lines.forEach((line, i) => {
    const t = line.trim();
    if (t.startsWith('### ')) {
      flushList(i);
      elements.push(
        <h4 key={i} style={{ color: 'var(--accent-cyan)', marginTop: '20px', marginBottom: '8px', fontSize: '1.1rem', fontWeight: '600', letterSpacing: '-0.01em' }}>
          {parseInline(t.slice(4))}
        </h4>
      );
    } else if (t.startsWith('## ')) {
      flushList(i);
      elements.push(
        <h3 key={i} style={{ color: 'var(--accent-cyan)', marginTop: '24px', marginBottom: '12px', fontSize: '1.25rem', fontWeight: '700', letterSpacing: '-0.01em' }}>
          {parseInline(t.slice(3))}
        </h3>
      );
    } else if (t.startsWith('# ')) {
      flushList(i);
      elements.push(
        <h2 key={i} style={{ color: 'var(--accent-cyan)', marginTop: '28px', marginBottom: '14px', fontSize: '1.4rem', fontWeight: '700', letterSpacing: '-0.02em' }}>
          {parseInline(t.slice(2))}
        </h2>
      );
    } else if (t.startsWith('* ') || t.startsWith('- ')) {
      listBuf.push(
        <li key={`li-${i}`} style={{ listStyleType: 'disc', color: 'var(--text-primary)', lineHeight: '1.65', fontSize: '0.92rem' }}>
          {parseInline(t.slice(2))}
        </li>
      );
    } else if (/^\d+\.\s/.test(t)) {
      flushList(i);
      const m = t.match(/^(\d+)\.\s(.*)/);
      elements.push(
        <div key={i} style={{ display: 'flex', gap: '10px', margin: '6px 0 6px 8px', fontSize: '0.92rem', lineHeight: '1.65' }}>
          <span style={{ color: 'var(--accent-cyan)', fontWeight: '600', flexShrink: 0 }}>{m[1]}.</span>
          <span>{parseInline(m[2])}</span>
        </div>
      );
    } else if (t === '') {
      flushList(i);
    } else {
      flushList(i);
      elements.push(
        <p key={i} style={{ marginBottom: '12px', lineHeight: '1.7', fontSize: '0.92rem', color: 'var(--text-primary)' }}>
          {parseInline(line)}
        </p>
      );
    }
  });
  flushList('end');
  return <div>{elements}</div>;
}

/* ── Pipeline Steps Config ──────────────────────────────────── */
const PIPELINE_STEPS = [
  { id: 'analyze', label: 'Analyzing Query', icon: Search },
  { id: 'retrieve', label: 'Retrieving Literature', icon: Layers },
  { id: 'generate', label: 'Synthesizing Response', icon: Sparkles },
  { id: 'critic', label: 'Auditing Claims', icon: Eye },
  { id: 'evaluate', label: 'Evaluating Quality', icon: ShieldCheck },
  { id: 'reflect', label: 'Final Assessment', icon: Brain },
];

/* ── Main Component ─────────────────────────────────────────── */
export default function AskQuestion() {
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [currentStep, setCurrentStep] = useState(-1);
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [error, setError] = useState(null);
  const [selectedCitation, setSelectedCitation] = useState(null);
  const resultRef = useRef(null);

  useEffect(() => { fetchHistory(); }, []);

  useEffect(() => {
    if (result && resultRef.current) {
      resultRef.current.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }, [result]);

  async function fetchHistory() {
    try {
      const data = await api.getQueryHistory();
      setHistory(data);
    } catch (err) {
      console.error("Error fetching history:", err);
    }
  }

  async function handleSubmit(e) {
    if (e) e.preventDefault();
    if (!question.trim()) return;

    setLoading(true);
    setError(null);
    setResult(null);
    setSelectedCitation(null);
    setCurrentStep(0);

    const interval = setInterval(() => {
      setCurrentStep(prev => prev < PIPELINE_STEPS.length - 1 ? prev + 1 : prev);
    }, 1800);

    try {
      const response = await api.submitQuery(question);
      clearInterval(interval);
      setCurrentStep(PIPELINE_STEPS.length);
      setResult(response);
      fetchHistory();
    } catch (err) {
      clearInterval(interval);
      setError(err.message || "Failed to process query.");
    } finally {
      setLoading(false);
    }
  }

  const loadPastResult = async (queryId) => {
    try {
      setLoading(true);
      setError(null);
      setSelectedCitation(null);
      const data = await api.getEvaluation(queryId);
      if (data.answer) {
        setResult({
          query_id: data.query_id,
          question: data.question,
          answer: data.answer.content,
          citations: data.answer.citations || [],
          confidence: data.answer.confidence_score,
          metrics: {
            retrieval_quality: data.answer.confidence_score,
            groundedness: data.answer.groundedness_score,
            faithfulness: data.answer.faithfulness_score,
            answer_relevance: data.answer.relevance_score,
            hallucination_rate: data.answer.hallucination_rate
          },
          retries: data.answer.retries,
          execution_trace: []
        });
      }
    } catch (err) {
      setError(err.message || "Failed to load past inquiry.");
    } finally {
      setLoading(false);
    }
  };

  const getConfidenceColor = (val) => {
    if (val >= 85) return 'var(--accent-emerald)';
    if (val >= 70) return 'var(--accent-gold)';
    return 'var(--accent-rose)';
  };

  const getConfidenceLabel = (val) => {
    if (val >= 90) return { text: 'Excellent', class: 'badge-success' };
    if (val >= 80) return { text: 'Good', class: 'badge-success' };
    if (val >= 70) return { text: 'Fair', class: 'badge-warning' };
    return { text: 'Low', class: 'badge-danger' };
  };

  const metricItems = result ? [
    { label: 'Groundedness', value: result.metrics.groundedness, color: 'var(--accent-emerald)' },
    { label: 'Faithfulness', value: result.metrics.faithfulness, color: 'var(--accent-blue)' },
    { label: 'Relevance', value: result.metrics.answer_relevance, color: 'var(--accent-gold)' },
    { label: 'Hallucination', value: result.metrics.hallucination_rate, color: result.metrics.hallucination_rate > 5 ? 'var(--accent-rose)' : 'var(--accent-emerald)', invert: true },
  ] : [];

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '260px 1fr', gap: '24px', height: 'calc(100vh - 100px)' }}>

      {/* ── History Sidebar ────────────────────────────────── */}
      <div className="saas-card" style={{ display: 'flex', flexDirection: 'column', gap: '16px', overflowY: 'auto' }}>
        <h3 style={{ fontSize: '0.9rem', fontWeight: '600', display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--text-secondary)' }}>
          <Clock size={15} style={{ color: 'var(--accent-cyan)' }} />
          Recent Queries
        </h3>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', flex: 1, overflowY: 'auto' }}>
          {history.length === 0 ? (
            <div className="empty-state" style={{ padding: '32px 16px' }}>
              <div className="empty-state-icon"><Search size={20} /></div>
              <span style={{ fontSize: '0.8rem' }}>No queries yet</span>
            </div>
          ) : (
            history.map((q) => (
              <div
                key={q.id}
                className="history-item"
                onClick={() => loadPastResult(q.id)}
              >
                <span className="history-item-dot" />
                <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{q.content}</span>
              </div>
            ))
          )}
        </div>
      </div>

      {/* ── Main Panel ─────────────────────────────────────── */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '20px', height: '100%', overflowY: 'auto', paddingRight: '4px' }}>

        {/* Search Bar */}
        <form onSubmit={handleSubmit} style={{ display: 'flex', gap: '10px' }}>
          <div style={{ flex: 1, position: 'relative' }}>
            <Search size={16} style={{ position: 'absolute', left: '14px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-dim)' }} />
            <input
              type="text"
              placeholder="Ask a medical question..."
              className="input-field"
              style={{ paddingLeft: '40px' }}
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              disabled={loading}
            />
          </div>
          <button type="submit" className="btn btn-primary" disabled={loading || !question.trim()} style={{ flexShrink: 0 }}>
            {loading ? <Loader2 size={16} className="animate-spin" /> : <Send size={16} />}
            {loading ? 'Processing' : 'Ask'}
          </button>
        </form>

        {/* Pipeline Progress */}
        {loading && (
          <div className="saas-card glow-panel animate-fade-in" style={{ padding: '20px 24px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '16px' }}>
              <Loader2 size={16} className="animate-spin" style={{ color: 'var(--accent-cyan)' }} />
              <span style={{ fontSize: '0.85rem', fontWeight: '600', color: 'var(--accent-cyan)' }}>Self-RAG Pipeline Active</span>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '8px' }}>
              {PIPELINE_STEPS.map((step, i) => {
                const StepIcon = step.icon;
                const status = i < currentStep ? 'completed' : i === currentStep ? 'active' : 'pending';
                return (
                  <div key={step.id} className={`pipeline-step ${status}`}>
                    <div className="pipeline-step-icon">
                      {status === 'completed' ? <CheckCircle size={14} /> : <StepIcon size={14} />}
                    </div>
                    <span style={{ fontSize: '0.8rem' }}>{step.label}</span>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Error */}
        {error && (
          <div className="saas-card animate-fade-in" style={{ borderColor: 'rgba(251, 113, 133, 0.2)', display: 'flex', alignItems: 'center', gap: '14px' }}>
            <AlertCircle size={20} style={{ color: 'var(--accent-rose)', flexShrink: 0 }} />
            <div style={{ flex: 1 }}>
              <h4 style={{ color: 'var(--accent-rose)', fontSize: '0.9rem', marginBottom: '2px' }}>Query Failed</h4>
              <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>{error}</p>
            </div>
            <button className="btn btn-ghost" onClick={() => setError(null)}><X size={16} /></button>
          </div>
        )}

        {/* ── Results Panel ──────────────────────────────── */}
        {result && !loading && (
          <div ref={resultRef} className="animate-fade-in-up" style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>

            {/* Top Metrics Strip */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr 1fr', gap: '12px' }}>
              {metricItems.map(m => (
                <div key={m.label} className="saas-card-flat" style={{ padding: '14px 16px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  <span style={{ fontSize: '0.72rem', color: 'var(--text-dim)', textTransform: 'uppercase', fontWeight: '600', letterSpacing: '0.06em' }}>{m.label}</span>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <span style={{ fontSize: '1.4rem', fontWeight: '700', color: m.color }}>{m.value.toFixed(0)}%</span>
                    <div style={{ flex: 1 }}>
                      <div className="progress-bar-track">
                        <div className="progress-bar-fill" style={{ width: `${Math.min(m.invert ? 100 - m.value : m.value, 100)}%`, background: m.color }} />
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>

            {/* Answer + Confidence Column */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 280px', gap: '20px' }}>

              {/* Answer Card */}
              <div className="saas-card" style={{ display: 'flex', flexDirection: 'column', gap: '16px', overflowY: 'auto', maxHeight: 'calc(100vh - 380px)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', paddingBottom: '12px', borderBottom: '1px solid var(--border-subtle)' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                    <div style={{
                      width: '32px', height: '32px', borderRadius: '8px',
                      background: 'linear-gradient(135deg, rgba(34, 211, 238, 0.12), rgba(99, 102, 241, 0.12))',
                      display: 'flex', alignItems: 'center', justifyContent: 'center'
                    }}>
                      <Sparkles size={16} style={{ color: 'var(--accent-cyan)' }} />
                    </div>
                    <h3 style={{ fontSize: '1rem', fontWeight: '600' }}>Medical Synthesis</h3>
                  </div>
                  {result.retries > 0 && (
                    <span className="badge badge-info">
                      <RotateCcw size={10} /> {result.retries} {result.retries === 1 ? 'retry' : 'retries'}
                    </span>
                  )}
                </div>

                <div style={{ lineHeight: '1.7' }}>
                  <MarkdownRenderer text={result.answer} />
                </div>

                {/* Citations */}
                {result.citations.length > 0 && (
                  <div style={{ borderTop: '1px solid var(--border-subtle)', paddingTop: '14px', marginTop: '8px' }}>
                    <h4 style={{ fontSize: '0.8rem', color: 'var(--text-dim)', marginBottom: '10px', textTransform: 'uppercase', fontWeight: '600', letterSpacing: '0.06em' }}>
                      Sources Cited
                    </h4>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                      {result.citations.map((cite, index) => (
                        <button
                          key={index}
                          className="btn btn-ghost"
                          style={{ padding: '6px 12px', fontSize: '0.8rem', borderRadius: 'var(--radius-full)', border: '1px solid var(--border-light)' }}
                          onClick={() => setSelectedCitation(cite)}
                        >
                          <FileText size={12} style={{ color: 'var(--accent-cyan)' }} />
                          {cite.tag || `[${index + 1}]`} {cite.title}
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              {/* Confidence Sidecar */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                {/* Confidence Ring */}
                <div className="saas-card" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '14px', padding: '24px 20px' }}>
                  <span style={{ fontSize: '0.75rem', color: 'var(--text-dim)', textTransform: 'uppercase', fontWeight: '600', letterSpacing: '0.06em' }}>Confidence</span>
                  <div
                    className="confidence-ring"
                    style={{ '--ring-color': getConfidenceColor(result.confidence), '--ring-percent': `${Math.min(result.confidence, 100)}%` }}
                  >
                    <div className="confidence-ring-inner">
                      <span style={{ fontSize: '1.6rem', fontWeight: '700', color: getConfidenceColor(result.confidence) }}>
                        {result.confidence.toFixed(0)}
                      </span>
                      <span style={{ fontSize: '0.7rem', color: 'var(--text-dim)' }}>/ 100</span>
                    </div>
                  </div>
                  <span className={`badge ${getConfidenceLabel(result.confidence).class}`}>
                    {getConfidenceLabel(result.confidence).text}
                  </span>
                </div>

                {/* Detailed Metrics */}
                <div className="saas-card" style={{ padding: '18px 20px', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                  <span style={{ fontSize: '0.75rem', color: 'var(--text-dim)', textTransform: 'uppercase', fontWeight: '600', letterSpacing: '0.06em', marginBottom: '8px' }}>
                    Audit Breakdown
                  </span>
                  {metricItems.map(m => (
                    <div key={m.label} className="metric-row" style={{ padding: '8px 0' }}>
                      <span className="metric-row-label" style={{ fontSize: '0.8rem', minWidth: '90px' }}>{m.label}</span>
                      <div className="metric-row-bar">
                        <div className="progress-bar-track">
                          <div className="progress-bar-fill" style={{ width: `${Math.min(m.invert ? 100 - m.value : m.value, 100)}%`, background: m.color }} />
                        </div>
                      </div>
                      <span className="metric-row-value" style={{ color: m.color, fontSize: '0.8rem' }}>{m.value.toFixed(0)}%</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Citation Drawer */}
        {selectedCitation && (
          <div className="saas-card animate-fade-in" style={{ borderLeft: '3px solid var(--accent-cyan)', background: 'var(--bg-secondary)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
              <h4 style={{ fontSize: '0.9rem', fontWeight: '600', display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--accent-cyan)' }}>
                <FileText size={14} /> Source Reference
              </h4>
              <button className="btn btn-ghost" style={{ padding: '4px 8px' }} onClick={() => setSelectedCitation(null)}>
                <X size={14} />
              </button>
            </div>
            <h5 style={{ fontWeight: '600', marginBottom: '8px', fontSize: '0.9rem' }}>{selectedCitation.title}</h5>
            <blockquote style={{
              fontSize: '0.85rem', color: 'var(--text-secondary)', fontStyle: 'italic',
              background: 'rgba(255,255,255,0.02)', padding: '12px 14px', borderRadius: 'var(--radius-md)',
              borderLeft: '2px solid var(--border-medium)'
            }}>
              "{selectedCitation.text_snippet}"
            </blockquote>
          </div>
        )}

        {/* Empty State when no result */}
        {!result && !loading && !error && (
          <div className="empty-state" style={{ height: '50vh' }}>
            <div style={{
              width: '64px', height: '64px', borderRadius: '16px',
              background: 'linear-gradient(135deg, rgba(34, 211, 238, 0.08), rgba(99, 102, 241, 0.08))',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              border: '1px solid rgba(34, 211, 238, 0.1)'
            }}>
              <Search size={24} style={{ color: 'var(--text-dim)' }} />
            </div>
            <div style={{ maxWidth: '320px' }}>
              <p style={{ fontSize: '0.95rem', color: 'var(--text-secondary)', marginBottom: '4px' }}>Ask a medical question</p>
              <p style={{ fontSize: '0.8rem', color: 'var(--text-dim)' }}>
                Your query will be processed through a self-correcting RAG pipeline with real-time reliability auditing.
              </p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

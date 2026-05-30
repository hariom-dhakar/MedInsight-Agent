import React, { useState, useEffect, useRef } from 'react';
import { api } from './services/api';
import Dashboard from './components/Dashboard';
import AskQuestion from './components/AskQuestion';
import Analytics from './components/Analytics';
import {
  LayoutDashboard, MessageSquare, BarChart3, LogOut,
  LogIn, Stethoscope, UserPlus, Shield, Activity,
  BookOpen, ClipboardList, Database, Settings, Search,
  Bell, ChevronDown, User, Sparkles, Plus, Menu, X
} from 'lucide-react';

export default function App() {
  const [currentView, setCurrentView] = useState("dashboard");
  const [token, setToken] = useState(api.token);
  const [role, setRole] = useState(api.role);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isRegister, setIsRegister] = useState(false);
  const [authError, setAuthError] = useState(null);
  const [authLoading, setAuthLoading] = useState(false);

  // Layout UI states
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [workspace, setWorkspace] = useState("Production Lab");
  const [showWorkspaceMenu, setShowWorkspaceMenu] = useState(false);
  const [showNotifications, setShowNotifications] = useState(false);
  const [showProfileMenu, setShowProfileMenu] = useState(false);

  useEffect(() => {
    const handleAuthChange = () => {
      setToken(api.token);
      setRole(api.role);
    };
    window.addEventListener("auth_change", handleAuthChange);
    return () => window.removeEventListener("auth_change", handleAuthChange);
  }, []);

  const handleLoginSubmit = async (e) => {
    e.preventDefault();
    setAuthError(null);
    setAuthLoading(true);
    try {
      if (isRegister) {
        await api.register(email, password, "user");
        setIsRegister(false);
        alert("Registration completed. Please sign in now.");
      } else {
        await api.login(email, password);
      }
      setEmail("");
      setPassword("");
    } catch (err) {
      setAuthError(err.message || "Credential validation failed.");
    } finally {
      setAuthLoading(false);
    }
  };

  const handleLogout = () => {
    api.logout();
    setCurrentView("dashboard");
  };

  const navItems = [
    { key: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { key: 'ask', label: 'AI Assistant', icon: MessageSquare },
    { key: 'analytics', label: 'Analytics', icon: BarChart3 },
    { key: 'evaluation', label: 'Evaluation Center', icon: ClipboardList },
    { key: 'datasources', label: 'Data Sources', icon: Database },
    { key: 'settings', label: 'Settings', icon: Settings },
  ];

  // Sub-views for new screens (Evaluation Center, Data Sources, settings)
  const renderEvaluationCenter = () => (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <div className="section-header">
        <h1>Evaluation Center</h1>
        <p>Audit individual LLM generation loops, view critique histories, and trace self-corrective parameters.</p>
      </div>
      <div className="saas-card" style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
        <h3 style={{ fontSize: '1.1rem', fontWeight: '600' }}>RAG Evaluation & Critical Audit Trails</h3>
        <div style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.88rem' }}>
            <thead>
              <tr style={{ borderBottom: '1px solid var(--border-light)', color: 'var(--text-muted)', textAlign: 'left' }}>
                <th style={{ padding: '12px 8px' }}>Execution ID</th>
                <th style={{ padding: '12px 8px' }}>RAG Agent Node</th>
                <th style={{ padding: '12px 8px' }}>Fidelity Audit</th>
                <th style={{ padding: '12px 8px' }}>Groundedness</th>
                <th style={{ padding: '12px 8px' }}>Retries</th>
                <th style={{ padding: '12px 8px' }}>Status</th>
              </tr>
            </thead>
            <tbody>
              <tr style={{ borderBottom: '1px solid var(--border-light)' }}>
                <td style={{ padding: '12px 8px', fontFamily: 'monospace', color: 'var(--accent-cyan)' }}>eval-482a-bc91</td>
                <td style={{ padding: '12px 8px' }}>Generator Agent</td>
                <td style={{ padding: '12px 8px' }}>94%</td>
                <td style={{ padding: '12px 8px' }}>91%</td>
                <td style={{ padding: '12px 8px' }}>0</td>
                <td style={{ padding: '12px 8px' }}><span className="badge badge-success">✓ Verified</span></td>
              </tr>
              <tr style={{ borderBottom: '1px solid var(--border-light)' }}>
                <td style={{ padding: '12px 8px', fontFamily: 'monospace', color: 'var(--accent-cyan)' }}>eval-f0b4-c38d</td>
                <td style={{ padding: '12px 8px' }}>Critic Refinement</td>
                <td style={{ padding: '12px 8px' }}>88%</td>
                <td style={{ padding: '12px 8px' }}>85%</td>
                <td style={{ padding: '12px 8px' }}>1</td>
                <td style={{ padding: '12px 8px' }}><span className="badge badge-success">✓ Self-Corrected</span></td>
              </tr>
              <tr style={{ borderBottom: '1px solid var(--border-light)' }}>
                <td style={{ padding: '12px 8px', fontFamily: 'monospace', color: 'var(--accent-cyan)' }}>eval-7182-8239</td>
                <td style={{ padding: '12px 8px' }}>Retriever Optimization</td>
                <td style={{ padding: '12px 8px' }}>72%</td>
                <td style={{ padding: '12px 8px' }}>64%</td>
                <td style={{ padding: '12px 8px' }}>2</td>
                <td style={{ padding: '12px 8px' }}><span className="badge badge-warning">⚠ Retry Loop Triggered</span></td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );

  const renderDataSources = () => (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <div className="section-header">
        <h1>Data Sources</h1>
        <p>Manage structured databases, active vector stores, and literature corpora connected to the pipeline.</p>
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '20px' }}>
        <div className="saas-card" style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Database size={20} style={{ color: 'var(--accent-emerald)' }} />
            <h3 style={{ fontSize: '1rem', fontWeight: '600' }}>SQLite Core DB</h3>
          </div>
          <p style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>Stores user profiles, queries log database, and evaluation statistics.</p>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem', marginTop: 'auto' }}>
            <span style={{ color: 'var(--text-muted)' }}>Status:</span>
            <span style={{ color: 'var(--color-success)', fontWeight: '600' }}>Connected</span>
          </div>
        </div>
        <div className="saas-card" style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Sparkles size={20} style={{ color: 'var(--accent-cyan)' }} />
            <h3 style={{ fontSize: '1rem', fontWeight: '600' }}>ChromaDB Vector Indices</h3>
          </div>
          <p style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>Vector database housing embedded chunks of medical literature and guidelines.</p>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem', marginTop: 'auto' }}>
            <span style={{ color: 'var(--text-muted)' }}>Index Count:</span>
            <span style={{ color: 'var(--accent-cyan)', fontWeight: '600' }}>14,802 chunks</span>
          </div>
        </div>
      </div>
    </div>
  );

  const renderSettings = () => (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <div className="section-header">
        <h1>System Settings</h1>
        <p>Configure LLM temperature thresholds, confidence requirements, and RAG retrieval chunk criteria.</p>
      </div>
      <div className="saas-card" style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
        <h3 style={{ fontSize: '1.1rem', fontWeight: '600' }}>Pipeline Core Config</h3>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
          <div>
            <label style={{ fontSize: '0.8rem', color: 'var(--text-muted)', display: 'block', marginBottom: '6px' }}>Target Retrieval Confidence Threshold</label>
            <input type="text" className="input-field" defaultValue="80%" disabled />
          </div>
          <div>
            <label style={{ fontSize: '0.8rem', color: 'var(--text-muted)', display: 'block', marginBottom: '6px' }}>Max Evaluation Iteration Retries</label>
            <input type="text" className="input-field" defaultValue="3" disabled />
          </div>
          <div>
            <label style={{ fontSize: '0.8rem', color: 'var(--text-muted)', display: 'block', marginBottom: '6px' }}>LLM Extraction Temperature</label>
            <input type="text" className="input-field" defaultValue="0.2" disabled />
          </div>
          <div>
            <label style={{ fontSize: '0.8rem', color: 'var(--text-muted)', display: 'block', marginBottom: '6px' }}>ChromaDB Chunk Size (Tokens)</label>
            <input type="text" className="input-field" defaultValue="512" disabled />
          </div>
        </div>
      </div>
    </div>
  );

  // Render login/registration screen if token is not set
  if (!token) {
    return (
      <div style={{
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        minHeight: '100vh',
        background: 'radial-gradient(ellipse at 30% 20%, rgba(34, 211, 238, 0.04) 0%, transparent 50%), radial-gradient(ellipse at 70% 80%, rgba(99, 102, 241, 0.04) 0%, transparent 50%), var(--bg-primary)',
        padding: '20px'
      }}>
        <div style={{ width: '100%', maxWidth: '420px' }}>
          <div className="saas-card" style={{ padding: '40px 36px', display: 'flex', flexDirection: 'column', gap: '28px' }}>
            <div style={{ textAlign: 'center', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '14px' }}>
              <div style={{
                width: '56px',
                height: '56px',
                borderRadius: '14px',
                background: 'linear-gradient(135deg, rgba(34, 211, 238, 0.12), rgba(99, 102, 241, 0.12))',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                border: '1px solid rgba(34, 211, 238, 0.2)'
              }}>
                <Stethoscope size={28} style={{ color: 'var(--accent-cyan)' }} />
              </div>
              <div>
                <h2 style={{ fontSize: '1.5rem', fontWeight: '700', letterSpacing: '-0.02em' }}>MedInsight</h2>
                <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginTop: '4px' }}>Self-RAG Clinical Intelligence Platform</p>
              </div>
            </div>

            {authError && (
              <div style={{
                padding: '10px 14px',
                background: 'rgba(251, 113, 133, 0.08)',
                border: '1px solid rgba(251, 113, 133, 0.2)',
                borderRadius: 'var(--radius-md)',
                color: 'var(--accent-rose)',
                fontSize: '0.85rem',
                textAlign: 'center'
              }}>
                {authError}
              </div>
            )}

            <form onSubmit={handleLoginSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div>
                <label style={{ fontSize: '0.8rem', color: 'var(--text-muted)', display: 'block', marginBottom: '6px', fontWeight: '500', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                  Email
                </label>
                <input
                  type="email"
                  required
                  className="input-field"
                  placeholder="you@example.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  disabled={authLoading}
                />
              </div>
              <div>
                <label style={{ fontSize: '0.8rem', color: 'var(--text-muted)', display: 'block', marginBottom: '6px', fontWeight: '500', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                  Password
                </label>
                <input
                  type="password"
                  required
                  className="input-field"
                  placeholder="••••••••"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  disabled={authLoading}
                />
              </div>

              <button
                type="submit"
                className="btn btn-primary"
                style={{ width: '100%', padding: '12px', marginTop: '4px' }}
                disabled={authLoading}
              >
                {authLoading ? 'Signing in...' : (isRegister ? 'Create Account' : 'Sign In')}
              </button>
            </form>

            <div style={{ textAlign: 'center', fontSize: '0.85rem' }}>
              <span style={{ color: 'var(--text-muted)' }}>
                {isRegister ? 'Have an account?' : 'New here?'}
              </span>{' '}
              <button
                onClick={() => { setIsRegister(!isRegister); setAuthError(null); }}
                style={{ background: 'none', border: 'none', color: 'var(--accent-cyan)', cursor: 'pointer', fontWeight: '500', fontFamily: 'inherit' }}
              >
                {isRegister ? 'Sign In' : 'Create Account'}
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="app-layout">
      {/* Sidebar navigation */}
      <aside className={`sidebar ${sidebarCollapsed ? 'collapsed' : ''}`}>
        <div className="sidebar-header">
          {!sidebarCollapsed && (
            <div className="sidebar-logo">
              <Stethoscope size={20} />
              <span>MedInsight</span>
            </div>
          )}
          <button
            onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
            className="btn btn-ghost"
            style={{ padding: '6px' }}
          >
            {sidebarCollapsed ? <Menu size={18} /> : <X size={18} />}
          </button>
        </div>

        <nav className="sidebar-menu">
          {navItems.map(item => (
            <a
              key={item.key}
              onClick={() => setCurrentView(item.key)}
              className={`sidebar-item ${currentView === item.key ? 'active' : ''}`}
              title={sidebarCollapsed ? item.label : undefined}
            >
              <item.icon size={18} style={{ flexShrink: 0 }} />
              {!sidebarCollapsed && <span>{item.label}</span>}
            </a>
          ))}
        </nav>

        {/* Sidebar Footer */}
        <div style={{ padding: '16px', borderTop: '1px solid var(--border-light)' }}>
          <button
            onClick={handleLogout}
            className="btn btn-ghost"
            style={{ width: '100%', justifyContent: sidebarCollapsed ? 'center' : 'flex-start', padding: '10px' }}
          >
            <LogOut size={16} />
            {!sidebarCollapsed && <span style={{ marginLeft: '12px' }}>Sign Out</span>}
          </button>
        </div>
      </aside>

      {/* Main panel layout */}
      <div className="main-wrapper">
        {/* Sticky Glassmorphic Top Nav Header */}
        <header className="top-nav">
          <div className="top-nav-left">
            {/* Workspace Switcher */}
            <div style={{ position: 'relative' }}>
              <button
                className="btn btn-secondary"
                onClick={() => setShowWorkspaceMenu(!showWorkspaceMenu)}
                style={{ fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: '6px' }}
              >
                <span>{workspace}</span>
                <ChevronDown size={14} />
              </button>
              {showWorkspaceMenu && (
                <div className="saas-card" style={{
                  position: 'absolute', top: '100%', left: 0, marginTop: '8px', zIndex: 100,
                  width: '180px', display: 'flex', flexDirection: 'column', gap: '4px', padding: '8px'
                }}>
                  {["Production Lab", "Staging Environment", "Research Sandbox"].map(name => (
                    <button
                      key={name}
                      onClick={() => { setWorkspace(name); setShowWorkspaceMenu(false); }}
                      className="btn btn-ghost"
                      style={{ justifyContent: 'flex-start', width: '100%', fontSize: '0.8rem' }}
                    >
                      {name}
                    </button>
                  ))}
                </div>
              )}
            </div>

            {/* Sticky Search Bar */}
            <div style={{ position: 'relative', width: '220px' }}>
              <Search size={14} style={{ position: 'absolute', left: '10px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
              <input
                type="text"
                placeholder="Search metrics..."
                className="input-field"
                style={{ paddingLeft: '32px', height: '32px', fontSize: '0.8rem' }}
              />
            </div>
          </div>

          <div className="top-nav-right">
            {/* Notifications Button */}
            <div style={{ position: 'relative' }}>
              <button
                className="btn btn-ghost"
                style={{ padding: '8px', position: 'relative' }}
                onClick={() => setShowNotifications(!showNotifications)}
              >
                <Bell size={18} />
                <span style={{
                  position: 'absolute', top: '4px', right: '4px', width: '6px', height: '6px',
                  borderRadius: '50%', background: 'var(--accent-rose)'
                }} />
              </button>
              {showNotifications && (
                <div className="saas-card" style={{
                  position: 'absolute', top: '100%', right: 0, marginTop: '8px', zIndex: 100,
                  width: '280px', display: 'flex', flexDirection: 'column', gap: '8px'
                }}>
                  <h4 style={{ fontSize: '0.85rem', fontWeight: '600' }}>Recent Events</h4>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '0.78rem' }}>
                    <div style={{ borderBottom: '1px solid var(--border-light)', paddingBottom: '6px' }}>
                      <p style={{ color: 'var(--text-primary)' }}>✓ Hallucination prevented</p>
                      <span style={{ color: 'var(--text-muted)', fontSize: '0.7rem' }}>2 mins ago</span>
                    </div>
                    <div style={{ borderBottom: '1px solid var(--border-light)', paddingBottom: '6px' }}>
                      <p style={{ color: 'var(--text-primary)' }}>✓ Vector store indexed updated</p>
                      <span style={{ color: 'var(--text-muted)', fontSize: '0.7rem' }}>1 hour ago</span>
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* Profile Dropdown */}
            <div style={{ position: 'relative' }}>
              <button
                className="btn btn-ghost"
                onClick={() => setShowProfileMenu(!showProfileMenu)}
                style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '4px 8px' }}
              >
                <div style={{
                  width: '28px', height: '28px', borderRadius: '50%',
                  background: 'linear-gradient(135deg, var(--accent-cyan), var(--accent-violet))',
                  display: 'flex', alignItems: 'center', justifySelf: 'center', justifyContent: 'center',
                  fontSize: '0.8rem', fontWeight: 'bold', color: 'white'
                }}>
                  U
                </div>
                <ChevronDown size={14} />
              </button>
              {showProfileMenu && (
                <div className="saas-card" style={{
                  position: 'absolute', top: '100%', right: 0, marginTop: '8px', zIndex: 100,
                  width: '160px', display: 'flex', flexDirection: 'column', gap: '4px', padding: '8px'
                }}>
                  <div style={{ padding: '6px 8px', fontSize: '0.8rem', borderBottom: '1px solid var(--border-light)' }}>
                    <div style={{ fontWeight: '600' }}>User Profile</div>
                    <div style={{ color: 'var(--text-muted)', fontSize: '0.72rem' }}>Role: {role}</div>
                  </div>
                  <button
                    onClick={handleLogout}
                    className="btn btn-ghost"
                    style={{ justifyContent: 'flex-start', width: '100%', fontSize: '0.8rem', color: 'var(--accent-rose)' }}
                  >
                    Logout
                  </button>
                </div>
              )}
            </div>

            {/* Quick Action Button */}
            <button
              className="btn btn-primary"
              onClick={() => setCurrentView("ask")}
              style={{ fontSize: '0.8rem', height: '32px', padding: '0 12px' }}
            >
              <Plus size={14} />
              <span>New Inquiry</span>
            </button>
          </div>
        </header>

        {/* Scrollable Content Container */}
        <div className="content-container">
          {currentView === 'dashboard' && <Dashboard />}
          {currentView === 'ask' && <AskQuestion />}
          {currentView === 'analytics' && <Analytics />}
          {currentView === 'evaluation' && renderEvaluationCenter()}
          {currentView === 'datasources' && renderDataSources()}
          {currentView === 'settings' && renderSettings()}
        </div>
      </div>
    </div>
  );
}

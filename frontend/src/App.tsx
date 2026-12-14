import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  Activity, AlertCircle,  ArrowRight, ArrowUpRight,
  BarChart3, Bell, BookOpen, BrainCircuit, Check, CheckCircle2,
  ChevronDown, ChevronRight,  Command, FileText, 
  Inbox, LayoutDashboard, LoaderCircle, Menu, MessageSquare,
   Plus, RefreshCw, Search, Send, Settings2,
  ShieldCheck, Sparkles, X,
} from 'lucide-react'
import './App.css'

type Page = 'overview' | 'knowledge' | 'inbox' | 'scope' | 'activity'
type AnyRecord = Record<string, any>

const API = {
  knowledge: '/api/knowledge',
  inbox: '/api/inbox',
  scope: '/api/scope',
}
async function request(url: string, options?: RequestInit) {
  const response = await fetch(url, {
    ...options,
    headers: { 'Content-Type': 'application/json', ...options?.headers },
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(data.detail || data.message || `Request failed (${response.status})`)
  return data
}

function asArray(value: any): AnyRecord[] {
  if (Array.isArray(value)) return value
  if (Array.isArray(value?.emails)) return value.emails
  if (Array.isArray(value?.items)) return value.items
  if (Array.isArray(value?.proposals)) return value.proposals
  if (Array.isArray(value?.results)) return value.results
  return []
}

function IconButton({ children, onClick, title }: { children: React.ReactNode; onClick: () => void; title: string }) {
  return <button className="icon-button" onClick={onClick} title={title}>{children}</button>
}

function StatusPill({ value }: { value?: string }) {
  const status = (value || 'unknown').toLowerCase().replaceAll('_', ' ')
  const kind = status.includes('healthy') || status.includes('approved') || status.includes('resolved')
    ? 'success'
    : status.includes('pending') || status.includes('review') || status.includes('unverified')
      ? 'warning'
      : status.includes('reject') || status.includes('error') || status.includes('escalat')
        ? 'danger' : 'neutral'
  return <span className={`status-pill ${kind}`}><span className="status-dot" />{status}</span>
}

function MetricCard({ label, value, detail, icon, tone }: {
  label: string; value: string | number; detail: string; icon: React.ReactNode; tone: string
}) {
  return (
    <article className="metric-card">
      <div className="metric-top"><span>{label}</span><span className={`metric-icon ${tone}`}>{icon}</span></div>
      <div className="metric-value">{value}</div>
      <div className="metric-detail">{detail}</div>
    </article>
  )
}

function App() {
  const [page, setPage] = useState<Page>('overview')
  const [mobileMenu, setMobileMenu] = useState(false)
  const [health, setHealth] = useState<Record<string, boolean | null>>({
    knowledge: null, inbox: null, scope: null,
  })
  const [emails, setEmails] = useState<AnyRecord[]>([])
  const [proposals, setProposals] = useState<AnyRecord[]>([])
  const [selectedEmail, setSelectedEmail] = useState<AnyRecord | null>(null)
  const [selectedProposal, setSelectedProposal] = useState<AnyRecord | null>(null)
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState<AnyRecord | null>(null)
  const [chatLoading, setChatLoading] = useState(false)
  const [chatError, setChatError] = useState('')
  const [emailFilter, setEmailFilter] = useState('all')
  const [emailSearch, setEmailSearch] = useState('')
  const [draftText, setDraftText] = useState('')
  const [feedbackText, setFeedbackText] = useState('')
  const [projectId, setProjectId] = useState('PROJECT-001')
  const [analysis, setAnalysis] = useState<AnyRecord | null>(null)
  const [scopeLoading, setScopeLoading] = useState(false)
  const [scopeError, setScopeError] = useState('')
  const [actionLoading, setActionLoading] = useState(false)
  const [toast, setToast] = useState('')
  
  const [lastUpdated, setLastUpdated] = useState(new Date())
  const [, setActivity] = useState<AnyRecord[]>([])
  const notify = (message: string) => {
    setToast(message)
    window.setTimeout(() => setToast(''), 3500)
  }

  const refreshData = useCallback(async () => {
    const checks = await Promise.allSettled([
      request(`${API.knowledge}/health`),
      request(`${API.inbox}/health`),
      request(`${API.scope}/health`),
    ])
    setHealth({
      knowledge: checks[0].status === 'fulfilled',
      inbox: checks[1].status === 'fulfilled',
      scope: checks[2].status === 'fulfilled',
    })

    const [emailResult, proposalResult, escalationResult] = await Promise.allSettled([
      request(`${API.inbox}/emails`),
      request(`${API.scope}/proposals`),
      request(`${API.knowledge}/escalations`),
    ])
    if (emailResult.status === 'fulfilled') setEmails(asArray(emailResult.value))
    if (proposalResult.status === 'fulfilled') setProposals(asArray(proposalResult.value))
    if (escalationResult.status === 'fulfilled') {
      setActivity(asArray(escalationResult.value).map((item) => ({
        ...item, source: 'Knowledge Brain',
      })))
    }
    setLastUpdated(new Date())
  }, [])

  useEffect(() => {
    void refreshData()
  }, [refreshData])

  const serviceCount = Object.values(health).filter(Boolean).length
  const pendingEmails = emails.filter((email) =>
    !['approved', 'rejected', 'resolved'].includes(String(email.reviewStatus || email.status || '').toLowerCase())
  ).length
  const pendingProposals = proposals.filter((proposal) => proposal.status === 'pending_review').length

  const filteredEmails = useMemo(() => emails.filter((email) => {
    const term = emailSearch.toLowerCase()
    const matchesSearch = !term || JSON.stringify(email).toLowerCase().includes(term)
    const status = String(email.reviewStatus || email.status || '').toLowerCase()
    const matchesFilter = emailFilter === 'all' || status.includes(emailFilter)
    return matchesSearch && matchesFilter
  }), [emails, emailSearch, emailFilter])

  async function askKnowledge(event: React.FormEvent) {
    event.preventDefault()
    if (!question.trim()) return
    setChatLoading(true)
    setChatError('')
    setAnswer(null)
    try {
      const result = await request(`${API.knowledge}/query`, {
        method: 'POST',
        body: JSON.stringify({ question: question.trim() }),
      })
      setAnswer(result)
    } catch (error) {
      setChatError(error instanceof Error ? error.message : 'Unable to reach Knowledge Brain')
    } finally {
      setChatLoading(false)
    }
  }

  async function reviewEmail(action: 'approved' | 'rejected' | 'escalated') {
    if (!selectedEmail) return
    setActionLoading(true)
    try {
      await request(`${API.inbox}/emails/${encodeURIComponent(selectedEmail.id)}/review`, {
        method: 'PATCH',
        body: JSON.stringify({ action, note: feedbackText || `Reviewed in NEXUS AI: ${action}` }),
      })
      notify(`Email review recorded: ${action}`)
      setSelectedEmail(null)
      setFeedbackText('')
      await refreshData()
    } catch (error) {
      notify(error instanceof Error ? error.message : 'Review could not be saved')
    } finally {
      setActionLoading(false)
    }
  }

  async function saveDraft() {
    if (!selectedEmail || !draftText.trim()) return
    setActionLoading(true)
    try {
      await request(`${API.inbox}/emails/${encodeURIComponent(selectedEmail.id)}/draft`, {
        method: 'PATCH',
        body: JSON.stringify({ content: draftText }),
      })
      notify('Draft version saved')
      await refreshData()
    } catch (error) {
      notify(error instanceof Error ? error.message : 'Could not save draft')
    } finally {
      setActionLoading(false)
    }
  }

  async function submitFeedback() {
    if (!selectedEmail || !feedbackText.trim()) return
    setActionLoading(true)
    try {
      await request(`${API.inbox}/emails/${encodeURIComponent(selectedEmail.id)}/feedback`, {
        method: 'POST',
        body: JSON.stringify({ feedback: feedbackText }),
      })
      notify('Reviewer feedback saved')
      setFeedbackText('')
      await refreshData()
    } catch (error) {
      notify(error instanceof Error ? error.message : 'Could not save feedback')
    } finally {
      setActionLoading(false)
    }
  }

  async function analyzeProject(event: React.FormEvent) {
    event.preventDefault()
    setScopeLoading(true)
    setScopeError('')
    setAnalysis(null)
    try {
      const result = await request(`${API.scope}/analyze`, {
        method: 'POST',
        body: JSON.stringify({ project_id: projectId }),
      })
      setAnalysis(result)
      await refreshData()
    } catch (error) {
      setScopeError(error instanceof Error ? error.message : 'Project analysis failed')
    } finally {
      setScopeLoading(false)
    }
  }

  async function reviewProposal(decision: 'approved' | 'rejected') {
    if (!selectedProposal?.proposal_id) return
    setActionLoading(true)
    try {
      await request(`${API.scope}/proposals/${selectedProposal.proposal_id}/review`, {
        method: 'PATCH',
        body: JSON.stringify({
          decision,
          reviewer: 'NEXUS AI Reviewer',
          note: 'Human review decision recorded through the NEXUS AI interface.',
        }),
      })
      notify(`Proposal ${decision}`)
      setSelectedProposal(null)
      await refreshData()
    } catch (error) {
      notify(error instanceof Error ? error.message : 'Proposal review failed')
    } finally {
      setActionLoading(false)
    }
  }

  const navItems: { id: Page; label: string; icon: React.ReactNode; group: string }[] = [
    { id: 'overview', label: 'Overview', icon: <LayoutDashboard size={18} />, group: 'WORKSPACE' },
    { id: 'knowledge', label: 'Knowledge Brain', icon: <BrainCircuit size={18} />, group: 'WORKSPACE' },
    { id: 'inbox', label: 'Inbox Agent', icon: <Inbox size={18} />, group: 'WORKSPACE' },
    { id: 'scope', label: 'Scope Builder', icon: <FileText size={18} />, group: 'WORKSPACE' },
    { id: 'activity', label: 'Audit & Activity', icon: <Activity size={18} />, group: 'GOVERNANCE' },
  ]

  const titles: Record<Page, string> = {
    overview: 'Overview',
    knowledge: 'Knowledge Brain',
    inbox: 'Inbox Agent',
    scope: 'Meeting-to-Scope',
    activity: 'Audit & Activity',
  }

  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobileMenu ? 'mobile-open' : ''}`}>
        <div className="brand">
          <div className="brand-mark"><Command size={21} /></div>
          <div><strong>NEXUS<span>AI</span></strong><small>OPERATIONS STUDIO</small></div>
          <button className="mobile-close" onClick={() => setMobileMenu(false)}><X size={18}/></button>
        </div>

        <div className="workspace-switch">
          <div className="workspace-avatar">N</div>
          <div className="workspace-copy"><strong>Workspace</strong><small>Assignment environment</small></div>
          <ChevronDown size={15} />
        </div>

        {['WORKSPACE', 'GOVERNANCE'].map((group) => (
          <div className="nav-group" key={group}>
            <div className="nav-label">{group}</div>
            {navItems.filter((item) => item.group === group).map((item) => (
              <button key={item.id} className={`nav-item ${page === item.id ? 'active' : ''}`}
                onClick={() => { setPage(item.id); setMobileMenu(false) }}>
                {item.icon}<span>{item.label}</span>
                {item.id === 'inbox' && pendingEmails > 0 && <span className="nav-count">{pendingEmails}</span>}
              </button>
            ))}
          </div>
        ))}

        <div className="sidebar-bottom">
          <div className="sidebar-status">
            <div className="status-heading"><span className="live-dot" /> SYSTEM STATUS</div>
            <strong>{serviceCount}/3 services online</strong>
            <div className="service-mini-list">
              <span><i className={health.knowledge ? 'up' : 'down'} /> Knowledge</span>
              <span><i className={health.inbox ? 'up' : 'down'} /> Inbox</span>
              <span><i className={health.scope ? 'up' : 'down'} /> Scope</span>
            </div>
          </div>
          <button className="nav-item settings-item" onClick={() => notify('Settings are not configured in this demo.')}>
            <Settings2 size={18}/><span>Settings</span>
          </button>
          <div className="profile">
            <div className="profile-avatar">AI</div>
            <div><strong>Workspace Admin</strong><small>Human reviewer</small></div>
            <ChevronDown size={15}/>
          </div>
        </div>
      </aside>

      {mobileMenu && <button className="mobile-overlay" onClick={() => setMobileMenu(false)} aria-label="Close navigation" />}

      <main className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button className="mobile-menu-button" onClick={() => setMobileMenu(true)}><Menu size={20}/></button>
            <div className="breadcrumb">Workspace <ChevronRight size={14}/> <strong>{titles[page]}</strong></div>
          </div>
          <div className="topbar-actions">
            <div className="connection-indicator"><span className={serviceCount === 3 ? 'live-dot' : 'warning-dot'} />{serviceCount === 3 ? 'All systems operational' : `${serviceCount}/3 services online`}</div>
            <span className="topbar-divider"/>
            <span className="updated-time">Updated {lastUpdated.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
            <IconButton title="Refresh services" onClick={() => void refreshData()}><RefreshCw size={17}/></IconButton>
            <IconButton title="Notifications" onClick={() => setPage('activity')}><Bell size={18}/></IconButton>
          </div>
        </header>

        <div className="page-content">
          {page === 'overview' && (
            <>
              <section className="welcome-row">
                <div><div className="eyebrow"><Sparkles size={14}/> INTELLIGENCE AT WORK</div><h1>Good work starts with <span>clarity.</span></h1><p>Monitor your AI systems, review decisions, and keep every workflow accountable.</p></div>
                <button className="button button-primary" onClick={() => setPage('knowledge')}><Plus size={17}/> Start a query</button>
              </section>

              <section className="metrics-grid">
                <MetricCard label="Connected services" value={`${serviceCount}/3`} detail="Live API health checks" icon={<Activity size={19}/>} tone="blue"/>
                <MetricCard label="Emails for review" value={pendingEmails} detail="Awaiting human decision" icon={<Inbox size={19}/>} tone="violet"/>
                <MetricCard label="Proposals pending" value={pendingProposals} detail="Require reviewer attention" icon={<FileText size={19}/>} tone="amber"/>
                <MetricCard label="Projects analyzed" value={proposals.length} detail="Saved scope proposals" icon={<BarChart3 size={19}/>} tone="green"/>
              </section>

              <section className="section-heading"><div><h2>Intelligence workspace</h2><p>Your three connected AI capabilities</p></div><span className="subtle-link">LIVE ENVIRONMENT</span></section>
              <section className="service-grid">
                <article className="service-card knowledge-card">
                  <div className="service-card-top"><div className="service-icon blue"><BrainCircuit size={22}/></div><StatusPill value={health.knowledge ? 'healthy' : health.knowledge === false ? 'offline' : 'checking'}/></div>
                  <h3>Knowledge Brain</h3><p>Ask questions against the knowledge base. Retrieve relevant documentation and inspect supporting evidence.</p>
                  <div className="service-tags"><span>Hybrid retrieval</span><span>RAG</span><span>Citations</span></div>
                  <button className="text-action" onClick={() => setPage('knowledge')}>Open Knowledge Brain <ArrowRight size={16}/></button>
                </article>
                <article className="service-card inbox-card">
                  <div className="service-card-top"><div className="service-icon green"><Inbox size={22}/></div><StatusPill value={health.inbox ? 'healthy' : health.inbox === false ? 'offline' : 'checking'}/></div>
                  <h3>Inbox Agent</h3><p>Classify incoming messages, prepare grounded drafts and route sensitive decisions to reviewers.</p>
                  <div className="service-tags"><span>Classification</span><span>Human review</span><span>Feedback</span></div>
                  <button className="text-action" onClick={() => setPage('inbox')}>Open Inbox Agent <ArrowRight size={16}/></button>
                </article>
                <article className="service-card scope-card">
                  <div className="service-card-top"><div className="service-icon purple"><FileText size={22}/></div><StatusPill value={health.scope ? 'healthy' : health.scope === false ? 'offline' : 'checking'}/></div>
                  <h3>Meeting-to-Scope</h3><p>Turn meeting changes into traceable scope comparisons, effort ranges and reviewable proposals.</p>
                  <div className="service-tags"><span>Transcript analysis</span><span>Estimation</span><span>Approval</span></div>
                  <button className="text-action" onClick={() => setPage('scope')}>Open Scope Builder <ArrowRight size={16}/></button>
                </article>
              </section>

              <section className="bottom-grid">
                <article className="panel">
                  <div className="panel-heading"><div><h3>Review queue</h3><p>Items that need a human decision</p></div><button className="subtle-button" onClick={() => setPage('inbox')}>View inbox <ArrowRight size={15}/></button></div>
                  {pendingEmails + pendingProposals === 0 ? <div className="empty-state compact"><CheckCircle2 size={25}/><strong>You're all caught up</strong><span>No pending reviews detected.</span></div> :
                    <div className="queue-list">
                      {pendingEmails > 0 && <button className="queue-item" onClick={() => setPage('inbox')}><span className="queue-icon amber"><Inbox size={17}/></span><span><strong>{pendingEmails} email reviews</strong><small>Inbox Agent · Human review required</small></span><ChevronRight size={17}/></button>}
                      {pendingProposals > 0 && <button className="queue-item" onClick={() => setPage('scope')}><span className="queue-icon purple"><FileText size={17}/></span><span><strong>{pendingProposals} proposals</strong><small>Meeting-to-Scope · Awaiting approval</small></span><ChevronRight size={17}/></button>}
                    </div>}
                </article>
                <article className="panel principles-panel">
                  <div className="panel-heading"><div><h3>Built for responsible AI</h3><p>Principles across every workflow</p></div><ShieldCheck size={21} className="principle-icon"/></div>
                  <div className="principle-row"><CheckCircle2 size={17}/><span><strong>Evidence before answers</strong><small>Ground responses in retrieved information.</small></span></div>
                  <div className="principle-row"><CheckCircle2 size={17}/><span><strong>Human-controlled decisions</strong><small>Review sensitive and uncertain outcomes.</small></span></div>
                  <div className="principle-row"><CheckCircle2 size={17}/><span><strong>Traceable actions</strong><small>Preserve review history and feedback.</small></span></div>
                </article>
              </section>
            </>
          )}

          {page === 'knowledge' && (
            <section className="workspace-page">
              <div className="page-title-row"><div><div className="eyebrow"><BrainCircuit size={14}/> TASK 01 · RETRIEVAL AUGMENTED GENERATION</div><h1>Knowledge Brain</h1><p>Ask questions and inspect the documentation evidence behind every response.</p></div><StatusPill value={health.knowledge ? 'healthy' : 'offline'}/></div>
              <div className="knowledge-layout">
                <div className="knowledge-main panel">
                  <div className="chat-intro"><div className="chat-logo"><BrainCircuit size={25}/></div><h2>What would you like to know?</h2><p>Search the Solution Center knowledge base using natural language.</p></div>
                  <form className="question-form" onSubmit={askKnowledge}><textarea value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Ask a question about documentation, setup, features or troubleshooting..." rows={3}/><div className="question-footer"><span><ShieldCheck size={14}/> Answers are subject to evidence checks</span><button className="button button-primary" disabled={chatLoading || !question.trim()}>{chatLoading ? <LoaderCircle className="spin" size={16}/> : <Send size={16}/>} Ask Knowledge Brain</button></div></form>
                  {chatError && <div className="error-banner"><AlertCircle size={17}/>{chatError}</div>}
                  {chatLoading && <div className="loading-panel"><LoaderCircle className="spin" size={23}/> Retrieving and evaluating documentation evidence...</div>}
                  {answer && <div className="answer-panel"><div className="answer-header"><div><span className="answer-label"><Sparkles size={14}/> RESPONSE</span><h3>Knowledge response</h3></div><StatusPill value={answer.insufficient_evidence ? 'unverified' : 'response generated'}/></div><p className="answer-text">{answer.answer || 'No answer text was returned.'}</p>
                    {(answer.insufficient_evidence || answer.escalation_required || answer.development_mode) && <div className="warning-banner"><AlertCircle size={17}/><span><strong>Human verification required</strong><br/>{answer.escalation_reason || 'This response is in development/mock mode or lacks sufficient verified evidence.'}</span></div>}
                    <div className="answer-meta"><span>Provider: {answer.model_provider || 'Not specified'}</span><span>{answer.source_count ?? 0} retrieved sources</span></div>
                    <h4 className="evidence-heading">Retrieved evidence</h4>
                    {Array.isArray(answer.sources) && answer.sources.length > 0 ? answer.sources.map((source: AnyRecord, i: number) => <div className="evidence-card" key={i}><div className="evidence-number">[{i + 1}]</div><div><strong>{source.title || source.metadata?.title || `Source ${i + 1}`}</strong><p>{source.content || source.text || source.metadata?.content || 'Retrieved document reference.'}</p>{(source.url || source.source_url || source.metadata?.url) && <a href={source.url || source.source_url || source.metadata?.url} target="_blank" rel="noreferrer">Open source <ArrowUpRight size={13}/></a>}</div></div>) : <div className="empty-state"><BookOpen size={24}/><strong>No citable evidence returned</strong><span>Do not treat this response as a verified answer.</span></div>}
                  </div>}
                  {!answer && !chatLoading && <div className="suggestions"><span>TRY ASKING</span>{['How do I configure a member directory?', 'How can I troubleshoot a login issue?', 'Where can I find billing documentation?'].map((item) => <button key={item} onClick={() => setQuestion(item)}>{item}<ArrowUpRight size={14}/></button>)}</div>}
                </div>
                <aside className="knowledge-side">
                  <div className="panel side-panel"><h3>Retrieval pipeline</h3><p className="side-description">How a query moves through the Knowledge Brain.</p>{['Question received', 'Hybrid retrieval', 'Result reranking', 'Evidence evaluation', 'Grounded response'].map((step, i) => <div className="pipeline-step" key={step}><span>{i + 1}</span><strong>{step}</strong>{i < 4 && <div className="pipeline-line"/>}</div>)}</div>
                  <div className="panel side-panel safety-panel"><ShieldCheck size={21}/><h3>Safety guardrails</h3><p>Insufficient evidence should trigger escalation rather than an invented answer. Always verify citations before relying on a response.</p></div>
                </aside>
              </div>
            </section>
          )}

          {page === 'inbox' && (
            <section className="workspace-page">
              <div className="page-title-row"><div><div className="eyebrow"><Inbox size={14}/> TASK 02 · EMAIL INTELLIGENCE</div><h1>Inbox Agent</h1><p>Review classifications, inspect drafts and record human decisions.</p></div><StatusPill value={health.inbox ? 'healthy' : 'offline'}/></div>
              <div className="inbox-summary"><div className="mini-stat"><span>Total emails</span><strong>{emails.length}</strong></div><div className="mini-stat"><span>Pending review</span><strong>{pendingEmails}</strong></div><div className="mini-stat"><span>Approved / resolved</span><strong>{emails.filter((e) => ['approved','resolved'].includes(String(e.reviewStatus || '').toLowerCase())).length}</strong></div></div>
              <div className="inbox-layout">
                <div className="panel email-list-panel">
                  <div className="list-toolbar"><div className="search-box"><Search size={16}/><input value={emailSearch} onChange={(e) => setEmailSearch(e.target.value)} placeholder="Search emails..."/></div><select value={emailFilter} onChange={(e) => setEmailFilter(e.target.value)}><option value="all">All statuses</option><option value="escalated">Escalated</option><option value="pending">Pending</option><option value="approved">Approved</option><option value="rejected">Rejected</option></select></div>
                  <div className="email-list">{filteredEmails.length === 0 ? <div className="empty-state"><Inbox size={24}/><strong>No matching emails</strong><span>Try another search or filter.</span></div> : filteredEmails.map((email, i) => <button className={`email-row ${selectedEmail?.id === email.id ? 'selected' : ''}`} key={email.id || i} onClick={() => {setSelectedEmail(email);setDraftText(email.result?.draft || email.draft || '');setFeedbackText('')}}><div className="email-avatar">{String(email.id || 'EM').slice(-2)}</div><div className="email-row-main"><div className="email-row-top"><strong>{email.subject || email.id || `Email ${i + 1}`}</strong><StatusPill value={email.reviewStatus || email.status}/></div><span>{email.sender || email.from || 'Customer message'}</span><small>{email.classification?.intent || email.result?.classification?.intent || 'General'} · {email.classification?.risk || email.result?.classification?.risk || 'Risk not specified'} risk</small></div><ChevronRight size={16}/></button>)}</div>
                </div>
                <div className="panel email-detail-panel">
                  {!selectedEmail ? <div className="empty-state detail-empty"><MessageSquare size={28}/><strong>Select an email to review</strong><span>Choose a message from the list to inspect its classification and draft.</span></div> : <><div className="detail-header"><div><span className="eyebrow">MESSAGE REVIEW</span><h3>{selectedEmail.subject || selectedEmail.id}</h3></div><StatusPill value={selectedEmail.reviewStatus || selectedEmail.status}/></div><div className="message-block"><span className="field-label">MESSAGE</span><p>{selectedEmail.body || selectedEmail.text || selectedEmail.message || 'Message content is not available in the list response.'}</p></div><div className="classification-grid"><div><span>INTENT</span><strong>{selectedEmail.classification?.intent || selectedEmail.result?.classification?.intent || 'Not available'}</strong></div><div><span>RISK</span><strong>{selectedEmail.classification?.risk || selectedEmail.result?.classification?.risk || 'Not available'}</strong></div><div><span>URGENCY</span><strong>{selectedEmail.classification?.urgency || selectedEmail.result?.classification?.urgency || 'Not available'}</strong></div></div><div className="draft-editor"><div className="field-label">RESPONSE DRAFT</div><textarea rows={6} value={draftText} onChange={(e) => setDraftText(e.target.value)} placeholder="No draft available. Add a reviewer-edited draft here..."/><button className="button button-secondary small-button" disabled={actionLoading || !draftText.trim()} onClick={() => void saveDraft()}><Check size={15}/> Save draft version</button></div><div className="draft-editor"><div className="field-label">REVIEW NOTE / FEEDBACK</div><textarea rows={2} value={feedbackText} onChange={(e) => setFeedbackText(e.target.value)} placeholder="Add reviewer feedback or explain your decision..."/><button className="text-action" disabled={actionLoading || !feedbackText.trim()} onClick={() => void submitFeedback()}>Save feedback <ArrowRight size={14}/></button></div><div className="review-actions"><button className="button button-primary" disabled={actionLoading} onClick={() => void reviewEmail('approved')}><Check size={15}/> Approve</button><button className="button button-danger" disabled={actionLoading} onClick={() => void reviewEmail('rejected')}><X size={15}/> Reject</button><button className="button button-secondary" disabled={actionLoading} onClick={() => void reviewEmail('escalated')}>Escalate</button></div><p className="micro-note"><ShieldCheck size={13}/> Decisions are recorded for workflow review. This interface does not send emails.</p></>}
                </div>
              </div>
            </section>
          )}

          {page === 'scope' && (
            <section className="workspace-page">
              <div className="page-title-row"><div><div className="eyebrow"><FileText size={14}/> TASK 03 · MEETING INTELLIGENCE</div><h1>Meeting-to-Scope</h1><p>Transform meeting changes into traceable requirements and reviewable proposals.</p></div><StatusPill value={health.scope ? 'healthy' : 'offline'}/></div>
              <div className="scope-hero panel"><div className="scope-hero-icon"><Sparkles size={24}/></div><div><h2>Turn conversations into clarity.</h2><p>Analyze a baseline meeting and its follow-up to identify scope changes, assess feasibility and estimate effort.</p></div></div>
              <form className="project-selector panel" onSubmit={analyzeProject}><div><label htmlFor="project">SELECT A SAMPLE PROJECT</label><select id="project" value={projectId} onChange={(e) => setProjectId(e.target.value)}><option value="PROJECT-001">Northstar Retail — E-commerce</option><option value="PROJECT-002">BrightPath Academy — Learning platform</option><option value="PROJECT-003">CareConnect Clinic — Appointment system</option></select></div><button className="button button-primary" disabled={scopeLoading}>{scopeLoading ? <LoaderCircle className="spin" size={16}/> : <Sparkles size={16}/>} Analyze meetings</button></form>
              {scopeError && <div className="error-banner"><AlertCircle size={17}/>{scopeError}</div>}
              {scopeLoading && <div className="panel loading-panel"><LoaderCircle className="spin" size={24}/> Comparing transcripts, checking documentation and preparing a proposal...</div>}
              {analysis && <div className="analysis-results"><div className="result-heading"><div><span className="eyebrow">ANALYSIS COMPLETE</span><h2>{analysis.project?.project_name || 'Project proposal'}</h2><p>Proposal ID: {analysis.proposal_id}</p></div><StatusPill value={analysis.status}/></div>
                <div className="scope-change-grid">{[['Added',analysis.scope_changes?.added,'green'],['Removed',analysis.scope_changes?.removed,'red'],['Modified',analysis.scope_changes?.modified,'amber'],['Unchanged',analysis.scope_changes?.unchanged,'blue'],['Out of scope',analysis.scope_changes?.out_of_scope,'purple']].map(([label, items, tone]: any) => <div className="scope-change-card" key={label}><span>{label}</span><strong className={tone}>{Array.isArray(items) ? items.length : 0}</strong></div>)}</div>
                <div className="analysis-two-col"><div className="panel"><h3>Scope comparison</h3>{['added','removed','modified','unchanged','out_of_scope'].map((key) => <div className="scope-list-group" key={key}><h4>{key.replaceAll('_',' ')} <span>{analysis.scope_changes?.[key]?.length || 0}</span></h4>{(analysis.scope_changes?.[key] || []).map((item: AnyRecord, i: number) => <div className="scope-item" key={i}><strong>{item.feature || item.statement || item.requirement || 'Requirement'}</strong><p>{item.description || item.reason || item.evidence || item.statement || 'See source meeting evidence in proposal.'}</p></div>)}</div>)}</div>
                  <div className="analysis-side"><div className="panel estimate-panel"><span className="field-label">EFFORT ESTIMATE</span><div className="estimate-number">{analysis.estimation?.summary?.minimum_person_days ?? '—'}–{analysis.estimation?.summary?.maximum_person_days ?? '—'} <small>days</small></div><p>{analysis.estimation?.summary?.confidence || 'Confidence not specified'} confidence · {analysis.estimation?.summary?.method || 'Estimation method'}</p><div className="estimate-stats"><span>Included features<strong>{analysis.estimation?.summary?.included_feature_count ?? 0}</strong></span><span>Excluded features<strong>{analysis.estimation?.summary?.excluded_feature_count ?? 0}</strong></span></div></div>
                    <div className="panel"><h3>Feasibility review</h3>{(analysis.feasibility_reviews || []).map((item: AnyRecord, i: number) => <div className="feasibility-row" key={i}><span>{item.feature}</span><StatusPill value={item.status}/></div>)}{(!analysis.feasibility_reviews || analysis.feasibility_reviews.length === 0) && <p className="muted">No feasibility checks returned.</p>}</div>
                    <div className="warning-banner"><AlertCircle size={17}/><span><strong>Human verification required</strong><br/>Feasibility and heuristic estimates must be independently reviewed before being treated as delivery commitments.</span></div>
                  </div></div>
              </div>}
              <div className="panel saved-proposals"><div className="panel-heading"><div><h3>Saved proposals</h3><p>Previously analyzed projects and review status</p></div><button className="subtle-button" onClick={() => void refreshData()}><RefreshCw size={14}/> Refresh</button></div>{proposals.length === 0 ? <div className="empty-state compact"><FileText size={24}/><strong>No proposals yet</strong><span>Analyze a project to generate your first proposal.</span></div> : proposals.map((proposal, i) => <button className="proposal-row" key={proposal.proposal_id || i} onClick={() => setSelectedProposal(proposal)}><span className="proposal-icon"><FileText size={18}/></span><span><strong>{proposal.project?.project_name || proposal.project_name || proposal.proposal_id}</strong><small>{proposal.proposal_id}</small></span><StatusPill value={proposal.status}/><ChevronRight size={16}/></button>)}</div>
            </section>
          )}

          {page === 'activity' && (
            <section className="workspace-page">
              <div className="page-title-row"><div><div className="eyebrow"><Activity size={14}/> GOVERNANCE & TRANSPARENCY</div><h1>Audit & Activity</h1><p>Review system availability and traceable workflow records.</p></div><button className="button button-secondary" onClick={() => void refreshData()}><RefreshCw size={15}/> Refresh</button></div>
              <div className="metrics-grid three-metrics"><MetricCard label="Services online" value={`${serviceCount}/3`} detail="Latest health check" icon={<Activity size={19}/>} tone="green"/><MetricCard label="Email records" value={emails.length} detail="Inbox Agent dataset" icon={<Inbox size={19}/>} tone="blue"/><MetricCard label="Proposals" value={proposals.length} detail="Saved scope analyses" icon={<FileText size={19}/>} tone="purple"/></div>
              <div className="panel"><div className="panel-heading"><div><h3>Service health</h3><p>Connectivity to the three backend APIs</p></div><span className="subtle-link">LIVE CHECK</span></div>{Object.entries({ 'Knowledge Brain': health.knowledge, 'Inbox Agent': health.inbox, 'Meeting-to-Scope': health.scope }).map(([name, online]) => <div className="health-row" key={name}><span className="health-icon"><Activity size={17}/></span><span><strong>{name}</strong><small>Local development API</small></span><StatusPill value={online ? 'healthy' : online === false ? 'offline' : 'checking'}/></div>)}</div>
              <div className="panel"><div className="panel-heading"><div><h3>Recent proposals</h3><p>Proposal records returned by Meeting-to-Scope</p></div></div>{proposals.length === 0 ? <div className="empty-state compact">No proposal records returned.</div> : proposals.map((item, i) => <div className="health-row" key={item.proposal_id || i}><span className="health-icon"><FileText size={17}/></span><span><strong>{item.project?.project_name || item.project_name || 'Project proposal'}</strong><small>{item.proposal_id}</small></span><StatusPill value={item.status}/></div>)}</div>
              <div className="panel note-panel"><ShieldCheck size={20}/><div><strong>Audit integrity note</strong><p>This workspace displays review and proposal information exposed by the backend APIs. It does not claim a complete cross-service immutable audit ledger.</p></div></div>
            </section>
          )}
        </div>

        <footer className="app-footer"><span>© 2026 NEXUS AI Operations Studio</span><span><span className="footer-dot"/> Human oversight enabled</span><span>Built for responsible AI workflows</span></footer>
      </main>

      {selectedProposal && <div className="modal-backdrop" onClick={() => setSelectedProposal(null)}><div className="review-modal" onClick={(e) => e.stopPropagation()}><div className="modal-header"><div><span className="eyebrow">PROPOSAL REVIEW</span><h2>{selectedProposal.project?.project_name || selectedProposal.project_name || 'Project proposal'}</h2></div><IconButton title="Close" onClick={() => setSelectedProposal(null)}><X size={19}/></IconButton></div><p className="modal-id">{selectedProposal.proposal_id}</p><StatusPill value={selectedProposal.status}/><div className="modal-info"><div><span>Scope changes</span><strong>{Object.values(selectedProposal.scope_changes || {}).reduce((sum: number, value: any) => sum + (Array.isArray(value) ? value.length : 0), 0)}</strong></div><div><span>Review required</span><strong>{selectedProposal.review?.required ? 'Yes' : 'No'}</strong></div></div>{selectedProposal.review?.note && <div className="warning-banner"><AlertCircle size={16}/>{selectedProposal.review.note}</div>}{selectedProposal.status === 'pending_review' && <div className="review-actions"><button className="button button-primary" disabled={actionLoading} onClick={() => void reviewProposal('approved')}><Check size={15}/> Approve proposal</button><button className="button button-danger" disabled={actionLoading} onClick={() => void reviewProposal('rejected')}><X size={15}/> Reject</button></div>}<p className="micro-note">Review decisions are recorded by the Meeting-to-Scope API. Verify unconfirmed feasibility and estimation assumptions before approval.</p></div></div>}

      {toast && <div className="toast"><CheckCircle2 size={17}/>{toast}<button onClick={() => setToast('')}><X size={15}/></button></div>}
    </div>
  )
}

export default App

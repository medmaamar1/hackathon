// src/App.tsx
import React, { useEffect, useRef, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import toast, { Toaster } from 'react-hot-toast'
import {
  BookOpen, TrendingUp, Home, Send, Upload, Plus,
  LogOut, ChevronDown, MessageSquare, Loader2, Sparkles,
  FileText, X
} from 'lucide-react'
import { useAuth, useChat, type Intent, type Message } from './lib/store'

// ── Pillar config ────────────────────────────────────────────────────────────

const PILLARS = [
  {
    id: 'auto' as const,
    label: 'Auto-detect',
    icon: Sparkles,
    color: 'text-accent',
    bg: 'bg-accent/10',
    border: 'border-accent/20',
    desc: 'I\'ll figure out what you need',
  },
  {
    id: 'explain' as const,
    label: 'Decode documents',
    icon: BookOpen,
    color: 'text-blue-400',
    bg: 'bg-blue-400/10',
    border: 'border-blue-400/20',
    desc: 'Understand bank docs & terms',
  },
  {
    id: 'plan' as const,
    label: 'Financial planner',
    icon: Home,
    color: 'text-emerald-400',
    bg: 'bg-emerald-400/10',
    border: 'border-emerald-400/20',
    desc: 'Buy house, car, build savings',
  },
  {
    id: 'wealth' as const,
    label: 'Wealth strategies',
    icon: TrendingUp,
    color: 'text-amber-400',
    bg: 'bg-amber-400/10',
    border: 'border-amber-400/20',
    desc: 'Secrets of the financially savvy',
  },
]

const INTENT_BADGE: Record<string, { label: string; color: string }> = {
  explain: { label: 'Educator', color: 'bg-blue-900/40 text-blue-300 border border-blue-500/30' },
  plan:    { label: 'Planner',  color: 'bg-emerald-900/40 text-emerald-300 border border-emerald-500/30' },
  wealth:  { label: 'Wealth',   color: 'bg-amber-900/40 text-amber-300 border border-amber-500/30' },
  unknown: { label: 'Agent',    color: 'bg-bg-card text-text-secondary border border-border' },
}

const QUICK_PROMPTS: Record<string, string[]> = {
  explain: [
    'What does APR actually mean?',
    'Explain what amortization is',
    'What should I check before signing a loan?',
    'What is a DTI ratio?',
  ],
  plan: [
    'I want to buy a house in 3 years',
    'How much car can I afford on a 2,500/month salary?',
    'How do I improve my credit score?',
    'Build me a savings plan to reach 20,000 in 2 years',
  ],
  wealth: [
    'What is an offset mortgage account?',
    'How do rich people use compound interest?',
    'Explain CD laddering',
    'How do banks profit from my savings?',
  ],
}

// ── Auth screen ───────────────────────────────────────────────────────────────

function AuthScreen() {
  const { login, register } = useAuth()
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [form, setForm] = useState({ name: '', email: '', password: '' })
  const [loading, setLoading] = useState(false)

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    try {
      if (mode === 'login') await login(form.email, form.password)
      else await register(form.name, form.email, form.password)
    } catch {
      toast.error('Authentication failed. Check credentials.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-bg-secondary flex items-center justify-center p-4">
      <motion.div
        initial={{ opacity: 0, y: 24 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full max-w-md"
      >
        {/* Logo */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl bg-accent mb-4">
            <TrendingUp className="w-7 h-7 text-white" />
          </div>
          <h1 className="text-3xl font-bold text-text-primary tracking-tight">FinAgent</h1>
          <p className="text-text-secondary mt-1">Your personal banking intelligence</p>
        </div>

        <div className="bg-bg-card border border-border rounded-2xl p-8">
          <div className="flex rounded-xl bg-bg-primary p-1 mb-6">
            {(['login', 'register'] as const).map((m) => (
              <button
                key={m}
                onClick={() => setMode(m)}
                className={`flex-1 py-2 rounded-lg text-sm font-medium transition-all ${
                  mode === m ? 'bg-accent text-white shadow' : 'text-text-secondary hover:text-text-primary'
                }`}
              >
                {m === 'login' ? 'Sign in' : 'Create account'}
              </button>
            ))}
          </div>

          <form onSubmit={submit} className="space-y-4">
            {mode === 'register' && (
              <input
                type="text"
                placeholder="Full name"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                className="w-full px-4 py-3 rounded-xl bg-bg-primary border border-border text-text-primary placeholder-text-secondary focus:outline-none focus:ring-2 focus:ring-accent"
                required
              />
            )}
            <input
              type="email"
              placeholder="Email address"
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              className="w-full px-4 py-3 rounded-xl bg-bg-primary border border-border text-text-primary placeholder-text-secondary focus:outline-none focus:ring-2 focus:ring-accent"
              required
            />
            <input
              type="password"
              placeholder="Password"
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
              className="w-full px-4 py-3 rounded-xl bg-bg-primary border border-border text-text-primary placeholder-text-secondary focus:outline-none focus:ring-2 focus:ring-accent"
              required
            />
            <button
              type="submit"
              disabled={loading}
              className="w-full py-3 rounded-xl bg-accent hover:opacity-90 text-white font-semibold transition-all disabled:opacity-50 flex items-center justify-center gap-2"
            >
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : null}
              {mode === 'login' ? 'Sign in' : 'Get started'}
            </button>
          </form>
        </div>

        <p className="text-center text-text-secondary text-xs mt-6">
          Banking education only — not financial advice. Always consult a qualified advisor.
        </p>
      </motion.div>
    </div>
  )
}

// ── Message component ─────────────────────────────────────────────────────────

function MessageBubble({ message }: { message: Message }) {
  const isUser = message.role === 'user'
  const badge = INTENT_BADGE[message.intent || 'unknown']

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      className={`flex gap-3 ${isUser ? 'flex-row-reverse' : ''}`}
    >
      {/* Avatar */}
      <div className={`w-8 h-8 rounded-full flex-shrink-0 flex items-center justify-center text-xs font-bold ${
        isUser ? 'bg-accent/20 text-accent' : 'bg-bg-card text-text-secondary border border-border'
      }`}>
        {isUser ? 'You' : 'FA'}
      </div>

      <div className={`max-w-[75%] ${isUser ? 'items-end' : 'items-start'} flex flex-col gap-1`}>
        {/* Intent badge for assistant */}
        {!isUser && message.intent && message.intent !== 'unknown' && (
          <span className={`text-[10px] px-2 py-0.5 rounded-full font-medium ${badge.color}`}>
            {badge.label}
          </span>
        )}

        {/* Bubble */}
        <div className={`rounded-2xl px-4 py-3 text-sm leading-relaxed ${
          isUser
            ? 'bg-accent text-white rounded-tr-sm shadow-lg shadow-accent/10'
            : 'bg-bg-card border border-border text-text-primary rounded-tl-sm'
        }`}>
          {isUser ? (
            message.content
          ) : (
            <div className="prose prose-sm prose-invert max-w-none prose-p:my-1 prose-headings:my-2 prose-headings:text-text-primary prose-strong:text-text-primary prose-a:text-accent">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {message.content}
              </ReactMarkdown>
              {message.isStreaming && (
                <span className="inline-block w-1.5 h-4 bg-text-secondary animate-pulse ml-0.5 align-middle" />
              )}
            </div>
          )}
        </div>

        {/* Sources */}
        {!isUser && message.sources && message.sources.length > 0 && !message.isStreaming && (
          <div className="flex flex-wrap gap-1.5 mt-1">
            {message.sources.slice(0, 3).map((s, i) => (
              <span key={i} className="text-[10px] px-2 py-0.5 bg-bg-secondary border border-border rounded-full text-text-secondary">
                📎 {s.source || 'knowledge base'}
              </span>
            ))}
          </div>
        )}
      </div>
    </motion.div>
  )
}

// ── Main App ──────────────────────────────────────────────────────────────────

export default function App() {
  const { logout, accessToken } = useAuth()
  const user = { name: 'Guest', email: 'guest@example.com' } // Mock user for bypass
  const {
    sessions, activeSessionId, messages, isLoading,
    activePillar, newSession, setSession, setActivePillar, sendMessage, uploadDocument,
  } = useChat()

  const [input, setInput] = useState('')
  const [docId, setDocId] = useState<string | null>(null)
  const [docName, setDocName] = useState<string | null>(null)
  const [uploadingDoc, setUploadingDoc] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)

  // if (!accessToken || !user) return <AuthScreen />

  const currentMessages = activeSessionId ? (messages[activeSessionId] || []) : []
  const activePillarConfig = PILLARS.find((p) => p.id === activePillar) || PILLARS[0]
  const quickPrompts = activePillar !== 'auto' ? QUICK_PROMPTS[activePillar] : QUICK_PROMPTS.explain

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [currentMessages])

  const handleSend = async () => {
    const text = input.trim()
    if (!text || isLoading) return
    if (!activeSessionId) newSession()
    setInput('')
    try {
      await sendMessage(text, docId || undefined)
      setDocId(null)
      setDocName(null)
    } catch {
      toast.error('Failed to send message')
    }
  }

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    setUploadingDoc(true)
    try {
      const id = await uploadDocument(file)
      setDocId(id)
      setDocName(file.name)
      toast.success(`${file.name} uploaded — I can now analyze it!`)
    } catch {
      toast.error('Upload failed')
    } finally {
      setUploadingDoc(false)
      e.target.value = ''
    }
  }

  return (
    <div className="flex h-screen bg-bg-primary font-sans text-text-primary overflow-hidden justify-center">
      <div className="w-full max-w-[430px] flex h-screen bg-bg-primary shadow-2xl relative border-x border-border">
        <Toaster position="top-right" />

        {/* ── Sidebar (Initially hidden on mobile, logic removed for brevity or can be triggered via menu) ── */}
        {/* For this migration, we'll keep the sidebar as a slide-over or narrow bar if width permits, 
            but the prompt asks for mobile-first container style. Let's make it a narrow fixed sidebar inside the container or hidden.
            Since max-width is 430px, a 64 (256px) sidebar is too much. Let's make it a collapsed sidebar by default or just a mobile nav.
        */}
        
        {/* ── Narrow Sidebar inside container ── */}
        <aside className="w-16 bg-bg-secondary flex flex-col shrink-0 border-r border-border items-center py-4 gap-4">
          <div className="w-10 h-10 rounded-xl bg-accent flex items-center justify-center mb-2">
            <TrendingUp className="w-5 h-5 text-white" />
          </div>
          
          <div className="flex-1 flex flex-col gap-3">
            {PILLARS.map((p) => {
              const Icon = p.icon
              return (
                <button
                  key={p.id}
                  onClick={() => setActivePillar(p.id)}
                  title={p.label}
                  className={`w-10 h-10 flex items-center justify-center rounded-xl transition-all ${
                    activePillar === p.id
                      ? 'bg-bg-card text-accent border border-border'
                      : 'text-text-secondary hover:bg-bg-card hover:text-text-primary'
                  }`}
                >
                  <Icon className="w-5 h-5" />
                </button>
              )
            })}
            
            <div className="h-px bg-border my-1 w-8 mx-auto" />
            
            <button
              onClick={() => newSession()}
              title="New conversation"
              className="w-10 h-10 flex items-center justify-center rounded-xl text-text-secondary hover:bg-bg-card hover:text-text-primary transition-all border border-dashed border-border"
            >
              <Plus className="w-5 h-5" />
            </button>
          </div>

          <div className="w-8 h-8 rounded-full bg-accent flex items-center justify-center text-[10px] font-bold text-white border border-border">
            {user.name[0].toUpperCase()}
          </div>
        </aside>

        {/* ── Main area ────────────────────────────────────────────────────────── */}
        <main className="flex-1 flex flex-col min-w-0 bg-bg-secondary relative">
          {/* Header */}
          <header className="h-14 bg-bg-secondary border-b border-border flex items-center px-4 gap-3 shrink-0">
            <div className={`flex items-center gap-2 px-3 py-1.5 rounded-lg ${activePillarConfig.bg} ${activePillarConfig.border} border`}>
              <activePillarConfig.icon className={`w-3.5 h-3.5 ${activePillarConfig.color}`} />
              <span className={`text-[10px] font-bold uppercase tracking-tight ${activePillarConfig.color}`}>{activePillarConfig.label}</span>
            </div>
            <span className="text-text-secondary/50 text-xs truncate">{activePillarConfig.desc}</span>
          </header>

          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {currentMessages.length === 0 ? (
              /* Welcome screen */
              <div className="py-8">
                <div className="text-center mb-8">
                  <div className={`inline-flex items-center justify-center w-16 h-16 rounded-3xl ${activePillarConfig.bg} mb-4 border ${activePillarConfig.border}`}>
                    <activePillarConfig.icon className={`w-8 h-8 ${activePillarConfig.color}`} />
                  </div>
                  <h2 className="text-xl font-bold text-text-primary mb-1">{activePillarConfig.label}</h2>
                  <p className="text-sm text-text-secondary px-4">{activePillarConfig.desc}</p>
                </div>

                <div className="space-y-2 px-2">
                  {quickPrompts.map((prompt) => (
                    <button
                      key={prompt}
                      onClick={() => {
                        if (!activeSessionId) newSession()
                        setInput(prompt)
                        inputRef.current?.focus()
                      }}
                      className="w-full text-left p-4 bg-bg-card rounded-2xl border border-border hover:border-accent/50 hover:bg-bg-card/80 transition-all text-sm text-text-primary group flex items-start gap-3"
                    >
                      <span className="text-accent mt-0.5 group-hover:translate-x-0.5 transition-transform">→</span>
                      <span className="flex-1">{prompt}</span>
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <div className="space-y-5">
                {currentMessages.map((msg) => (
                  <MessageBubble key={msg.id} message={msg} />
                ))}
                <div ref={messagesEndRef} />
              </div>
            )}
          </div>

          {/* Input area */}
          <div className="border-t border-border bg-bg-secondary p-4 pb-28 md:pb-8">
            <div className="relative">
              {/* Document indicator */}
              <AnimatePresence>
                {docName && (
                  <motion.div 
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: 10 }}
                    className="absolute -top-10 left-0 flex items-center gap-2 px-3 py-1.5 bg-accent/10 border border-accent/20 rounded-xl"
                  >
                    <FileText className="w-3.5 h-3.5 text-accent" />
                    <span className="text-[10px] font-medium text-accent truncate max-w-[120px]">{docName}</span>
                    <button onClick={() => { setDocId(null); setDocName(null) }} className="text-accent/50 hover:text-accent">
                      <X className="w-3 h-3" />
                    </button>
                  </motion.div>
                )}
              </AnimatePresence>

              <div className="flex items-end gap-2 bg-bg-card border border-border rounded-3xl px-4 py-2 focus-within:ring-1 focus-within:ring-accent/40 focus-within:border-accent/40 transition-all">
                {/* Upload */}
                <button
                  onClick={() => fileInputRef.current?.click()}
                  disabled={uploadingDoc}
                  className="text-text-secondary hover:text-accent transition-colors shrink-0 mb-1.5 p-1"
                >
                  {uploadingDoc ? <Loader2 className="w-5 h-5 animate-spin" /> : <Upload className="w-5 h-5" />}
                </button>
                <input ref={fileInputRef} type="file" accept=".pdf,.txt,.md" onChange={handleUpload} className="hidden" />

                {/* Textarea */}
                <textarea
                  ref={inputRef}
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend() } }}
                  placeholder="Ask anything..."
                  rows={1}
                  className="flex-1 bg-transparent resize-none focus:outline-none text-sm text-text-primary placeholder-text-secondary py-2"
                  style={{ maxHeight: '120px' }}
                />

                {/* Send */}
                <button
                  onClick={handleSend}
                  disabled={!input.trim() || isLoading}
                  className="w-9 h-9 flex items-center justify-center rounded-2xl bg-accent hover:opacity-90 text-white disabled:opacity-30 transition-all shrink-0 mb-0.5 shadow-lg shadow-accent/20"
                >
                  {isLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
                </button>
              </div>
            </div>
            <p className="text-center text-[10px] text-text-secondary/60 mt-3 font-medium tracking-tight">
              BANKING EDUCATION ONLY — NOT FINANCIAL ADVICE
            </p>
          </div>
        </main>
      </div>
    </div>
  )
}

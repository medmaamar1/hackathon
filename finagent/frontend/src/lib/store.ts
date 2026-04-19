// src/lib/store.ts
import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import axios from 'axios'

const API = import.meta.env.VITE_API_URL || ''

// ── Types ─────────────────────────────────────────────────────────────────────

export type Intent = 'explain' | 'plan' | 'wealth' | 'unknown'

export interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  intent?: Intent
  sources?: { text: string; source: string; score: number }[]
  toolOutputs?: { tool: string; input: unknown; output: string }[]
  timestamp: Date
  isStreaming?: boolean
}

export interface Session {
  id: string
  title: string
  createdAt: Date
}

// ── Auth store ────────────────────────────────────────────────────────────────

interface AuthState {
  accessToken: string | null
  refreshToken: string | null
  user: { id: string; email: string; name: string } | null
  login: (email: string, password: string) => Promise<void>
  register: (name: string, email: string, password: string) => Promise<void>
  logout: () => void
  refreshAccess: () => Promise<void>
}

export const useAuth = create<AuthState>()(
  persist(
    (set, get) => ({
      accessToken: null,
      refreshToken: null,
      user: null,

      login: async (email, password) => {
        const { data } = await axios.post(`${API}/api/v1/auth/login`, { email, password })
        set({ accessToken: data.access_token, refreshToken: data.refresh_token })
        // Fetch user info
        const me = await axios.get(`${API}/api/v1/auth/me`, {
          headers: { Authorization: `Bearer ${data.access_token}` },
        })
        set({ user: me.data })
      },

      register: async (name, email, password) => {
        const { data } = await axios.post(`${API}/api/v1/auth/register`, { name, email, password })
        set({ accessToken: data.access_token, refreshToken: data.refresh_token })
        const me = await axios.get(`${API}/api/v1/auth/me`, {
          headers: { Authorization: `Bearer ${data.access_token}` },
        })
        set({ user: me.data })
      },

      logout: () => set({ accessToken: null, refreshToken: null, user: null }),

      refreshAccess: async () => {
        const { refreshToken } = get()
        if (!refreshToken) throw new Error('No refresh token')
        const { data } = await axios.post(
          `${API}/api/v1/auth/refresh`,
          {},
          { headers: { Authorization: `Bearer ${refreshToken}` } },
        )
        set({ accessToken: data.access_token })
      },
    }),
    { name: 'finagent-auth', partialize: (s) => ({ accessToken: s.accessToken, refreshToken: s.refreshToken, user: s.user }) },
  ),
)

// ── Chat store ────────────────────────────────────────────────────────────────

interface ChatState {
  sessions: Session[]
  activeSessionId: string | null
  messages: Record<string, Message[]>
  isLoading: boolean
  activePillar: Intent | 'auto'

  newSession: () => string
  setSession: (id: string) => void
  setActivePillar: (p: Intent | 'auto') => void
  sendMessage: (content: string, documentId?: string) => Promise<void>
  uploadDocument: (file: File) => Promise<string>
}

function genId() { return Math.random().toString(36).slice(2, 10) }

export const useChat = create<ChatState>()((set, get) => ({
  sessions: [],
  activeSessionId: null,
  messages: {},
  isLoading: false,
  activePillar: 'auto',

  newSession: () => {
    const id = genId()
    const session: Session = { id, title: 'New conversation', createdAt: new Date() }
    set((s) => ({
      sessions: [session, ...s.sessions],
      activeSessionId: id,
      messages: { ...s.messages, [id]: [] },
    }))
    return id
  },

  setSession: (id) => set({ activeSessionId: id }),
  setActivePillar: (p) => set({ activePillar: p }),

  sendMessage: async (content, documentId) => {
    const { activeSessionId, messages } = get()
    const sessionId = activeSessionId || get().newSession()
    // const { accessToken } = useAuth.getState()
    // if (!accessToken) throw new Error('Not authenticated')

    // Optimistically add user message
    const userMsg: Message = {
      id: genId(),
      role: 'user',
      content,
      timestamp: new Date(),
    }
    const botMsgId = genId()
    const botMsg: Message = {
      id: botMsgId,
      role: 'assistant',
      content: '',
      timestamp: new Date(),
      isStreaming: true,
    }

    set((s) => ({
      isLoading: true,
      messages: {
        ...s.messages,
        [sessionId]: [...(s.messages[sessionId] || []), userMsg, botMsg],
      },
    }))

    // SSE streaming
    const body = JSON.stringify({ message: content, session_id: sessionId, document_id: documentId })
    const { accessToken } = useAuth.getState()
    const response = await fetch(`${API}/api/v1/chat/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
      },
      body,
    })

    const reader = response.body!.getReader()
    const decoder = new TextDecoder()
    let fullText = ''
    let intent: Intent = 'unknown'
    let sources: Message['sources'] = []

    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      const chunk = decoder.decode(value)
      const lines = chunk.split('\n').filter((l) => l.startsWith('data: '))
      for (const line of lines) {
        try {
          const event = JSON.parse(line.slice(6))
          if (event.type === 'token') {
            fullText += event.content
            set((s) => ({
              messages: {
                ...s.messages,
                [sessionId]: s.messages[sessionId].map((m) =>
                  m.id === botMsgId ? { ...m, content: fullText } : m,
                ),
              },
            }))
          } else if (event.type === 'done') {
            intent = event.intent
            sources = event.sources
            // Auto-title session from first message
            if ((messages[sessionId] || []).length === 0) {
              set((s) => ({
                sessions: s.sessions.map((sess) =>
                  sess.id === sessionId
                    ? { ...sess, title: content.slice(0, 40) }
                    : sess,
                ),
              }))
            }
          }
        } catch {
          // ignore parse errors on partial chunks
        }
      }
    }

    set((s) => ({
      isLoading: false,
      messages: {
        ...s.messages,
        [sessionId]: s.messages[sessionId].map((m) =>
          m.id === botMsgId
            ? { ...m, content: fullText, intent, sources, isStreaming: false }
            : m,
        ),
      },
    }))
  },

  uploadDocument: async (file) => {
    const { accessToken } = useAuth.getState()
    const form = new FormData()
    form.append('file', file)
    const { data } = await axios.post(`${API}/api/v1/documents/upload`, form, {
      headers: accessToken ? { Authorization: `Bearer ${accessToken}` } : {},
    })
    return data.document_id
  },
}))

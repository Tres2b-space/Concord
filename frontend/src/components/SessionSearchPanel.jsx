import { useState, useEffect } from 'react'
import { Search, Clock, MessageSquare, ChevronRight, FolderOpen } from 'lucide-react'

export function SessionSearchPanel() {
  const [mode, setMode] = useState('browse') // 'browse' or 'search'
  const [query, setQuery] = useState('')
  const [sessions, setSessions] = useState([])
  const [results, setResults] = useState([])
  const [selectedSession, setSelectedSession] = useState(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    if (mode === 'browse') {
      loadRecentSessions()
    }
  }, [mode])

  async function loadRecentSessions() {
    setLoading(true)
    // Real impl: fetch('/api/v1/session-search/recent')
    // Simulated data
    setSessions([
      {
        session_id: 'abc123',
        title: 'Concord Multi-Agent Architecture',
        updated_at: new Date().toISOString(),
        message_count: 47
      },
      {
        session_id: 'def456',
        title: 'Vision System Implementation',
        updated_at: new Date(Date.now() - 3600000).toISOString(),
        message_count: 32
      },
      {
        session_id: 'ghi789',
        title: 'TTS Integration Discussion',
        updated_at: new Date(Date.now() - 7200000).toISOString(),
        message_count: 18
      }
    ])
    setLoading(false)
  }

  async function searchSessions() {
    if (!query.trim()) return
    
    setLoading(true)
    // Real impl: fetch(`/api/v1/session-search?q=${encodeURIComponent(query)}`)
    
    // Simulated results
    await new Promise(r => setTimeout(r, 500))
    
    setResults([
      {
        session_id: 'abc123',
        message_id: 15,
        role: 'assistant',
        content: 'The Concord system uses a multi-agent architecture with specialized agents for different tasks...',
        snippet: 'The [Concord] system uses a [multi-agent] architecture with specialized agents...',
        timestamp: new Date().toISOString()
      },
      {
        session_id: 'def456',
        message_id: 8,
        role: 'user',
        content: 'How does the vision system work?',
        snippet: 'How does the [vision] system work?',
        timestamp: new Date(Date.now() - 3600000).toISOString()
      }
    ])
    
    setLoading(false)
  }

  async function loadSession(sessionId) {
    // Real impl: fetch(`/api/v1/session-search/session/${sessionId}`)
    setSelectedSession({
      session_id: sessionId,
      title: 'Session Title',
      messages: [
        { id: 1, role: 'user', content: 'User message...', timestamp: new Date().toISOString() },
        { id: 2, role: 'assistant', content: 'Assistant response...', timestamp: new Date().toISOString() }
      ]
    })
  }

  function handleKeyPress(e) {
    if (e.key === 'Enter') {
      searchSessions()
    }
  }

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="p-4 border-b border-border flex items-center gap-2">
        <Search className="w-5 h-5 text-primary" />
        <h3 className="font-semibold">Session Search</h3>
      </div>

      {/* Mode Toggle */}
      <div className="flex border-b border-border">
        <button
          onClick={() => { setMode('browse'); setSelectedSession(null) }}
          className={`flex-1 p-3 text-sm flex items-center justify-center gap-2 transition-colors ${
            mode === 'browse' 
              ? 'bg-accent text-primary border-b-2 border-primary'
              : 'text-secondary hover:text-foreground'
          }`}
        >
          <Clock className="w-4 h-4" />
          Recent
        </button>
        <button
          onClick={() => { setMode('search'); setSelectedSession(null) }}
          className={`flex-1 p-3 text-sm flex items-center justify-center gap-2 transition-colors ${
            mode === 'search' 
              ? 'bg-accent text-primary border-b-2 border-primary'
              : 'text-secondary hover:text-foreground'
          }`}
        >
          <Search className="w-4 h-4" />
          Search
        </button>
      </div>

      {/* Browse Mode */}
      {mode === 'browse' && (
        <div className="flex-1 overflow-y-auto">
          {loading ? (
            <div className="p-4 text-center text-secondary">Loading...</div>
          ) : (
            <div className="divide-y divide-border">
              {sessions.map(session => (
                <button
                  key={session.session_id}
                  onClick={() => loadSession(session.session_id)}
                  className="w-full p-4 text-left hover:bg-accent/50 transition-colors"
                >
                  <div className="flex items-start gap-3">
                    <FolderOpen className="w-5 h-5 text-primary mt-0.5" />
                    <div className="flex-1 min-w-0">
                      <div className="font-medium text-sm truncate">
                        {session.title}
                      </div>
                      <div className="text-xs text-secondary mt-1 flex items-center gap-3">
                        <span>{session.message_count} messages</span>
                        <span>•</span>
                        <span>{new Date(session.updated_at).toLocaleString()}</span>
                      </div>
                    </div>
                    <ChevronRight className="w-5 h-5 text-secondary" />
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Search Mode */}
      {mode === 'search' && (
        <>
          {/* Search Input */}
          <div className="p-3 border-b border-border flex gap-2">
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder="Search sessions (FTS5)..."
              className="flex-1 px-3 py-2 bg-input border border-border rounded-lg text-foreground text-sm focus:outline-none focus:border-ring"
            />
            <button
              onClick={searchSessions}
              disabled={loading || !query.trim()}
              className="px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:opacity-90 transition-opacity disabled:opacity-50"
            >
              Search
            </button>
          </div>

          {/* Results */}
          <div className="flex-1 overflow-y-auto">
            {loading && (
              <div className="p-4 text-center text-secondary">Searching...</div>
            )}
            
            {!loading && results.length === 0 && query && (
              <div className="flex flex-col items-center justify-center h-40 text-secondary">
                <Search className="w-8 h-8 mb-2 opacity-20" />
                <p className="text-sm">No results found</p>
              </div>
            )}
            
            {!loading && results.length > 0 && (
              <div className="divide-y divide-border">
                {results.map((result, i) => (
                  <div
                    key={`${result.session_id}-${result.message_id}`}
                    className="p-4 hover:bg-accent/50 transition-colors"
                  >
                    <div className="flex items-start gap-3 mb-2">
                      <MessageSquare className="w-4 h-4 text-primary mt-0.5" />
                      <div className="flex-1">
                        <div className="text-xs text-secondary mb-1">
                          {result.role} • {new Date(result.timestamp).toLocaleString()}
                        </div>
                        <div className="text-sm">
                          <span dangerouslySetInnerHTML={{ 
                            __html: result.snippet.replace(/\[(.*?)\]/g, '<mark class="bg-primary/30 text-primary font-medium">$1</mark>')
                          }} />
                        </div>
                      </div>
                    </div>
                    <button
                      onClick={() => loadSession(result.session_id)}
                      className="text-xs text-primary hover:underline flex items-center gap-1"
                    >
                      View session
                      <ChevronRight className="w-3 h-3" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        </>
      )}

      {/* Session Detail View */}
      {selectedSession && (
        <div className="absolute inset-0 bg-background z-10 flex flex-col">
          <div className="p-4 border-b border-border flex items-center justify-between">
            <h4 className="font-semibold">{selectedSession.title}</h4>
            <button
              onClick={() => setSelectedSession(null)}
              className="p-1 hover:bg-accent rounded transition-colors"
            >
              ✕
            </button>
          </div>
          
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {selectedSession.messages?.map(msg => (
              <div
                key={msg.id}
                className={`p-3 rounded-lg ${
                  msg.role === 'user' ? 'bg-accent' : 'bg-card'
                }`}
              >
                <div className="text-xs text-secondary mb-1">
                  {msg.role} • {new Date(msg.timestamp).toLocaleString()}
                </div>
                <div className="text-sm">{msg.content}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
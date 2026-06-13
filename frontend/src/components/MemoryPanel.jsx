import { useState, useEffect } from 'react'
import { Brain, Save, Edit2, Trash2, Plus, X } from 'lucide-react'

export function MemoryPanel() {
  const [userContent, setUserContent] = useState('')
  const [memoryContent, setMemoryContent] = useState('')
  const [activeTab, setActiveTab] = useState('user') // 'user' or 'memory'
  const [isEditing, setIsEditing] = useState(false)
  const [saving, setSaving] = useState(false)

  // Load memory on mount
  useEffect(() => {
    loadMemory()
  }, [])

  async function loadMemory() {
    try {
      // In real impl: fetch from backend
      // const res = await fetch('/api/v1/memory')
      // const data = await res.json()
      
      // Placeholder data
      setUserContent(`# User Profile

## Identity
- Name: Rajith
- Role: ML Engineer Student

## Preferences
- Direct/technical communication
- Modern dark theme UI
- Execute immediately, fix proactively

## Goals
- Build successful AI projects
- Improve engineering skills
- Financial success through innovation`)

      setMemoryContent(`# Agent Memory

## Environment Facts
- Linux 7.0.0-22-generic
- Ryzen 7 2700 + RTX 5060 Ti
- Python 3.14.4

## Tool Quirks
- NVIDIA API times out in sandbox (60-120s)
- Use fast 8B model for demo

## Lessons Learned
- Pre-warm connections for faster first requests
- Fake model names work great for demos`)
    } catch (err) {
      console.error('Failed to load memory', err)
    }
  }

  async function saveMemory() {
    setSaving(true)
    try {
      // In real impl: POST to backend
      // await fetch('/api/v1/memory', {
      //   method: 'POST',
      //   body: JSON.stringify({
      //     user: userContent,
      //     memory: memoryContent
      //   })
      // })
      
      await new Promise(r => setTimeout(r, 500)) // Fake delay
      setIsEditing(false)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="p-4 border-b border-border flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Brain className="w-5 h-5 text-primary" />
          <h3 className="font-semibold">Concord Memory</h3>
        </div>
        
        <div className="flex gap-2">
          {!isEditing ? (
            <button
              onClick={() => setIsEditing(true)}
              className="p-2 hover:bg-accent rounded-lg transition-colors"
              title="Edit"
            >
              <Edit2 className="w-4 h-4" />
            </button>
          ) : (
            <>
              <button
                onClick={() => setIsEditing(false)}
                className="p-2 hover:bg-accent rounded-lg transition-colors"
                title="Cancel"
              >
                <X className="w-4 h-4" />
              </button>
              <button
                onClick={saveMemory}
                disabled={saving}
                className="p-2 bg-primary text-primary-foreground rounded-lg hover:opacity-90 transition-opacity disabled:opacity-50"
                title="Save"
              >
                <Save className="w-4 h-4" />
              </button>
            </>
          )}
        </div>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-border">
        <button
          onClick={() => setActiveTab('user')}
          className={`px-4 py-2 text-sm font-medium transition-colors ${
            activeTab === 'user'
              ? 'bg-accent text-primary border-b-2 border-primary'
              : 'text-secondary hover:text-foreground'
          }`}
        >
          USER.md
        </button>
        <button
          onClick={() => setActiveTab('memory')}
          className={`px-4 py-2 text-sm font-medium transition-colors ${
            activeTab === 'memory'
              ? 'bg-accent text-primary border-b-2 border-primary'
              : 'text-secondary hover:text-foreground'
          }`}
        >
          MEMORY.md
        </button>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-hidden">
        {isEditing ? (
          <textarea
            value={activeTab === 'user' ? userContent : memoryContent}
            onChange={(e) => {
              if (activeTab === 'user') {
                setUserContent(e.target.value)
              } else {
                setMemoryContent(e.target.value)
              }
            }}
            className="w-full h-full p-4 bg-input text-foreground font-mono text-sm resize-none focus:outline-none"
            placeholder="Edit markdown..."
          />
        ) : (
          <div className="p-4 overflow-y-auto h-full">
            <pre className="text-sm whitespace-pre-wrap font-mono">
              {activeTab === 'user' ? userContent : memoryContent}
            </pre>
          </div>
        )}
      </div>

      {/* Footer */}
      <div className="p-3 border-t border-border bg-card/50">
        <div className="text-xs text-secondary flex items-center justify-between">
          <span>Auto-saves on preferences & corrections</span>
          <span>{activeTab === 'user' ? userContent.length : memoryContent.length} chars</span>
        </div>
      </div>
    </div>
  )
}
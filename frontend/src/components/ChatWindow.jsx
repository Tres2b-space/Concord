import { useState } from 'react'
import { useStore } from '../store/workflowStore'
import { Send, Loader } from 'lucide-react'
import axios from 'axios'

export function ChatWindow() {
  const [input, setInput] = useState('')
  const [isSending, setIsSending] = useState(false)
  const { addMessage, addOutput, updateMetrics, setCurrentAgent, setWorkflowStatus, reset } = useStore()
  
  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!input.trim() || isSending) return
    
    reset()
    setIsSending(true)
    addMessage({ role: 'user', content: input })
    
    try {
      const response = await axios.post('/api/v1/workflow/start', {
        prompt: input
      })
      
      const { outputs, metrics } = response.data
      
      // Process each agent output
      Object.entries(outputs).forEach(([agent, output]) => {
        addOutput(agent, output)
        addMessage({ 
          role: 'assistant', 
          content: output.content,
          agent 
        })
      })
      
      updateMetrics({
        totalLatency: metrics.total_latency_ms,
        totalTokens: metrics.total_tokens.total,
        agentLatencies: Object.fromEntries(
          metrics.steps_executed.map(s => [s.agent, s.latency_ms])
        )
      })
      
      setWorkflowStatus('completed')
    } catch (error) {
      addMessage({ 
        role: 'error', 
        content: `Error: ${error.message}` 
      })
      setWorkflowStatus('error')
    } finally {
      setIsSending(false)
      setInput('')
    }
  }
  
  return (
    <div className="flex flex-col h-full">
      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-6 space-y-4">
        {useStore.getState().messages.map((msg, idx) => (
          <div
            key={idx}
            className={`
              flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}
              animate-slide-in
            `}
          >
            <div
              className={`
                max-w-[80%] p-4 rounded-2xl
                ${msg.role === 'user' 
                  ? 'bg-primary text-primary-foreground' 
                  : msg.role === 'error'
                  ? 'bg-error/20 text-error border border-error/30'
                  : 'bg-card border border-border text-foreground'
                }
              `}
            >
              {msg.agent && (
                <div className="text-xs text-secondary mb-2 capitalize">
                  {msg.agent} Agent
                </div>
              )}
              <div className="whitespace-pre-wrap">{msg.content}</div>
            </div>
          </div>
        ))}
        
        {isSending && (
          <div className="flex justify-start">
            <div className="bg-surface2 border border-border p-4 rounded-2xl flex items-center gap-3">
              <Loader className="w-5 h-5 animate-spin text-accent" />
              <span className="text-secondary">Processing...</span>
            </div>
          </div>
        )}
      </div>
      
      {/* Input */}
      <form onSubmit={handleSubmit} className="p-4 border-t border-border">
        <div className="flex gap-3">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Enter your task..."
            className="flex-1 bg-input border border-border rounded-xl px-4 py-3 text-foreground
                     focus:outline-none focus:border-ring transition-colors placeholder:text-secondary"
            disabled={isSending}
          />
          <button
            type="submit"
            disabled={isSending || !input.trim()}
            className="px-6 py-3 bg-primary hover:bg-ring text-primary-foreground font-semibold 
                     rounded-xl transition-all disabled:opacity-50 disabled:cursor-not-allowed
                     flex items-center gap-2"
          >
            {isSending ? <Loader className="w-5 h-5 animate-spin" /> : <Send className="w-5 h-5" />}
            Send
          </button>
        </div>
      </form>
    </div>
  )
}
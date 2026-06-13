import { useState, useEffect } from 'react'
import { CheckCircle2, Circle, XCircle, Plus, Trash2, Play } from 'lucide-react'

export function TodoWidget() {
  const [todos, setTodos] = useState([])
  const [newTodo, setNewTodo] = useState('')
  const [summary, setSummary] = useState({ total: 0, pending: 0, in_progress: 0, completed: 0 })

  useEffect(() => {
    loadTodos()
  }, [])

  async function loadTodos() {
    // Real impl: fetch('/api/v1/todo')
    setTodos([
      { id: '1', content: 'Research APIs', status: 'completed', priority: 1 },
      { id: '2', content: 'Build Concord features', status: 'in_progress', priority: 2 },
      { id: '3', content: 'Write documentation', status: 'pending', priority: 1 },
      { id: '4', content: 'Record demo video', status: 'pending', priority: 0 }
    ])
    setSummary({ total: 4, pending: 2, in_progress: 1, completed: 1 })
  }

  async function addTodo() {
    if (!newTodo.trim()) return
    
    // Real impl: POST /api/v1/todo
    const todo = {
      id: String(Date.now()),
      content: newTodo,
      status: 'pending',
      priority: 0
    }
    
    setTodos([...todos, todo])
    setNewTodo('')
    updateSummary([...todos, todo])
  }

  async function updateStatus(id, status) {
    // Real impl: POST /api/v1/todo with merge
    const updated = todos.map(t => 
      t.id === id ? { ...t, status } : t
    )
    
    // Auto-pause others if starting
    if (status === 'in_progress') {
      updated.forEach(t => {
        if (t.id !== id && t.status === 'in_progress') {
          t.status = 'pending'
        }
      })
    }
    
    setTodos(updated)
    updateSummary(updated)
  }

  async function deleteTodo(id) {
    // Real impl: Would need delete endpoint
    const filtered = todos.filter(t => t.id !== id)
    setTodos(filtered)
    updateSummary(filtered)
  }

  function updateSummary(todoList) {
    setSummary({
      total: todoList.length,
      pending: todoList.filter(t => t.status === 'pending').length,
      in_progress: todoList.filter(t => t.status === 'in_progress').length,
      completed: todoList.filter(t => t.status === 'completed').length
    })
  }

  function getStatusIcon(status) {
    switch(status) {
      case 'completed': return <CheckCircle2 className="w-5 h-5 text-green-500" />
      case 'in_progress': return <Play className="w-5 h-5 text-blue-500" />
      case 'cancelled': return <XCircle className="w-5 h-5 text-gray-500" />
      default: return <Circle className="w-5 h-5 text-gray-400" />
    }
  }

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="p-4 border-b border-border">
        <div className="flex items-center justify-between mb-3">
          <h3 className="font-semibold">Todo List</h3>
          <div className="text-xs text-secondary">
            {summary.completed}/{summary.total} done
          </div>
        </div>
        
        {/* Progress Bar */}
        <div className="h-2 bg-accent rounded-full overflow-hidden">
          <div 
            className="h-full bg-primary transition-all duration-300"
            style={{ width: `${(summary.completed / summary.total * 100) || 0}%` }}
          />
        </div>
      </div>

      {/* Add Todo */}
      <form onSubmit={(e) => { e.preventDefault(); addTodo() }} className="p-3 border-b border-border flex gap-2">
        <input
          type="text"
          value={newTodo}
          onChange={(e) => setNewTodo(e.target.value)}
          placeholder="Add a task..."
          className="flex-1 px-3 py-2 bg-input border border-border rounded-lg text-foreground text-sm focus:outline-none focus:border-ring"
        />
        <button
          type="submit"
          className="p-2 bg-primary text-primary-foreground rounded-lg hover:opacity-90 transition-opacity"
        >
          <Plus className="w-4 h-4" />
        </button>
      </form>

      {/* Todo List */}
      <div className="flex-1 overflow-y-auto">
        {todos.map(todo => (
          <div
            key={todo.id}
            className={`p-3 border-b border-border flex items-center gap-3 hover:bg-accent/50 transition-colors ${
              todo.status === 'completed' ? 'opacity-50' : ''
            }`}
          >
            <button
              onClick={() => {
                if (todo.status === 'completed') return
                updateStatus(todo.id, todo.status === 'in_progress' ? 'pending' : 'in_progress')
              }}
              className="flex-shrink-0"
            >
              {getStatusIcon(todo.status)}
            </button>
            
            <span className={`flex-1 text-sm ${
              todo.status === 'completed' ? 'line-through text-secondary' : ''
            }`}>
              {todo.content}
            </span>
            
            {todo.priority > 0 && (
              <span className="text-xs px-2 py-0.5 bg-orange-500/20 text-orange-500 rounded-full">
                Priority
              </span>
            )}
            
            <button
              onClick={() => deleteTodo(todo.id)}
              className="p-1 text-secondary hover:text-red-500 transition-colors"
            >
              <Trash2 className="w-4 h-4" />
            </button>
          </div>
        ))}
        
        {todos.length === 0 && (
          <div className="flex flex-col items-center justify-center h-32 text-secondary">
            <Circle className="w-8 h-8 mb-2 opacity-20" />
            <div className="text-sm">No tasks yet</div>
          </div>
        )}
      </div>

      {/* Footer Stats */}
      <div className="p-3 border-t border-border bg-card/50">
        <div className="flex items-center justify-between text-xs text-secondary">
          <div className="flex items-center gap-3">
            <span className="flex items-center gap-1">
              <Circle className="w-3 h-3" />
              {summary.pending} pending
            </span>
            <span className="flex items-center gap-1">
              <Play className="w-3 h-3" />
              {summary.in_progress} active
            </span>
          </div>
        </div>
      </div>
    </div>
  )
}
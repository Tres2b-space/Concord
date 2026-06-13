import { useState } from 'react'
import { Search, FileText, Terminal as TerminalIcon, Globe, Download, Code } from 'lucide-react'

export function ToolsPanel() {
  const [activeTool, setActiveTool] = useState('terminal')
  const [command, setCommand] = useState('')
  const [output, setOutput] = useState('')

  const tools = [
    { id: 'terminal', name: 'Terminal', icon: TerminalIcon },
    { id: 'files', name: 'File Browser', icon: FileText },
    { id: 'search', name: 'Search', icon: Search },
    { id: 'web', name: 'Web Search', icon: Globe }
  ]

  async function executeCommand() {
    // Real impl: POST /api/v1/tools/terminal
    // const res = await fetch('/api/v1/tools/terminal', {
    //   method: 'POST',
    //   body: JSON.stringify({ command })
    // })
    
    setOutput(`$ ${command}\n\n[Simulated output]\nCommand executed successfully.\nIn production, this would show real terminal output.`)
  }

  return (
    <div className="flex flex-col h-full">
      {/* Tool Tabs */}
      <div className="flex border-b border-border">
        {tools.map(tool => {
          const Icon = tool.icon
          return (
            <button
              key={tool.id}
              onClick={() => setActiveTool(tool.id)}
              className={`flex-1 flex flex-col items-center gap-1 p-3 text-xs transition-colors ${
                activeTool === tool.id
                  ? 'bg-accent text-primary border-b-2 border-primary'
                  : 'text-secondary hover:text-foreground'
              }`}
            >
              <Icon className="w-4 h-4" />
              {tool.name}
            </button>
          )
        })}
      </div>

      {/* Tool Content */}
      <div className="flex-1 overflow-hidden flex flex-col">
        {activeTool === 'terminal' && (
          <>
            <div className="p-3 border-b border-border flex gap-2">
              <input
                type="text"
                value={command}
                onChange={(e) => setCommand(e.target.value)}
                onKeyPress={(e) => e.key === 'Enter' && executeCommand()}
                placeholder="Enter command..."
                className="flex-1 px-3 py-2 bg-input border border-border rounded-lg text-foreground text-sm focus:outline-none focus:border-ring"
              />
              <button
                onClick={executeCommand}
                className="px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:opacity-90 transition-opacity text-sm"
              >
                Run
              </button>
            </div>
            
            <div className="flex-1 overflow-y-auto p-4 bg-black/20">
              <pre className="text-xs font-mono whitespace-pre-wrap">
                {output || 'Ready for commands...'}
              </pre>
            </div>
          </>
        )}

        {activeTool === 'files' && (
          <div className="p-4">
            <h4 className="font-medium mb-3">File Browser</h4>
            <div className="text-sm text-secondary">
              <div className="p-3 bg-accent rounded-lg mb-2">📁 /home/rajith/Concord</div>
              <div className="p-3 bg-accent/50 rounded-lg mb-2 ml-4">📁 backend/</div>
              <div className="p-3 bg-accent/50 rounded-lg mb-2 ml-4">📁 frontend/</div>
              <div className="p-3 bg-accent/50 rounded-lg mb-2 ml-4">📁 docs/</div>
              <div className="p-3 bg-input rounded-lg ml-8">📄 README.md</div>
            </div>
          </div>
        )}

        {activeTool === 'search' && (
          <div className="p-4">
            <h4 className="font-medium mb-3">Search Files</h4>
            <input
              type="text"
              placeholder="Search pattern..."
              className="w-full px-3 py-2 bg-input border border-border rounded-lg text-foreground text-sm focus:outline-none focus:border-ring mb-3"
            />
            <div className="text-sm text-secondary">
              <div className="p-2 hover:bg-accent rounded cursor-pointer">
                📄 backend/tools/__init__.py
              </div>
              <div className="p-2 hover:bg-accent rounded cursor-pointer">
                📄 backend/memory/__init__.py
              </div>
            </div>
          </div>
        )}

        {activeTool === 'web' && (
          <div className="p-4">
            <h4 className="font-medium mb-3">Web Search</h4>
            <input
              type="text"
              placeholder="Search query..."
              className="w-full px-3 py-2 bg-input border border-border rounded-lg text-foreground text-sm focus:outline-none focus:border-ring mb-3"
            />
            <div className="text-sm space-y-3">
              <div className="p-3 bg-accent rounded">
                <div className="font-medium">Example Result 1</div>
                <div className="text-secondary text-xs mt-1">https://example.com</div>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Footer */}
      <div className="p-2 border-t border-border bg-card/50">
        <div className="text-xs text-secondary flex items-center justify-between">
          <span>All tools accessible to agents</span>
          <Code className="w-3 h-3" />
        </div>
      </div>
    </div>
  )
}
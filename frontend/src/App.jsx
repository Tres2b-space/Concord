import { useState } from 'react'
import { useStore } from './store/workflowStore'
import { ChatWindow } from './components/ChatWindow'
import { AgentActivityPanel } from './components/AgentActivityPanel'
import { AnalyticsPanel } from './components/AnalyticsPanel'
import { MemoryPanel } from './components/MemoryPanel'
import { SkillsBrowser } from './components/SkillsBrowser'
import { CronScheduler } from './components/CronScheduler'
import { TodoWidget } from './components/TodoWidget'
import { ToolsPanel } from './components/ToolsPanel'
import { VisionPanel } from './components/VisionPanel'
import { TTSPanel } from './components/TTSPanel'
import { SessionSearchPanel } from './components/SessionSearchPanel'
import { MessageSquare, Brain, BookOpen, Clock, CheckSquare, Hammer, Eye, Volume2, Search } from 'lucide-react'

export function App() {
  const { outputs, workflowStatus, currentAgent, currentStep, totalSteps } = useStore()

  const [rightPanel, setRightPanel] = useState('agents')
  const [showRightPanel, setShowRightPanel] = useState(true)

  const isRunning = workflowStatus === 'running'
  const outputEntries = Object.values(outputs || {})
  const totalTokens = outputEntries.reduce((sum, o) => sum + (o?.tokens?.total || 0), 0)

  const panels = {
    agents: { title: 'Agent Activity', component: AgentActivityPanel, icon: Brain },
    analytics: { title: 'Analytics', component: AnalyticsPanel, icon: MessageSquare },
    memory: { title: 'Concord Memory', component: MemoryPanel, icon: BookOpen },
    skills: { title: 'Skills Library', component: SkillsBrowser, icon: Clock },
    cron: { title: 'Scheduler', component: CronScheduler, icon: Clock },
    todo: { title: 'Todo List', component: TodoWidget, icon: CheckSquare },
    tools: { title: 'Tools', component: ToolsPanel, icon: Hammer },
    vision: { title: 'Vision', component: VisionPanel, icon: Eye },
    tts: { title: 'Text-to-Speech', component: TTSPanel, icon: Volume2 },
    search: { title: 'Session Search', component: SessionSearchPanel, icon: Search }
  }

  const ActivePanel = panels[rightPanel]?.component
  const ActiveIcon = panels[rightPanel]?.icon

  return (
    <div className="flex h-screen bg-background text-foreground">
      {/* Left - Chat */}
      <main className="flex-1 flex flex-col min-w-0 border-r border-border">
        <ChatWindow />
      </main>

      {/* Right - Collapsible Panel */}
      {showRightPanel && ActivePanel && (
        <aside className="w-[450px] flex flex-col bg-card/30">
          {/* Panel Header */}
          <div className="p-3 border-b border-border flex items-center justify-between">
            <div className="flex items-center gap-2">
              {ActiveIcon && <ActiveIcon className="w-4 h-4 text-primary" />}
              <h2 className="font-semibold text-sm">{panels[rightPanel]?.title}</h2>
            </div>
            <button onClick={() => setShowRightPanel(false)} className="p-1 hover:bg-accent rounded transition-colors text-gray-500">
              x
            </button>
          </div>

          {/* Panel Content */}
          <div className="flex-1 overflow-auto p-4">
            <ActivePanel />
          </div>
        </aside>
      )}

      {/* Running progress bar */}
      {isRunning && (
        <div className="fixed top-0 left-0 right-0 h-1 bg-gray-900 z-50">
          <div className="h-full bg-gradient-to-r from-blue-500 via-purple-500 to-cyan-500 transition-all duration-500" style={{ width: ((currentStep || 0) / (totalSteps || 4)) * 100 + '%' }} />
        </div>
      )}

      {/* Bottom Panel Selector */}
      <div className="fixed bottom-4 right-4 flex gap-1 bg-card/95 backdrop-blur-sm rounded-xl p-2 shadow-2xl border border-border">
        {!showRightPanel && (
          <button onClick={() => setShowRightPanel(true)} className="p-2 hover:bg-accent rounded-lg transition-colors text-gray-400" title="Show Panel">
            ...
          </button>
        )}

        {Object.entries(panels).map(function(entry) {
          var key = entry[0]
          var panel = entry[1]
          var Icon = panel.icon
          var isActive = rightPanel === key && showRightPanel
          return (
            <button
              key={key}
              onClick={function() { setRightPanel(key); setShowRightPanel(true) }}
              className={'p-2 rounded-lg transition-all flex flex-col items-center gap-0.5 ' + (isActive ? 'bg-primary text-primary-foreground' : 'hover:bg-accent text-gray-400 hover:text-gray-200')}
              title={panel.title}
            >
              <Icon className="w-4 h-4" />
              <span className="text-[10px]">{panel.title.split(' ')[0]}</span>
            </button>
          )
        })}
      </div>
    </div>
  )
}

import { useStore } from '../store/workflowStore'
import { Activity, Brain, Code, MessageSquare, Sparkles, CheckCircle2, Loader2 } from 'lucide-react'

const agentConfig = {
  planner: {
    icon: Brain,
    color: 'text-planner',
    bgColor: 'bg-planner/10',
    borderColor: 'border-planner/30'
  },
  research: {
    icon: Activity,
    color: 'text-research',
    bgColor: 'bg-research/10',
    borderColor: 'border-research/30'
  },
  coding: {
    icon: Code,
    color: 'text-coding',
    bgColor: 'bg-coding/10',
    borderColor: 'border-coding/30'
  },
  explainer: {
    icon: MessageSquare,
    color: 'text-explainer',
    bgColor: 'bg-explainer/10',
    borderColor: 'border-explainer/30'
  }
}

function AgentCard({ agent, status, model, latency, tokens, isActive, isCompleted }) {
  const config = agentConfig[agent] || agentConfig.planner
  const Icon = config.icon
  
  return (
    <div className={`
      relative p-4 rounded-xl border transition-all duration-300
      ${isActive 
        ? `${config.borderColor} ${config.bgColor} scale-[1.02] shadow-lg` 
        : 'border-border hover:border-ring/50'
      }
      ${isCompleted ? 'opacity-70' : ''}
    `}>
      {/* Status Indicator */}
      <div className="absolute top-4 right-4">
        {status === 'running' && (
          <Loader2 className="w-4 h-4 text-primary animate-spin" />
        )}
        {isCompleted && (
          <CheckCircle2 className="w-4 h-4 text-success" />
        )}
        {isActive && (
          <Sparkles className="w-4 h-4 text-primary animate-pulse" />
        )}
      </div>
      
      {/* Agent Icon & Name */}
      <div className="flex items-center gap-3 mb-3">
        <div className={`w-10 h-10 rounded-lg ${config.bgColor} flex items-center justify-center`}>
          <Icon className={`w-5 h-5 ${config.color}`} />
        </div>
        <div>
          <h3 className="font-semibold capitalize">{agent}</h3>
          <p className="text-xs text-secondary">{model?.model || 'Loading...'}</p>
        </div>
      </div>
      
      {/* Metrics */}
      <div className="grid grid-cols-2 gap-2 text-sm">
        {latency && (
          <div className="bg-secondary/50 rounded-md px-2 py-1.5">
            <div className="text-xs text-secondary">Latency</div>
            <div className="font-mono">{latency.toFixed(0)}ms</div>
          </div>
        )}
        {tokens && (
          <div className="bg-secondary/50 rounded-md px-2 py-1.5">
            <div className="text-xs text-secondary">Tokens</div>
            <div className="font-mono">{tokens.toLocaleString()}</div>
          </div>
        )}
        {!latency && !tokens && (
          <div className="col-span-2 text-xs text-secondary py-1.5">
            {status === 'running' ? 'Processing...' : 'Waiting'}
          </div>
        )}
      </div>
      
      {/* Progress Bar for active agent */}
      {isActive && (
        <div className="mt-3 h-0.5 bg-secondary rounded-full overflow-hidden">
          <div className="h-full bg-primary rounded-full animate-pulse-slow" style={{ width: '60%' }} />
        </div>
      )}
    </div>
  )
}

export function AgentActivityPanel() {
  const { currentAgent, models, metrics, outputs } = useStore()
  
  const agents = ['planner', 'research', 'coding', 'explainer']
  
  return (
    <div className="p-4 space-y-3">
      {agents.map((agent) => {
        const output = outputs[agent]
        const isActive = currentAgent === agent
        const isCompleted = !!output
        
        return (
          <AgentCard
            key={agent}
            agent={agent}
            isActive={isActive}
            isCompleted={isCompleted}
            status={isActive ? 'running' : isCompleted ? 'completed' : 'idle'}
            model={models[agent]}
            latency={output?.latency_ms || metrics.agentLatencies[agent]}
            tokens={output?.tokens?.total}
          />
        )
      })}
    </div>
  )
}
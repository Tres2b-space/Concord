import { useStore } from '../store/workflowStore'
import { Clock, Zap, Hash } from 'lucide-react'

export function WorkflowTimeline() {
  const { workflowStatus, currentStep, totalSteps, metrics, outputs } = useStore()
  
  const steps = [
    { id: 'planner', label: 'Planning' },
    { id: 'research', label: 'Research' },
    { id: 'coding', label: 'Coding' },
    { id: 'explainer', label: 'Explanation' }
  ]
  
  return (
    <div className="p-6 border-t border-border">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-sm font-semibold text-secondary">Workflow Progress</h3>
        <span className="text-xs text-secondary">
          {currentStep + 1} of {totalSteps}
        </span>
      </div>
      
      {/* Progress Bar */}
      <div className="flex gap-2 mb-6">
        {steps.map((step, idx) => (
          <div
            key={step.id}
            className={`
              flex-1 h-2 rounded-full transition-all duration-500
              ${idx <= currentStep 
                ? 'bg-accent' 
                : 'bg-surface2'
              }
            `}
          />
        ))}
      </div>
      
      {/* Step Indicators */}
      <div className="flex justify-between">
        {steps.map((step, idx) => (
          <div
            key={step.id}
            className={`
              flex flex-col items-center gap-2 transition-all duration-300
              ${idx === currentStep ? 'scale-110' : 'opacity-50'}
            `}
          >
            <div
              className={`
                w-8 h-8 rounded-full flex items-center justify-center text-sm font-semibold
                ${idx < currentStep 
                  ? 'bg-success text-white' 
                  : idx === currentStep
                  ? 'bg-accent text-white'
                  : 'bg-surface2 text-secondary'
                }
              `}
            >
              {idx < currentStep ? '✓' : idx + 1}
            </div>
            <span className="text-xs text-secondary">{step.label}</span>
            {outputs[step.id] && (
              <span className="text-xs text-success">✓</span>
            )}
          </div>
        ))}
      </div>
      
      {/* Metrics */}
      {metrics.totalLatency > 0 && (
        <div className="grid grid-cols-3 gap-4 mt-6 pt-4 border-t border-border">
          <div className="flex items-center gap-2">
            <Clock className="w-4 h-4 text-secondary" />
            <div>
              <div className="text-xs text-secondary">Total Time</div>
              <div className="font-mono font-semibold">{metrics.totalLatency.toFixed(0)}ms</div>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Zap className="w-4 h-4 text-secondary" />
            <div>
              <div className="text-xs text-secondary">Tokens</div>
              <div className="font-mono font-semibold">{metrics.totalTokens}</div>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Hash className="w-4 h-4 text-secondary" />
            <div>
              <div className="text-xs text-secondary">Agents</div>
              <div className="font-mono font-semibold">{Object.keys(outputs).length}/4</div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
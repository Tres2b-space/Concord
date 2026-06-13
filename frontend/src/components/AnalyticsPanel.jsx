import { useStore } from '../store/workflowStore'
import { TrendingUp, Clock, Coins, Zap, Target, BarChart3 } from 'lucide-react'

export function AnalyticsPanel() {
  const { metrics, outputs, workflowStatus } = useStore()
  
  // Calculate predictions
  const totalSteps = 4
  const completedSteps = Object.keys(outputs).length
  const progressPercent = (completedSteps / totalSteps) * 100
  
  // Predict completion time based on current pace
  const avgLatency = metrics.totalLatency / Math.max(completedSteps, 1)
  const remainingSteps = totalSteps - completedSteps
  const predictedTime = avgLatency * remainingSteps
  
  return (
    <div className="p-4 space-y-4">
      <h3 className="font-semibold mb-4 flex items-center gap-2">
        <BarChart3 className="w-4 h-4" />
        Analytics & Predictions
      </h3>
      
      {/* Progress */}
      <div className="bg-card rounded-lg p-4 border border-border">
        <div className="flex items-center justify-between mb-2">
          <span className="text-sm text-secondary">Progress</span>
          <span className="text-sm font-medium">{progressPercent.toFixed(0)}%</span>
        </div>
        <div className="h-2 bg-secondary rounded-full overflow-hidden">
          <div 
            className="h-full bg-gradient-to-r from-planner to-explainer transition-all duration-500"
            style={{ width: `${progressPercent}%` }}
          />
        </div>
        <div className="mt-2 text-xs text-secondary">
          {completedSteps}/{totalSteps} agents completed
        </div>
      </div>
      
      {/* Predictions Card */}
      {completedSteps > 0 && (
        <div className="bg-card rounded-lg p-4 border border-border">
          <h4 className="text-sm font-medium mb-3 flex items-center gap-2">
            <Target className="w-4 h-4 text-info" />
            Predictions
          </h4>
          
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs text-secondary">Time Remaining</span>
              <span className="text-sm font-mono">~{(predictedTime / 1000).toFixed(1)}s</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-xs text-secondary">Total Est. Time</span>
              <span className="text-sm font-mono">~{((metrics.totalLatency + predictedTime) / 1000).toFixed(1)}s</span>
            </div>
          </div>
        </div>
      )}
      
      {/* Performance Stats */}
      <div className="grid grid-cols-2 gap-2">
        <div className="bg-card rounded-lg p-3 border border-border">
          <div className="flex items-center gap-2 mb-2">
            <Zap className="w-4 h-4 text-warning" />
            <span className="text-xs text-secondary">Avg Latency</span>
          </div>
          <div className="text-lg font-mono">
            {(metrics.totalLatency / Math.max(completedSteps, 1)).toFixed(0)}ms
          </div>
        </div>
        
        <div className="bg-card rounded-lg p-3 border border-border">
          <div className="flex items-center gap-2 mb-2">
            <Coins className="w-4 h-4 text-success" />
            <span className="text-xs text-secondary">Tokens/s</span>
          </div>
          <div className="text-lg font-mono">
            {(metrics.totalTokens / Math.max(metrics.totalLatency / 1000, 1)).toFixed(0)}
          </div>
        </div>
      </div>
      
      {/* Performance Tip */}
      {metrics.totalLatency > 30000 && (
        <div className="bg-warning/10 border border-warning/30 rounded-lg p-3">
          <div className="text-xs text-warning mb-1 flex items-center gap-1">
            <Clock className="w-3 h-3" />
            Slow Agent Detected
          </div>
          <p className="text-xs text-secondary">
            Consider enabling parallel execution or using a faster model for this agent.
          </p>
        </div>
      )}
    </div>
  )
}
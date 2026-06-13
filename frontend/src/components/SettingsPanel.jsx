import { useStore } from '../store/workflowStore'
import { Settings, X } from 'lucide-react'
import { useState } from 'react'

const AVAILABLE_MODELS = [
  { value: 'gemma-3n-e2b', label: 'Gemma 3N E2B' },
  { value: 'gpt-oss-120b', label: 'GPT-OSS 120B' },
  { value: 'qwen3-coder-480b', label: 'Qwen3 Coder 480B' },
  { value: 'nemotron-340b', label: 'Nemotron 340B' },
  { value: 'phi-4', label: 'Phi-4' }
]

export function SettingsPanel({ onClose }) {
  const { models, updateModel } = useStore()
  const [localModels, setLocalModels] = useState(models)
  
  const handleModelChange = (agent, newModel) => {
    const updated = { ...localModels, [agent]: { ...localModels[agent], model: newModel } }
    setLocalModels(updated)
    updateModel(agent, updated[agent])
  }
  
  return (
    <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50">
      <div className="bg-surface border border-border rounded-2xl w-full max-w-md p-6 animate-slide-in">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <Settings className="w-5 h-5" />
            Model Configuration
          </h2>
          <button onClick={onClose} className="text-secondary hover:text-white">
            <X className="w-5 h-5" />
          </button>
        </div>
        
        <div className="space-y-4">
          {Object.entries(localModels).map(([agent, config]) => (
            <div key={agent} className="space-y-2">
              <label className="text-sm text-secondary capitalize">{agent} Agent</label>
              <select
                value={config.model}
                onChange={(e) => handleModelChange(agent, e.target.value)}
                className="w-full bg-surface2 border border-border rounded-lg px-3 py-2 
                         text-sm focus:outline-none focus:border-accent"
              >
                {AVAILABLE_MODELS.map((model) => (
                  <option key={model.value} value={model.value}>
                    {model.label}
                  </option>
                ))}
              </select>
              <div className="text-xs text-secondary">
                Provider: {config.provider}
              </div>
            </div>
          ))}
        </div>
        
        <div className="mt-6 pt-4 border-t border-border">
          <button
            onClick={onClose}
            className="w-full py-2 bg-accent hover:bg-white text-black font-semibold 
                     rounded-lg transition-colors"
          >
            Done
          </button>
        </div>
      </div>
    </div>
  )
}
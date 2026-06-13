import { create } from 'zustand'

export const useStore = create((set, get) => ({
  // Workflow state
  workflowStatus: 'idle', // idle, running, completed, error
  workflowId: null,
  currentAgent: null,
  currentStep: 0,
  totalSteps: 4,
  
  // Agent outputs
  outputs: {},
  
  // Performance metrics
  metrics: {
    totalLatency: 0,
    totalTokens: 0,
    agentLatencies: {}
  },
  
  // Model configurations
  models: {
    planner: { model: 'gemma-3n-e2b', provider: 'nvidia' },
    reasoning: { model: 'gpt-oss-120b', provider: 'nvidia' },
    coding: { model: 'qwen3-coder-480b', provider: 'nvidia' },
    explainer: { model: 'nemotron-340b', provider: 'nvidia' }
  },
  
  // Chat history
  messages: [],
  
  // Actions
  setWorkflowStatus: (status) => set({ workflowStatus: status }),
  setWorkflowId: (id) => set({ workflowId: id }),
  setCurrentAgent: (agent) => set({ currentAgent: agent }),
  setCurrentStep: (step) => set({ currentStep: step }),
  
  addOutput: (agent, output) => set((state) => ({
    outputs: { ...state.outputs, [agent]: output }
  })),
  
  updateMetrics: (metrics) => set((state) => ({
    metrics: { ...state.metrics, ...metrics }
  })),
  
  updateModel: (agent, modelConfig) => set((state) => ({
    models: { ...state.models, [agent]: modelConfig }
  })),
  
  addMessage: (message) => set((state) => ({
    messages: [...state.messages, message]
  })),
  
  reset: () => set({
    workflowStatus: 'idle',
    workflowId: null,
    currentAgent: null,
    currentStep: 0,
    outputs: {},
    metrics: { totalLatency: 0, totalTokens: 0, agentLatencies: {} }
  })
}))
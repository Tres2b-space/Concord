# Concord Architecture

## System Overview

Concord is a multi-agent orchestration platform built with a modular, scalable architecture.

```
┌─────────────────────────────────────────────────────────────┐
│                      Frontend (React)                        │
│  ┌──────────┐  ┌──────────────┐  ┌─────────────┐           │
│  │  Chat    │  │   Activity   │  │   Timeline  │           │
│  │  Window  │  │    Panel     │  │   +Metrics  │           │
│  └──────────┘  └──────────────┘  └─────────────┘           │
└─────────────────────────────────────────────────────────────┘
                            │
                    WebSocket / REST
                            │
┌─────────────────────────────────────────────────────────────┐
│                 Backend (FastAPI)                            │
│  ┌──────────────────────────────────────────────────────┐   │
│  │                  Workflow Engine                      │   │
│  │  Orchestrates: Planner → Research → Coding → Explainer │   │
│  └──────────────────────────────────────────────────────┘   │
│         │                    │                    │          │
│         ▼                    ▼                    ▼          │
│  ┌─────────────┐     ┌─────────────┐     ┌─────────────┐    │
│  │   Agent     │     │   Memory    │     │   NVIDIA    │    │
│  │  Registry   │     │   Manager   │     │  Provider   │    │
│  └─────────────┘     └─────────────┘     └─────────────┘    │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
              ┌─────────────────────────┐
              │   NVIDIA API (HTTP)     │
              │  - gemma-3n-e2b         │
              │  - gpt-oss-120b         │
              │  - qwen3-coder-480b     │
              │  - nemotron-340b        │
              └─────────────────────────┘
```

## Core Components

### 1. Workflow Engine (`backend/workflow/engine.py`)

**Responsibilities:**
- Execute multi-agent workflows
- Manage agent transitions
- Track workflow state
- Broadcast real-time events via WebSocket

**Key Methods:**
- `execute(prompt, steps)` - Run full workflow
- `execute_single_agent(agent_type, prompt)` - Run single agent
- `get_status()` - Current workflow state
- `_broadcast(event_type, data)` - WebSocket events

### 2. Agent Registry (`backend/agents/registry.py`)

**Responsibilities:**
- Manage agent instances
- Per-agent model configuration
- Agent lifecycle (create, update, execute)

**Model Configuration:**
```python
{
  "planner": {"model": "gemma-3n-e2b", "temperature": 0.3},
  "reasoning": {"model": "gpt-oss-120b", "temperature": 0.2},
  "coding": {"model": "qwen3-coder-480b", "temperature": 0.1},
  "explainer": {"model": "nemotron-340b", "temperature": 0.5}
}
```

### 3. Memory Manager (`backend/memory/manager.py`)

**Layers:**

| Layer | Purpose | Max Size |
|-------|---------|----------|
| **Short-Term Memory** | Current task/workflow state | 50 entries |
| **Agent Memory** | Per-agent history | 20 per agent |
| **Session Memory** | Full conversation | 200 entries |
| **Context Compressor** | Prevent context explosion | Configurable |

**Features:**
- Automatic compression when limits exceeded
- Workflow state tracking
- Agent context retrieval

### 4. NVIDIA Provider (`backend/providers/nvidia_provider.py`)

**Optimizations:**
- Connection pooling (configurable pool size)
- Response caching (TTL-based)
- Async HTTP client (httpx)
- Streaming support

**API Methods:**
- `complete(model, prompt, ...)` - Standard completion
- `stream_complete(model, prompt)` - Token streaming

### 5. Agent Types

| Agent | Purpose | Default Model | Temperature |
|-------|---------|---------------|-------------|
| **Planner** | Task decomposition | gemma-3n-e2b | 0.3 |
| **Research** | Information gathering | gpt-oss-120b | 0.5 |
| **Coding** | Code generation | qwen3-coder-480b | 0.1 |
| **Explainer** | Clear explanations | nemotron-340b | 0.5 |

## Data Flow

### Full Workflow Execution

```
1. User submits prompt via UI
         ↓
2. Frontend POST /api/v1/workflow/start
         ↓
3. WorkflowEngine.execute() starts
         ↓
4. For each step (planner → research → coding → explainer):
   a. Set active agent in memory
   b. Broadcast "agent_start" via WebSocket
   c. Get agent from registry with model config
   d. Execute agent with context
   e. Store output in memory + results
   f. Broadcast "agent_complete" with metrics
         ↓
5. Return aggregated results to frontend
         ↓
6. Display in chat + update timeline
```

### Real-Time Events (WebSocket)

| Event | Payload |
|-------|---------|
| `workflow_start` | workflow_id, prompt, steps |
| `agent_start` | agent_type, step index |
| `agent_complete` | latency, tokens, model |
| `workflow_complete` | full results, metrics |
| `workflow_error` | error message |

## Performance Optimizations

### Latency Reduction

1. **Connection Pooling**: Reuse HTTP connections (pool size: 10)
2. **Async Execution**: FastAPI + httpx async client
3. **Response Caching**: Cache identical requests (TTL: 300s)
4. **Streaming**: Token-by-token responses for long outputs
5. **Context Compression**: Reduce token count for long sessions

### Memory Efficiency

- Trim STM to 50 entries (FIFO)
- Per-agent memory limit (20 entries)
- Automatic summarization of old context
- Configurable token limits

## Configuration

All settings via `backend/config.py` and `.env`:

```python
# Performance
MAX_CONCURRENT_AGENTS = 4
REQUEST_TIMEOUT = 120  # seconds
CONNECTION_POOL_SIZE = 10
ENABLE_CACHING = True
CACHE_TTL_SECONDS = 300

# Memory
MAX_CONTEXT_LENGTH = 4096
COMPRESSION_THRESHOLD = 3000
```

## Security

- API keys via environment variables only
- No hardcoded credentials
- CORS configured for frontend origin
- Input validation via Pydantic

## Scalability Considerations

- Stateless agents (easy horizontal scaling)
- WebSocket for real-time updates
- Async architecture (high concurrency)
- Provider abstraction (support multiple backends)
# Concord Agents

## Agent Specifications

Concord uses four specialized agents, each optimized for a specific role in the workflow.

---

## 1. Planner Agent

**Purpose:** Break down user requests into actionable, sequential steps.

**Default Model:** `gemma-3n-e2b`  
**Temperature:** 0.3 (low temperature for structured planning)

### System Prompt

```
You are a Planning Agent. Your role is to:
1. Analyze the user's request
2. Break it down into clear, sequential steps
3. Identify which agents should handle each step
4. Define success criteria

Output format:
- Overview: Brief summary of the task
- Steps: Numbered list with agent assignments
- Success Criteria: What constitutes completion
```

### Input

```json
{
  "prompt": "Build a REST API for a todo app"
}
```

### Output

```json
{
  "content": "...",
  "agent_type": "planner",
  "step": "planning",
  "tokens": {...},
  "latency_ms": 234,
  "model": "gemma-3n-e2b"
}
```

---

## 2. Research Agent

**Purpose:** Gather information and research topics relevant to the task.

**Default Model:** `gpt-oss-120b`  
**Temperature:** 0.5 (balanced for exploration)

### System Prompt

```
You are a Research Agent. Your role is to:
1. Identify key information needed
2. Search and gather relevant data
3. Synthesize findings
4. Present structured research output

Output format:
- Key Findings: Bullet points of important information
- Sources: Where information came from
- Gaps: What's still unknown
- Recommendations: Next steps based on research
```

### Input

```json
{
  "prompt": "REST API best practices for todo apps",
  "context": "Planning output from previous step"
}
```

---

## 3. Coding Agent

**Purpose:** Write clean, efficient, well-documented code.

**Default Model:** `qwen3-coder-480b`  
**Temperature:** 0.1 (very low for deterministic code)  
**Max Tokens:** 4096

### System Prompt

```
You are a Coding Agent. Your role is to:
1. Write clean, efficient, well-documented code
2. Follow best practices and design patterns
3. Include error handling and edge cases
4. Add comments and docstrings

Output format:
- Code: Properly formatted code blocks
- Explanation: What the code does
- Testing: How to verify it works
- Notes: Any important considerations
```

### Input

```json
{
  "prompt": "Implement FastAPI endpoints for todo CRUD",
  "context": "Research findings + planning steps",
  "requirements": "Use SQLAlchemy, async, include tests"
}
```

---

## 4. Explainer Agent

**Purpose:** Explain complex topics, code, and decisions clearly.

**Default Model:** `nemotron-340b`  
**Temperature:** 0.5 (balanced for clarity)

### System Prompt

```
You are an Explainer Agent. Your role is to:
1. Break down complex concepts
2. Use clear, accessible language
3. Provide examples and analogies
4. Structure explanations logically

Output format:
- Summary: One-paragraph overview
- Key Concepts: Bullet points of main ideas
- Detailed Explanation: Step-by-step breakdown
- Examples: Concrete illustrations
- Common Misunderstandings: What to avoid
```

### Input

```json
{
  "prompt": "Explain the generated code architecture",
  "audience": "Intermediate Python developers"
}
```

---

## Agent Registry

All agents are managed via the `AgentRegistry`:

```python
from backend.agents import AgentRegistry

registry = AgentRegistry()

# Get agent
planner = registry.get_agent("planner")

# Update model
registry.update_model(
    "coding",
    model="custom-model-120b",
    provider="nvidia",
    temperature=0.2
)

# Execute agent
output = await registry.execute_agent(
    "research",
    {"prompt": "Research topic..."}
)
```

## Model Configuration

Models can be configured per-agent in `backend/config.py`:

```python
from pydantic_settings import BaseSettings

class AgentModelConfig(BaseSettings):
    provider: str = "nvidia"
    model: str
    temperature: float = 0.7
    max_tokens: Optional[int] = None

# Per-agent config
PLANNER_MODEL = AgentModelConfig(
    provider="nvidia",
    model="gemma-3n-e2b",
    temperature=0.3
)
```

## Available NVIDIA Models

| Model | Best For | Context | Latency |
|-------|----------|---------|---------|
| `gemma-3n-e2b` | Planning, structured output | 8K | Low |
| `gpt-oss-120b` | Reasoning, analysis | 128K | Medium |
| `qwen3-coder-480b` | Code generation | 32K | Medium |
| `nemotron-340b` | Explanation, chat | 128K | Medium |
| `phi-4` | Fast inference | 8K | Low |

## Adding New Agents

1. Create agent class in `backend/agents/agents.py`:

```python
class CustomAgent(BaseAgent):
    SYSTEM_PROMPT = "..."
    
    async def execute(self, input_data: Dict) -> AgentOutput:
        # Implementation
```

2. Register in `AGENT_CLASSES`:

```python
AGENT_CLASSES = {
    "planner": PlannerAgent,
    "custom": CustomAgent  # Add here
}
```

3. Configure model in `backend/config.py`:

```python
CUSTOM_MODEL = AgentModelConfig(
    provider="nvidia",
    model="your-model",
    temperature=0.5
)
```

## Agent Output Format

All agents return standardized `AgentOutput`:

```python
@dataclass
class AgentOutput:
    content: str           # Generated text
    agent_type: str        # e.g., "planner"
    step: str              # e.g., "planning"
    tokens: Dict           # Token usage
    latency_ms: float      # Response time
    model: str             # Model used
    cached: bool           # From cache?
    metadata: Dict         # Extra info
```

## Memory Integration

Each agent output is stored in:

- **Short-Term Memory**: Immediate context for next agent
- **Agent Memory**: Historical outputs per agent type
- **Session Memory**: Full conversation history

```python
# Add to memory
memory.add_agent_output(
    agent="coding",
    content=agent_output.content,
    step="code_generation"
)

# Retrieve context for next agent
context = memory.get_agent_context("explainer")
```
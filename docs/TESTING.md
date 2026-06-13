# Concord Testing Strategy

## Test Pyramid

```
         /\
        /  \
       / E2E \      Manual + Playwright
      /--------\
     /          \
    / Integration \   API Tests + WebSocket
   /--------------\
  /                \
 /    Unit Tests    \  Pytest + Jest
/--------------------\
```

---

## Backend Tests (Pytest)

### Setup

```bash
pip install pytest pytest-asyncio pytest-httpx
```

### Test Structure

```
tests/
├── __init__.py
├── conftest.py           # Fixtures
├── test_agents.py        # Agent tests
├── test_memory.py        # Memory manager tests
├── test_workflow.py      # Workflow engine tests
├── test_provider.py      # NVIDIA provider tests
└── test_api.py           # REST API tests
```

### Example: Agent Tests

```python
# tests/test_agents.py
import pytest
from backend.agents import PlannerAgent, AgentOutput

@pytest.fixture
def planner_config():
    return {
        "model": "gemma-3n-e2b",
        "provider": "nvidia",
        "temperature": 0.3
    }

@pytest.mark.asyncio
async def test_planner_agent_execute(planner_config):
    agent = PlannerAgent("planner", planner_config)
    
    input_data = {"prompt": "Build a REST API"}
    output = await agent.execute(input_data)
    
    assert isinstance(output, AgentOutput)
    assert output.agent_type == "planner"
    assert len(output.content) > 0
    assert output.tokens["total"] > 0
```

### Example: Memory Tests

```python
# tests/test_memory.py
from backend.memory import MemoryManager

def test_short_term_memory_add():
    mem = MemoryManager()
    
    mem.add_agent_output("planner", "Step 1: Design API", step="planning")
    
    assert mem.stm.entries[0].content == "Step 1: Design API"
    assert mem.stm.entries[0].agent == "planner"

def test_memory_compression():
    mem = MemoryManager()
    
    # Add many entries to trigger compression
    for i in range(250):
        mem.session_memory.add(f"Message {i}")
    
    # Should be compressed
    assert len(mem.session_memory.entries) < 250
```

### Example: Workflow Tests

```python
# tests/test_workflow.py
import pytest
from backend.workflow import WorkflowEngine
from backend.memory import MemoryManager

@pytest.fixture
def workflow_engine():
    memory = MemoryManager()
    return WorkflowEngine(memory)

@pytest.mark.asyncio
async def test_workflow_execute(workflow_engine, mock_agent_registry):
    workflow_engine.set_agent_registry(mock_agent_registry)
    
    result = await workflow_engine.execute("Build a todo app")
    
    assert result["status"] == "completed"
    assert "planner" in result["outputs"]
    assert result["total_latency_ms"] > 0
```

### Example: API Tests

```python
# tests/test_api.py
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "version": "1.0.0"}

@pytest.mark.asyncio
async def test_workflow_start():
    response = client.post(
        "/api/v1/workflow/start",
        json={"prompt": "Test task"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "completed"
```

### Running Backend Tests

```bash
cd backend
pytest tests/ -v --asyncio-mode=auto
pytest tests/ -v --cov=backend --cov-report=html
```

---

## Frontend Tests (Jest + React Testing Library)

### Setup

```bash
cd frontend
npm install --save-dev jest @testing-library/react @testing-library/jest-dom
```

### Example: Component Tests

```javascript
// src/components/__tests__/ChatWindow.test.jsx
import { render, screen, fireEvent } from '@testing-library/react'
import { ChatWindow } from '../ChatWindow'

test('sends message on submit', async () => {
  render(<ChatWindow />)
  
  const input = screen.getByPlaceholderText('Enter your task...')
  const sendButton = screen.getByText('Send')
  
  fireEvent.change(input, { target: { value: 'Test task' } })
  fireEvent.click(sendButton)
  
  expect(await screen.findByText('Processing...')).toBeInTheDocument()
})

test('disables send button when empty', () => {
  render(<ChatWindow />)
  
  const sendButton = screen.getByText('Send')
  expect(sendButton).toBeDisabled()
})
```

### Example: Store Tests

```javascript
// src/store/__tests__/workflowStore.test.js
import { useStore } from '../workflowStore'

test('updates workflow status', () => {
  const { setWorkflowStatus, workflowStatus } = useStore.getState()
  
  setWorkflowStatus('running')
  
  expect(useStore.getState().workflowStatus).toBe('running')
})

test('resets state correctly', () => {
  const { reset, workflowStatus, outputs } = useStore.getState()
  
  reset()
  
  expect(workflowStatus).toBe('idle')
  expect(Object.keys(outputs).length).toBe(0)
})
```

### Running Frontend Tests

```bash
cd frontend
npm test
npm test -- --coverage
```

---

## Integration Tests

### End-to-End Workflow Test

```python
# tests/test_e2e.py
import pytest
from backend.main import app
from fastapi.testclient import TestClient

client = TestClient(app)

def test_full_workflow():
    """Test complete Planner → Research → Coding → Explainer workflow"""
    
    response = client.post(
        "/api/v1/workflow/start",
        json={"prompt": "Create a Python function to calculate fibonacci"}
    )
    
    assert response.status_code == 200
    data = response.json()
    
    # Verify all agents executed
    assert "planner" in data["outputs"]
    assert "research" in data["outputs"]
    assert "coding" in data["outputs"]
    assert "explainer" in data["outputs"]
    
    # Verify metrics
    assert data["total_latency_ms"] > 0
    assert data["total_tokens"]["total"] > 0
    assert data["status"] == "completed"
```

---

## Performance Tests

### Latency Benchmarking

```python
# tests/test_performance.py
import pytest
import time
from backend.providers import NVIDIAProvider

@pytest.mark.benchmark
def test_nvidia_provider_latency():
    provider = NVIDIAProvider()
    
    start = time.time()
    result = await provider.complete(
        model="gemma-3n-e2b",
        prompt="Hello"
    )
    elapsed = time.time() - start
    
    assert result["latency_ms"] < 5000  # < 5s target
    assert elapsed < 5.0
```

---

## Manual Testing Checklist

### Backend

- [ ] Health endpoint returns 200
- [ ] Workflow starts with valid prompt
- [ ] Workflow handles empty prompt gracefully
- [ ] Model configuration updates work
- [ ] Memory persists across workflow steps
- [ ] WebSocket sends real-time events
- [ ] Error handling returns proper status codes

### Frontend

- [ ] Chat window displays messages
- [ ] Agent activity panel shows status
- [ ] Workflow timeline updates in real-time
- [ ] Settings panel changes model configs
- [ ] Animations are smooth (60fps)
- [ ] Dark mode renders correctly
- [ ] Responsive design works on mobile

---

## CI/CD Integration (Future)

```yaml
# .github/workflows/test.yml
name: Tests

on: [push, pull_request]

jobs:
  backend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Setup Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - run: pip install -r backend/requirements.txt
      - run: pytest tests/ -v

  frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Setup Node
        uses: actions/setup-node@v3
        with:
          node-version: '18'
      - run: cd frontend && npm install
      - run: cd frontend && npm test
```

---

## Test Coverage Goals

| Component | Target | Current |
|-----------|--------|---------|
| Agents | 90% | TODO |
| Memory | 95% | TODO |
| Workflow | 85% | TODO |
| Provider | 80% | TODO |
| API | 90% | TODO |
| Frontend Components | 75% | TODO |
# Concord Features

Complete reference for all native Concord capabilities. Every feature is built-in and ready to use.

---

## 🧠 Core Capabilities

### 1. Multi-Agent Orchestration
Concord coordinates multiple specialized AI agents to solve complex tasks:

- **Planner Agent** - Breaks down tasks into steps
- **Research Agent** - Gathers information
- **Coding Agent** - Writes production-quality code
- **Explainer Agent** - Provides clear explanations

All agents work together in sequence or parallel, passing context between steps.

---

### 2. Memory System
Persistent cross-session memory that survives between runs.

**Files:**
- `USER.md` - User profile, preferences, goals
- `MEMORY.md` - Agent notes, environment facts, lessons

**Auto-Triggers:**
- User preferences → saved to USER.md
- Environment discoveries → saved to MEMORY.md
- Corrections → high-priority storage

**Usage:**
```python
from backend.memory import get_memory

memory = get_memory()
memory.save_user_preference("User prefers concise responses")
memory.add_to_memory("Tool Quirks", "API X requires 500ms backoff")
```

---

### 3. Skills System
Reusable workflow templates that encode procedural knowledge.

**Structure:**
```
~/.concord/skills/<skill-name>/
  ├── SKILL.md          # Main definition + frontmatter
  ├── references/       # Related docs
  ├── templates/        # Reusable templates
  └── scripts/          # Helper scripts
```

**SKILL.md Format:**
```yaml
---
name: github-pr-workflow
description: Create and manage GitHub PRs
trigger_conditions: ["create PR", "submit code review"]
category: development
version: 1.0.0
---

## Steps
1. Create feature branch
2. Make changes
3. Run tests
4. Create PR
5. Add reviewers

## Pitfalls
- Don't commit to main directly
- Always run tests before opening PR
```

**API:**
```python
from backend.skills import get_skills

skills = get_skills()
skills.skills_list()  # List all
skills.skill_view("github-pr-workflow")  # Load skill
skills.skill_manage("create", name="my-skill", content="...")
```

---

### 4. Cron Scheduler
Schedule recurring workflow execution.

**Schedules:**
- Intervals: `"30m"`, `"2h"`, `"1d"`
- Cron syntax: `"0 9 * * *"` (daily at 9am)

**API:**
```python
from backend.scheduler import get_cron

cron = get_cron()

# Create job
cron.cronjob(
    action="create",
    name="Daily Summary",
    schedule="0 9 * * *",
    prompt="Summarize yesterday's activity",
    skills=["reporting"]
)

# Manage
cron.cronjob(action="list")
cron.cronjob(action="pause", job_id="abc123")
cron.cronjob(action="remove", job_id="abc123")
```

---

### 5. Delegation System
Spawn sub-agents for parallel isolated execution.

**Modes:**
1. **Single Task** - One sub-agent
2. **Batch** - Up to 3 parallel sub-agents

**API:**
```python
from backend.delegation import get_delegation

delegation = get_delegation()

# Single task
result = await delegation.delegate_task(
    goal="Debug the login issue",
    context="Error in auth.py line 45",
    role="leaf",  # or "orchestrator"
    toolsets=["terminal", "file"]
)

# Batch mode
results = await delegation.delegate_task(
    tasks=[
        {"goal": "Research A", "context": "..."},
        {"goal": "Research B", "context": "..."},
        {"goal": "Research C", "context": "..."}
    ]
)
```

**Depth Limiting:** Prevents infinite recursion (max depth = 1 by default)

---

## 🔧 Tool System

### 6. Web Search
Search the internet for information.

```python
from backend.tools import create_tool_system

tools = create_tool_system()
result = await tools.web_search("Python async best practices", limit=5)
```

**Returns:**
```json
{
  "data": {
    "web": [
      {"url": "...", "title": "...", "description": "..."}
    ]
  }
}
```

---

### 7. Web Extract
Extract content from URLs (works with PDFs too).

```python
result = await tools.web_extract([
  "https://example.com/article",
  "https://arxiv.org/pdf/1234.pdf"
])
```

**Returns:**
```json
{
  "results": [
    {"url": "...", "title": "...", "content": "markdown...", "error": null}
  ]
}
```

---

### 8. File Operations
Complete file manipulation toolkit.

**Read:**
```python
result = tools.read_file("config.py", offset=1, limit=100)
# Returns: {"content": "...", "total_lines": N}
```

**Write:**
```python
result = tools.write_file("output.txt", content="Hello world")
# Returns: {"success": True, "path": "..."}
```

**Search Files:**
```python
# Find files by name
result = tools.search_files("*.py", target="files")

# Search inside files
result = tools.search_files("def main", target="content", file_glob="*.py")
```

**Patch (Find-Replace):**
```python
result = tools.patch_file(
    "config.py",
    old_string="DEBUG = True",
    new_string="DEBUG = False"
)
```

---

### 9. Terminal
Execute shell commands.

```python
result = tools.terminal("git status", timeout=30, workdir="/home/project")
# Returns: {"output": "...", "exit_code": 0}
```

**Background Processes:**
```python
result = tools.terminal(
    "python long_script.py",
    background=True,
    timeout=3600,
    notify_on_complete=True
)
```

---

## 📋 Productivity Features

### 10. Todo Management
Task tracking within workflows.

```python
from backend.todo import get_todo

todo = get_todo()

# Create tasks
todo(todos=[
  {"id": "1", "content": "Research APIs", "status": "pending"},
  {"id": "2", "content": "Write code", "status": "pending"},
  {"id": "3", "content": "Test", "status": "pending"}
])

# Update
todo(
  merge=True,
  todos=[{"id": "1", "status": "completed"}]
)

# Get current list
current = todo()
```

---

### 11. Process Management
Control background processes.

```python
from backend.process import get_process

process = get_process()

# List running
processes = process(action="list")

# Poll for output
status = process(action="poll", session_id="abc123")

# Get full logs
logs = process(action="log", session_id="abc123", limit=100)

# Wait for completion
result = process(action="wait", session_id="abc123", timeout=300)

# Kill process
process(action="kill", session_id="abc123")
```

---

## 🔍 Advanced Features

### 12. Session Search
Search past conversation history with FTS5.

**Call Shapes:**

1. **Discovery** - Find sessions by topic:
```python
from backend.session_search import session_search

results = session_search(
    query="auth refactor",
    limit=3,
    sort="newest"  # or "oldest", "relevance"
)
```

2. **Scroll** - Navigate within a session:
```python
# Load session around specific message
window = session_search(
    session_id="xyz789",
    around_message_id=12345,
    window=10  # ±10 messages
)

# Scroll forward
next_window = session_search(
    session_id="xyz789",
    around_message_id=last_message_id,
    window=10
)
```

3. **Read** - Full session dump:
```python
full = session_search(session_id="xyz789")
```

4. **Browse** - Recent sessions:
```python
recent = session_search()
```

---

### 13. Vision Analysis
Analyze images in workflows.

```python
from backend.vision import analyze_image

result = await analyze_image(
    image_url="/path/to/image.png",
    question="What architecture is shown?"
)
```

**Supports:**
- Local files
- URLs
- Data URLs (base64)
- Screenshots

---

### 14. Text-to-Speech
Convert text to audio.

```python
from backend.tts import text_to_speech

audio_path = await text_to_speech(
    text="Hello, this is Concord.",
    output_path="~/voice.mp3"  # optional
)
```

**Providers:**
- Built-in TTS engines
- ElevenLabs (high quality)
- Custom providers

---

## 🎯 Unified Access

All features accessible through unified system:

```python
from backend.concord import get_system

concord = get_system()

# Access any subsystem
concord.memory.save_user_preference("...")
concord.skills.skill_view("...")
concord.cron.cronjob(action="list")
concord.delegation.delegate_task(goal="...")
concord.tools.terminal("...")

# Cleanup
await concord.close()
```

---

## 📊 Feature Matrix

| Feature | Status | Use Case |
|---------|--------|----------|
| Multi-Agent Orchestration | ✅ | Complex task breakdown |
| Memory System | ✅ | Cross-session context |
| Skills System | ✅ | Reusable workflows |
| Cron Scheduler | ✅ | Automated recurring tasks |
| Delegation | ✅ | Parallel sub-agents |
| Web Search | ✅ | Research |
| Web Extract | ✅ | Content gathering |
| File Ops | ✅ | Code manipulation |
| Terminal | ✅ | Shell commands |
| Todo | ✅ | Task tracking |
| Process Mgmt | ✅ | Background jobs |
| Session Search | ✅ | History recall |
| Vision | ✅ | Image analysis |
| TTS | ✅ | Voice output |

**Total: 14 Native Capabilities** - All production-ready.
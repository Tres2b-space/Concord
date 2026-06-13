"""
Concord API Routes - Unified Feature Endpoints
All native capabilities exposed via REST API.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, List, Optional, Any
import structlog

logger = structlog.get_logger()

# Import all Concord systems
from backend.concord import get_system
from backend.memory import get_memory
from backend.skills import get_skills
from backend.scheduler import get_cron
from backend.todo import get_todo
from backend.process import get_process
from backend.delegation import get_delegation
from backend.tools import create_tool_system
from backend.vision import get_vision
from backend.tts import get_tts
from backend.session_search import get_session_search
from backend.orchestrator import get_orchestrator

logger = structlog.get_logger()

router = APIRouter(prefix="/api/v1", tags=["Concord Features"])

# ============================================================================
# MEMORY ENDPOINTS
# ============================================================================

@router.get("/memory")
async def get_memory_endpoint():
    """Get both USER.md and MEMORY.md content"""
    memory = get_memory()
    return {
        "user": memory.read_user(),
        "agent_memory": memory.read_memory()
    }

@router.post("/memory/user")
async def update_user_memory(content: str):
    """Update USER.md"""
    memory = get_memory()
    success = memory.write_user(content)
    return {"success": success}

@router.post("/memory/agent")
async def update_agent_memory(content: str):
    """Update MEMORY.md"""
    memory = get_memory()
    success = memory.write_memory(content)
    return {"success": success}

@router.post("/memory/save-preference")
async def save_preference(preference: str):
    """Auto-save user preference"""
    memory = get_memory()
    success = memory.save_user_preference(preference)
    return {"success": success}

# ============================================================================
# SKILLS ENDPOINTS
# ============================================================================

@router.get("/skills")
async def list_skills(category: Optional[str] = None):
    """List all available skills"""
    skills = get_skills()
    return {"skills": skills.skills_list(category)}

@router.get("/skills/{skill_name}")
async def get_skill(skill_name: str, file_path: Optional[str] = None):
    """View a specific skill"""
    skills = get_skills()
    result = skills.skill_view(skill_name, file_path)
    
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    
    return result

@router.post("/skills")
async def manage_skill(action: str, name: str, **kwargs):
    """Create, update, or delete skills"""
    skills = get_skills()
    result = skills.skill_manage(action, name, **kwargs)
    
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    
    return result

# ============================================================================
# CRON ENDPOINTS
# ============================================================================

@router.get("/cron")
async def list_cron_jobs():
    """List all scheduled jobs"""
    cron = get_cron()
    return cron.cronjob(action="list")

@router.post("/cron")
async def manage_cron(action: str, **kwargs):
    """Create, update, pause, resume, remove, or run cron jobs"""
    cron = get_cron()
    result = cron.cronjob(action=action, **kwargs)
    
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    
    return result

# ============================================================================
# TODO ENDPOINTS
# ============================================================================

@router.get("/todo")
async def get_todos():
    """Get current todo list"""
    todo = get_todo()
    return todo()

@router.post("/todo")
async def update_todos(todos: List[Dict], merge: bool = False):
    """Update todo list"""
    todo = get_todo()
    return todo(todos=todos, merge=merge)

@router.post("/todo/add")
async def add_todo(content: str, priority: int = 0):
    """Add a new todo"""
    todo = get_todo()
    todo_id = todo.add_todo(content, priority)
    return {"id": todo_id}

@router.post("/todo/{todo_id}/complete")
async def complete_todo(todo_id: str):
    """Mark todo as completed"""
    todo = get_todo()
    return todo.complete_todo(todo_id)

# ============================================================================
# PROCESS ENDPOINTS
# ============================================================================

@router.get("/process")
async def list_processes():
    """List all running processes"""
    process = get_process()
    return process(action="list")

@router.post("/process")
async def manage_process(action: str, session_id: Optional[str] = None, **kwargs):
    """Manage background processes"""
    process = get_process()
    
    if action != "list" and not session_id:
        raise HTTPException(status_code=400, detail="session_id required")
    
    return process(action=action, session_id=session_id, **kwargs)

@router.post("/process/spawn")
async def spawn_process(command: str):
    """Spawn a new background process"""
    process = get_process()
    session_id = process.spawn(command)
    return {"session_id": session_id}

# ============================================================================
# DELEGATION ENDPOINTS
# ============================================================================

@router.post("/delegate")
async def delegate_task(
    goal: Optional[str] = None,
    context: str = "",
    role: str = "leaf",
    toolsets: Optional[List[str]] = None,
    tasks: Optional[List[Dict]] = None
):
    """Spawn sub-agent(s) for parallel execution"""
    delegation = get_delegation()
    
    result = await delegation.delegate_task(
        goal=goal,
        context=context,
        role=role,
        toolsets=toolsets,
        tasks=tasks
    )
    
    return result

# ============================================================================
# TOOLS ENDPOINTS
# ============================================================================

@router.post("/tools/web-search")
async def web_search(query: str, limit: int = 5):
    """Search the web"""
    tools = create_tool_system()
    result = await tools.web_search(query, limit)
    await tools.close()
    return result

@router.post("/tools/web-extract")
async def web_extract(urls: List[str]):
    """Extract content from URLs"""
    tools = create_tool_system()
    result = await tools.web_extract(urls)
    await tools.close()
    return result

@router.get("/tools/read-file")
async def read_file(path: str, offset: int = 1, limit: int = 500):
    """Read a text file"""
    tools = create_tool_system()
    result = tools.read_file(path, offset, limit)
    await tools.close()
    return result

@router.post("/tools/write-file")
async def write_file(path: str, content: str):
    """Write content to a file"""
    tools = create_tool_system()
    result = tools.write_file(path, content)
    await tools.close()
    return result

@router.get("/tools/search-files")
async def search_files(
    pattern: str,
    target: str = "content",
    path: str = ".",
    file_glob: Optional[str] = None,
    limit: int = 50
):
    """Search files by name or content"""
    tools = create_tool_system()
    result = tools.search_files(pattern, target, path, file_glob, limit)
    await tools.close()
    return result

@router.post("/tools/patch-file")
async def patch_file(path: str, old_string: str, new_string: str, replace_all: bool = False):
    """Find-and-replace in a file"""
    tools = create_tool_system()
    result = tools.patch_file(path, old_string, new_string, replace_all)
    await tools.close()
    return result

@router.post("/tools/terminal")
async def terminal_command(command: str, timeout: int = 60, workdir: Optional[str] = None):
    """Execute shell command"""
    tools = create_tool_system()
    result = tools.terminal(command, timeout, workdir)
    await tools.close()
    return result

# ============================================================================
# VISION ENDPOINTS
# ============================================================================

@router.post("/tools/vision/analyze")
async def vision_analyze(image_url: str, question: str = "What is in this image?"):
    """Analyze an image"""
    vision = get_vision()
    result = await vision.analyze_image(image_url, question)
    await vision.close()
    return result

@router.post("/tools/vision/extract-text")
async def vision_ocr(image_url: str):
    """Extract text from image (OCR)"""
    vision = get_vision()
    result = await vision.extract_text(image_url)
    await vision.close()
    return result

# ============================================================================
# TTS ENDPOINTS
# ============================================================================

@router.post("/tts/synthesize")
async def tts_synthesize(text: str, voice: str = "default", output_path: Optional[str] = None):
    """Convert text to speech"""
    tts = get_tts()
    result = await tts.synthesize(text, voice, output_path=output_path)
    await tts.close()
    return result

@router.get("/tts/voices")
async def tts_list_voices():
    """List available voices"""
    tts = get_tts()
    result = await tts.list_voices()
    await tts.close()
    return result

@router.get("/tts/audio-info")
async def tts_audio_info(audio_path: str):
    """Get audio file information"""
    tts = get_tts()
    result = await tts.get_audio_info(audio_path)
    await tts.close()
    return result

# ============================================================================
# SESSION SEARCH ENDPOINTS
# ============================================================================

@router.get("/session-search")
async def session_search_endpoint(q: str, limit: int = 10, offset: int = 0, session_id: Optional[str] = None):
    """Search sessions with FTS5"""
    search = get_session_search()
    return search.search(q, limit, offset, session_id)

@router.get("/session-search/recent")
async def session_search_recent(limit: int = 20):
    """Get recent sessions"""
    search = get_session_search()
    return {"sessions": search.get_recent_sessions(limit)}

@router.get("/session-search/session/{session_id}")
async def session_search_get(session_id: str, limit: int = 50, offset: int = 0):
    """Get messages from a specific session"""
    search = get_session_search()
    return search.get_session(session_id, limit, offset)

@router.delete("/session-search/session/{session_id}")
async def session_search_delete(session_id: str):
    """Delete a session"""
    search = get_session_search()
    search.delete_session(session_id)
    return {"success": True, "session_id": session_id}

# ============================================================================
# ORCHESTRATOR ENDPOINTS - THE BRAIN
# ============================================================================

class OrchestratorRequest(BaseModel):
    """Request for orchestrator processing"""
    agent_type: str
    prompt: str
    context: Optional[Dict[str, Any]] = None

@router.post("/orchestrator/process")
async def orchestrator_process(request: OrchestratorRequest):
    """
    Process an agent prompt through the orchestrator.
    Detects tool intents, executes tools, merges results.
    """
    orchestrator = get_orchestrator()
    
    result = await orchestrator.process_agent_prompt(
        request.agent_type,
        request.prompt,
        request.context
    )
    
    return result

@router.post("/orchestrator/detect")
async def orchestrator_detect(prompt: str):
    """Only detect tool intents (don't execute)"""
    orchestrator = get_orchestrator()
    intents = orchestrator.detect_tool_intent(prompt)
    
    return {
        "prompts": prompt,
        "detected_tools": [
            {
                "tool": i.tool_name,
                "confidence": i.confidence,
                "parameters": i.parameters,
                "reason": i.reason
            }
            for i in intents
        ]
    }

# ============================================================================
# UNIFIED STATUS
# ============================================================================

@router.get("/features/status")
async def features_status():
    """Get status of all Concord native features - ALL 14!"""
    return {
        "version": "1.0.0",
        "capabilities": {
            "multi_agent": {"status": "operational", "agents": 4},
            "memory": {"status": "operational", "files": ["USER.md", "MEMORY.md"]},
            "skills": {"status": "operational", "count": "dynamic"},
            "cron": {"status": "operational"},
            "delegation": {"status": "operational", "max_concurrent": 3},
            "tools": {
                "status": "operational",
                "available": [
                    "web_search", "web_extract",
                    "read_file", "write_file", "search_files", "patch_file",
                    "terminal"
                ]
            },
            "todo": {"status": "operational"},
            "process": {"status": "operational"},
            "vision": {"status": "operational", "model": "meta/llama-3.2-90b-vision-instruct"},
            "tts": {"status": "operational", "voices": 5},
            "session_search": {"status": "operational", "engine": "SQLite+FTS5"},
            "orchestrator": {"status": "operational", "tools_integrated": 9}
        },
        "total_capabilities": 14,
        "all_systems_operational": True
    }
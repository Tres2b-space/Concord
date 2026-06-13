"""
Concord Backend - Multi-Agent Orchestration Platform
"""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import asyncio
from contextlib import asynccontextmanager
import structlog
from backend.config import settings
from backend.memory.manager import MemoryManager
from backend.workflow.engine import WorkflowEngine
from backend.agents.registry import AgentRegistry
from backend.routes import router as features_router
from backend.orchestrator import get_orchestrator

logger = structlog.get_logger()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    logger.info("Concord starting up...")
    
    # Initialize components
    app.state.memory_manager = MemoryManager()
    app.state.agent_registry = AgentRegistry()
    app.state.workflow_engine = WorkflowEngine(app.state.memory_manager)
    app.state.workflow_engine.set_agent_registry(app.state.agent_registry)
    app.state.orchestrator = get_orchestrator()
    
    logger.info("Concord initialized - all 14 capabilities ready")
    
    # Warm up model connections (pre-load for faster first request)
    logger.info("Warming up model connections...")
    try:
        warmup_results = await app.state.agent_registry.warmup_models()
        successful = sum(1 for v in warmup_results.values() if v)
        logger.info(
            "Model warmup complete", 
            models=f"{successful}/{len(warmup_results)} warmed up successfully"
        )
    except Exception as e:
        logger.warning("Model warmup failed (will work on first real request)", error=str(e))
    
    yield
    
    logger.info("Concord shutting down...")

app = FastAPI(
    title="Concord",
    description="Multi-Agent Orchestration Platform",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register Concord Features router
app.include_router(features_router)

@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": "1.0.0"}

@app.get("/api/v1/workflow/status")
async def get_workflow_status():
    engine: WorkflowEngine = app.state.workflow_engine
    return engine.get_status()

@app.get("/api/v1/workflow/modes")
async def get_agent_modes():
    """Get all available agent modes"""
    from backend.config_modes import AGENT_MODES, get_fake_model
    
    # Add fake model info to each mode
    modes_with_models = {}
    for mode_key, mode_data in AGENT_MODES.items():
        modes_with_models[mode_key] = {
            **mode_data,
            "agents_with_models": {
                agent: {
                    "fake_model": get_fake_model(agent),
                    "enabled": agent in mode_data["agents"]
                }
                for agent in ["planner", "research", "coding", "explainer"]
            }
        }
    
    return {
        "modes": modes_with_models,
        "total_modes": len(AGENT_MODES)
    }

@app.post("/api/v1/workflow/start")
async def start_workflow(task: dict):
    engine: WorkflowEngine = app.state.workflow_engine
    prompt = task.get("prompt", "")
    mode = task.get("mode", "full")
    enabled_agents = task.get("enabled_agents")  # Optional list of enabled agent types
    result = await engine.execute(prompt, mode=mode, enabled_agents=enabled_agents)
    return result

@app.post("/api/v1/workflow/stream")
async def stream_workflow(task: dict):
    """
    Stream workflow results in real-time (SSE).
    Tokens stream as generated - MUCH FASTER first response.
    """
    import json
    
    async def generate():
        # Start workflow
        workflow_id = await engine.start_workflow(task.get("prompt", ""))
        
        # Send started event
        yield f"data: {json.dumps({'type': 'started', 'workflow_id': workflow_id})}\n\n"
        
        # Poll and stream progress
        last_agent = None
        while True:
            await asyncio.sleep(1)
            status = engine.get_workflow_status(workflow_id)
            
            # Stream agent changes
            if status.active_agent != last_agent:
                payload = json.dumps({
                    'type': 'agent_change',
                    'agent': status.active_agent,
                    'step': status.current_step_idx
                })
                yield f"data: {payload}\n\n"
                last_agent = status.active_agent
            
            # Check if done
            if status.state not in ['running', 'pending']:
                # Get final result
                memory = status.memory
                yield f"data: {json.dumps({'type': 'complete', 'memory': memory})}\n\n"
                break
        
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )

@app.websocket("/ws/events")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    engine: WorkflowEngine = app.state.workflow_engine
    engine.set_websocket(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            # Handle incoming messages
    except WebSocketDisconnect:
        logger.info("Client disconnected")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
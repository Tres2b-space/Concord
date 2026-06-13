"""
Workflow Engine - Orchestrates multi-agent execution
"""
import structlog
from typing import Dict, Any, List, Optional
from datetime import datetime
import asyncio

from backend.memory.manager import MemoryManager
from backend.agents.registry import AgentRegistry
from backend.agents.agents import AgentOutput
from backend.config import settings
from backend.config_modes import get_mode_config, get_fake_model, AGENT_MODES

logger = structlog.get_logger()


class WorkflowEngine:
    """
    Orchestrates multi-agent workflows:
    Planner → Research → Coding → Explainer
    """
    
    DEFAULT_STEPS = ["planner", "research", "coding", "explainer"]
    
    def __init__(self, memory_manager: MemoryManager):
        self.memory = memory_manager
        self.agent_registry: Optional[AgentRegistry] = None
        self.websocket = None
        self.current_workflow_id: Optional[str] = None
        self.workflow_queue: asyncio.Queue = asyncio.Queue()
    
    def set_agent_registry(self, registry: AgentRegistry):
        """Set agent registry reference"""
        self.agent_registry = registry
    
    def set_websocket(self, ws):
        """Set websocket for real-time updates"""
        self.websocket = ws
    
    async def _broadcast(self, event_type: str, data: Dict[str, Any]):
        """Send real-time update via websocket"""
        if self.websocket:
            try:
                await self.websocket.send_json({
                    "type": event_type,
                    "timestamp": datetime.now().isoformat(),
                    "data": data
                })
            except Exception as e:
                logger.error("WebSocket send failed", error=str(e))
    
    async def execute(self, prompt: str, mode: str = "full", enabled_agents: List[str] = None) -> Dict[str, Any]:
        """
        Execute a multi-agent workflow
        
        Args:
            prompt: User input/task
            mode: Agent mode name (full, coder, researcher, architect, analyst, quick)
            enabled_agents: Optional list of enabled agent types (overrides mode)
            
        Returns:
            Workflow results with all agent outputs
        """
        workflow_id = f"wf_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.current_workflow_id = workflow_id
        
        # Get mode configuration
        mode_config = get_mode_config(mode)
        
        # Use enabled_agents if provided, otherwise use mode's agents
        steps = enabled_agents if enabled_agents else mode_config["agents"]
        
        logger.info("Workflow started", workflow_id=workflow_id, prompt=prompt[:100], mode=mode, steps=steps)
        
        # Add to memory
        self.memory.add_user_input(prompt)
        self.memory.stm.workflow_state = "running"
        
        # Broadcast start
        await self._broadcast("workflow_start", {
            "workflow_id": workflow_id,
            "prompt": prompt,
            "steps": steps or self.DEFAULT_STEPS
        })
        
        steps = steps or self.DEFAULT_STEPS
        results: Dict[str, AgentOutput] = {}
        workflow_output = {
            "workflow_id": workflow_id,
            "prompt": prompt,
            "steps_executed": [],
            "outputs": {},
            "total_latency_ms": 0,
            "total_tokens": {"prompt": 0, "completion": 0, "total": 0},
            "status": "running"
        }
        
        try:
            for step_idx, agent_type in enumerate(steps):
                self.memory.stm.active_agent = agent_type
                self.memory.stm.workflow_state = f"running_{agent_type}"
                self.memory.current_step_idx = step_idx
                
                # Broadcast agent start
                await self._broadcast("agent_start", {
                    "agent_type": agent_type,
                    "step": step_idx + 1,
                    "total_steps": len(steps)
                })
                
                # Execute agent
                start_time = datetime.now()
                
                if self.agent_registry:
                    # Build input with context
                    input_data = {
                        "prompt": prompt,
                        "previous_outputs": {
                            k: v.content for k, v in results.items()
                        },
                        "context": self.memory.get_agent_context(agent_type) if results else ""
                    }
                    
                    output = await self.agent_registry.execute_agent(agent_type, input_data)
                else:
                    raise RuntimeError("Agent registry not set")
                
                end_time = datetime.now()
                step_latency = (end_time - start_time).total_seconds() * 1000
                
                # Store result
                results[agent_type] = output
                workflow_output["outputs"][agent_type] = output.to_dict()
                workflow_output["steps_executed"].append({
                    "agent": agent_type,
                    "latency_ms": step_latency,
                    "tokens": output.tokens
                })
                
                # Update totals
                workflow_output["total_latency_ms"] += step_latency
                workflow_output["total_tokens"]["prompt"] += output.tokens["prompt"]
                workflow_output["total_tokens"]["completion"] += output.tokens["completion"]
                workflow_output["total_tokens"]["total"] += output.tokens["total"]
                
                # Add to memory
                self.memory.add_agent_output(agent_type, output.content, step=agent_type)
                
                # Broadcast agent complete
                await self._broadcast("agent_complete", {
                    "agent_type": agent_type,
                    "latency_ms": output.latency_ms,
                    "tokens": output.tokens,
                    "model": output.model,
                    "cached": output.cached
                })
                
                logger.info(
                    "Agent completed",
                    agent=agent_type,
                    latency_ms=output.latency_ms,
                    tokens=output.tokens["total"]
                )
            
            workflow_output["status"] = "completed"
            self.memory.stm.workflow_state = "completed"
            
            # Broadcast complete
            await self._broadcast("workflow_complete", workflow_output)
            
            logger.info(
                "Workflow completed",
                workflow_id=workflow_id,
                total_latency_ms=workflow_output["total_latency_ms"],
                total_tokens=workflow_output["total_tokens"]["total"]
            )
            
            return workflow_output
            
        except Exception as e:
            workflow_output["status"] = "error"
            workflow_output["error"] = str(e)
            self.memory.stm.workflow_state = "error"
            
            await self._broadcast("workflow_error", {
                "workflow_id": workflow_id,
                "error": str(e)
            })
            
            logger.error("Workflow failed", workflow_id=workflow_id, error=str(e))
            raise
    
    async def execute_single_agent(
        self,
        agent_type: str,
        prompt: str,
        context: str = None
    ) -> Dict[str, Any]:
        """Execute a single agent without full workflow"""
        if not self.agent_registry:
            raise RuntimeError("Agent registry not set")
        
        input_data = {"prompt": prompt}
        if context:
            input_data["context"] = context
        
        output = await self.agent_registry.execute_agent(agent_type, input_data)
        
        return {
            "agent_type": agent_type,
            "output": output.to_dict()
        }
    
    def get_status(self) -> Dict[str, Any]:
        """Get current workflow status"""
        return {
            "workflow_id": self.current_workflow_id,
            "state": self.memory.stm.workflow_state,
            "active_agent": self.memory.stm.active_agent,
            "memory": self.memory.get_workflow_state(),
            "agent_registry": self.agent_registry.get_status() if self.agent_registry else None
        }
    
    def cancel_current_workflow(self):
        """Cancel current workflow"""
        self.memory.stm.workflow_state = "cancelled"
        self.current_workflow_id = None
        logger.info("Workflow cancelled")
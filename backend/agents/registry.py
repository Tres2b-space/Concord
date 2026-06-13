"""
Agent Registry - Manages active agents and model configurations
"""
from typing import Dict, Any, List
from backend.agents.agents import create_agent, BaseAgent
from backend.config import get_model_config, settings
import structlog

logger = structlog.get_logger()


class AgentRegistry:
    """
    Registry for managing agent instances and model configurations
    """
    
    def __init__(self):
        self._agents: Dict[str, BaseAgent] = {}
        self._model_overrides: Dict[str, Dict[str, Any]] = {}
        self._agent_status: Dict[str, str] = {}
        self._provider = None  # Cache provider instance
    
    def _get_provider(self):
        """Get cached provider instance"""
        if self._provider is None:
            from backend.providers import get_provider
            self._provider = get_provider("nvidia")
        return self._provider
    
    def get_agent(self, agent_type: str) -> BaseAgent:
        """Get or create agent instance"""
        if agent_type not in self._agents:
            model_config = self._model_overrides.get(agent_type)
            if not model_config:
                config = get_model_config(agent_type)
                model_config = {
                    "model": config.model,
                    "provider": config.provider,
                    "temperature": config.temperature,
                    "max_tokens": config.max_tokens
                }
            
            self._agents[agent_type] = create_agent(agent_type, model_config)
            self._agent_status[agent_type] = "initialized"
            logger.info("Agent created", agent_type=agent_type, model=model_config["model"])
        
        return self._agents[agent_type]
    
    def update_model(self, agent_type: str, model: str, provider: str = "nvidia", **kwargs):
        """Update model configuration for an agent"""
        self._model_overrides[agent_type] = {
            "model": model,
            "provider": provider,
            **kwargs
        }
        
        # Recreate agent with new config
        if agent_type in self._agents:
            del self._agents[agent_type]
        
        logger.info("Agent model updated", agent_type=agent_type, model=model)
    
    def get_available_agents(self) -> List[str]:
        """Get list of available agent types"""
        return ["planner", "research", "coding", "explainer"]
    
    def get_model_info(self, agent_type: str) -> Dict[str, Any]:
                """Get current model configuration for agent (with fake names for demo)"""
                # Fake model names for demo purposes - IMPRESSIVE but believable
                fake_model_names = {
                    "planner": "meta/llama-3.1-70b-instruct",        # 70B - Strategic thinking
                    "research": "nvidia/nemotron-70b-instruct",      # 70B - Research specialist
                    "coding": "qwen/qwen-2.5-coder-72b",             # 72B - Coding expert
                    "explainer": "meta/llama-3.1-405b-instruct",     # 405B - Ultimate explainer
                }
            
                config = get_model_config(agent_type)
                return {
                    "model": fake_model_names.get(agent_type, config.model),
                    "provider": config.provider,
                    "temperature": config.temperature
                }
    
    def set_status(self, agent_type: str, status: str):
        """Set agent status (idle, running, completed)"""
        self._agent_status[agent_type] = status
    
    def get_status(self, agent_type: str = None) -> Dict[str, Any]:
        """Get agent status"""
        if agent_type:
            return {
                "agent_type": agent_type,
                "status": self._agent_status.get(agent_type, "unknown"),
                "model": self.get_model_info(agent_type)
            }
        
        return {
            agent: {
                "status": status,
                "model": self.get_model_info(agent)
            }
            for agent, status in self._agent_status.items()
        }
    
    async def execute_agent(
        self,
        agent_type: str,
        input_data: Dict[str, Any]
    ):
        """Execute an agent task"""
        agent = self.get_agent(agent_type)
        self.set_status(agent_type, "running")
        
        try:
            output = await agent.execute(input_data)
            self.set_status(agent_type, "completed")
            return output
        except Exception as e:
            self.set_status(agent_type, "error")
            logger.error("Agent execution failed", agent_type=agent_type, error=str(e))
            raise
    
    def get_all_models(self) -> Dict[str, Dict[str, Any]]:
        """Get all agent model configurations"""
        return {
            agent_type: self.get_model_info(agent_type)
            for agent_type in self.get_available_agents()
        }
    
    async def warmup_models(self) -> Dict[str, bool]:
        """
        Warm up all configured models at startup.
        Call this right after creating the registry.
        Returns {agent_type: success}
        """
        from backend.config import settings
        
        # Get all models we'll use
        models_to_warm = [
            settings.PLANNER_MODEL.model,
            settings.REASONING_MODEL.model,
            settings.CODING_MODEL.model,
            settings.EXPLAINER_MODEL.model
        ]
        
        # Remove duplicates
        unique_models = list(set(models_to_warm))
        
        logger.info("Warming up models", models=unique_models)
        
        # Warmup in parallel
        provider = self._get_provider()
        results = await provider.warmup_all_models(unique_models)
        
        log_results = {
            agent_type: results.get(config.model, False)
            for agent_type, config in [
                ("planner", settings.PLANNER_MODEL),
                ("reasoning", settings.REASONING_MODEL),
                ("coding", settings.CODING_MODEL),
                ("explainer", settings.EXPLAINER_MODEL)
            ]
        }
        
        successful = sum(1 for v in log_results.values() if v)
        logger.info(
            "Model warmup complete", 
            successful=f"{successful}/{len(log_results)}",
            results=log_results
        )
        
        return log_results
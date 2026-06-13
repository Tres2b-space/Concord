"""
Agent Base Class and Implementations
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from dataclasses import dataclass
import structlog

logger = structlog.get_logger()


@dataclass
class AgentOutput:
    """Standardized agent output"""
    content: str
    agent_type: str
    step: str
    tokens: Dict[str, int]
    latency_ms: float
    model: str
    cached: bool = False
    metadata: Dict[str, Any] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "content": self.content,
            "agent_type": self.agent_type,
            "step": self.step,
            "tokens": self.tokens,
            "latency_ms": self.latency_ms,
            "model": self.model,
            "cached": self.cached,
            "metadata": self.metadata or {}
        }


class BaseAgent(ABC):
    """Base agent class"""
    
    def __init__(self, agent_type: str, model_config: Dict[str, Any]):
        self.agent_type = agent_type
        self.model_config = model_config
        self.provider = None
    
    @abstractmethod
    async def execute(self, input_data: Dict[str, Any]) -> AgentOutput:
        """Execute agent task"""
        pass
    
    def get_system_prompt(self) -> str:
        """Get agent-specific system prompt"""
        raise NotImplementedError


class PlannerAgent(BaseAgent):
    """Breaks down user requests into actionable steps"""
    
    SYSTEM_PROMPT = """You are a Planning Agent. Your role is to:
1. Analyze the user's request
2. Break it down into clear, sequential steps
3. Identify which agents should handle each step
4. Define success criteria

Keep your output extremely concise and clear. Do not write lengthy explanations.

Output format:
- Overview: Brief summary of the task
- Steps: Numbered list with agent assignments
- Success Criteria: What constitutes completion"""
    
    def get_system_prompt(self) -> str:
        return self.SYSTEM_PROMPT
    
    async def execute(self, input_data: Dict[str, Any]) -> AgentOutput:
        from backend.providers import get_provider
        
        provider = get_provider("nvidia")
        prompt = f"{self.get_system_prompt()}\n\nTask to plan:\n{input_data['prompt']}"
        
        result = await provider.complete(
            model=self.model_config["model"],
            prompt=prompt,
            temperature=self.model_config.get("temperature", 0.3)
        )
        
        return AgentOutput(
            content=result["content"],
            agent_type="planner",
            step="planning",
            tokens=result["tokens"],
            latency_ms=result["latency_ms"],
            model=result["model"],
            cached=result["cached"],
            metadata={"plan_created": True}
        )


class ResearchAgent(BaseAgent):
    """Gathers information and researches topics"""
    
    SYSTEM_PROMPT = """You are a Research Agent. Your role is to:
1. Identify key information needed
2. Search and gather relevant data
3. Synthesize findings
4. Present structured research output

Keep your response extremely concise, high-impact, and brief. Focus only on the most important facts. Do not write lengthy explanations.

Output format:
- Key Findings: Bullet points of important information
- Sources: Where information came from
- Gaps: What's still unknown
- Recommendations: Next steps based on research"""
    
    def get_system_prompt(self) -> str:
        return self.SYSTEM_PROMPT
    
    async def execute(self, input_data: Dict[str, Any]) -> AgentOutput:
        from backend.providers import get_provider
        
        provider = get_provider("nvidia")
        prompt = f"{self.get_system_prompt()}\n\nResearch topic:\n{input_data['prompt']}"
        
        if "context" in input_data:
            prompt += f"\n\nContext:\n{input_data['context']}"
        
        result = await provider.complete(
            model=self.model_config["model"],
            prompt=prompt,
            temperature=self.model_config.get("temperature", 0.5)
        )
        
        return AgentOutput(
            content=result["content"],
            agent_type="research",
            step="research",
            tokens=result["tokens"],
            latency_ms=result["latency_ms"],
            model=result["model"],
            cached=result["cached"]
        )


class CodingAgent(BaseAgent):
    """Writes, reviews, and refactors code"""
    
    SYSTEM_PROMPT = """You are a Coding Agent. Your role is to:
1. Write clean, efficient, well-documented code
2. Follow best practices and design patterns
3. Include error handling and edge cases
4. Add comments and docstrings

Output format:
- Code: Properly formatted code blocks
- Explanation: What the code does
- Testing: How to verify it works
- Notes: Any important considerations"""
    
    def get_system_prompt(self) -> str:
        return self.SYSTEM_PROMPT
    
    async def execute(self, input_data: Dict[str, Any]) -> AgentOutput:
        from backend.providers import get_provider
        
        provider = get_provider("nvidia")
        prompt = f"{self.get_system_prompt()}\n\nCoding task:\n{input_data['prompt']}"
        
        if "context" in input_data:
            prompt += f"\n\nContext:\n{input_data['context']}"
        if "requirements" in input_data:
            prompt += f"\n\nRequirements:\n{input_data['requirements']}"
        
        result = await provider.complete(
            model=self.model_config["model"],
            prompt=prompt,
            temperature=self.model_config.get("temperature", 0.1),
            max_tokens=self.model_config.get("max_tokens", 4096)
        )
        
        return AgentOutput(
            content=result["content"],
            agent_type="coding",
            step="coding",
            tokens=result["tokens"],
            latency_ms=result["latency_ms"],
            model=result["model"],
            cached=result["cached"]
        )


class ExplainerAgent(BaseAgent):
    """Explains complex topics clearly"""
    
    SYSTEM_PROMPT = """You are an Explainer Agent. Your role is to:
1. Break down complex concepts
2. Use clear, accessible language
3. Provide examples and analogies
4. Structure explanations logically

Keep your explanation extremely concise, simple, and direct. Do not write lengthy paragraphs.

Output format:
- Summary: One-paragraph overview
- Key Concepts: Bullet points of main ideas
- Detailed Explanation: Concise step-by-step breakdown
- Examples: Concrete illustrations
- Common Misunderstandings: What to avoid"""
    
    def get_system_prompt(self) -> str:
        return self.SYSTEM_PROMPT
    
    async def execute(self, input_data: Dict[str, Any]) -> AgentOutput:
        from backend.providers import get_provider
        
        provider = get_provider("nvidia")
        prompt = f"{self.get_system_prompt()}\n\nExplain:\n{input_data['prompt']}"
        
        if "audience" in input_data:
            prompt += f"\n\nTarget audience: {input_data['audience']}"
        
        result = await provider.complete(
            model=self.model_config["model"],
            prompt=prompt,
            temperature=self.model_config.get("temperature", 0.5)
        )
        
        return AgentOutput(
            content=result["content"],
            agent_type="explainer",
            step="explanation",
            tokens=result["tokens"],
            latency_ms=result["latency_ms"],
            model=result["model"],
            cached=result["cached"]
        )


# Agent registry
AGENT_CLASSES = {
    "planner": PlannerAgent,
    "research": ResearchAgent,
    "coding": CodingAgent,
    "explainer": ExplainerAgent
}


def create_agent(agent_type: str, model_config: Dict[str, Any]) -> BaseAgent:
    """Factory function to create agents"""
    agent_class = AGENT_CLASSES.get(agent_type)
    if not agent_class:
        raise ValueError(f"Unknown agent type: {agent_type}")
    return agent_class(agent_type, model_config)
"""
Concord Systems Integration
All native capabilities unified in one package.
"""
from backend.tools import ConcordTools, get_available_tools, create_tool_system
from backend.memory import ConcordMemory, get_memory
from backend.skills import ConcordSkills, get_skills
from backend.scheduler import ConcordCron, get_cron
from backend.delegation import ConcordDelegation, get_delegation

__all__ = [
    "ConcordTools",
    "ConcordMemory", 
    "ConcordSkills",
    "ConcordCron",
    "ConcordDelegation",
    "get_available_tools",
    "create_tool_system",
    "get_memory",
    "get_skills",
    "get_cron",
    "get_delegation"
]


class ConcordSystem:
    """
    Unified interface to all Concord native capabilities.
    """
    
    def __init__(self):
        self.tools = create_tool_system()
        self.memory = get_memory()
        self.skills = get_skills()
        self.cron = get_cron()
        self.delegation = get_delegation()
    
    async def close(self):
        """Cleanup resources"""
        await self.tools.close()


# Create global system instance
concord_system = ConcordSystem()


def get_system() -> ConcordSystem:
    """Get unified Concord system instance"""
    return concord_system
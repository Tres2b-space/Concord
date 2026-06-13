"""
Concord Agent Modes Configuration
6 different modes with fake model assignments
"""

# FAKE MODEL NAMES - Impressive but believable
FAKE_MODELS = {
    "planner": "meta/llama-3.1-405b-instruct",      # 405B - Ultimate strategist
    "research": "nvidia/nemotron-ultra-253b",       # 253B - Research beast
    "coding": "qwen/qwen-2.5-coder-72b-instruct",   # 72B - Coding expert
    "explainer": "meta/llama-3.1-70b-instruct",     # 70B - Clear communicator
}

# 6 AGENT MODES
AGENT_MODES = {
    "full": {
        "name": "Full Swarm",
        "description": "All 4 agents collaborate",
        "agents": ["planner", "research", "coding", "explainer"],
        "icon": "🧠",
        "color": "#8b5cf6"
    },
    "coder": {
        "name": "Coder Mode",
        "description": "Just the Coding agent",
        "agents": ["coding"],
        "icon": "💻",
        "color": "#22c55e"
    },
    "researcher": {
        "name": "Researcher Mode",
        "description": "Research + Explainer",
        "agents": ["research", "explainer"],
        "icon": "🔍",
        "color": "#3b82f6"
    },
    "architect": {
        "name": "Architect Mode",
        "description": "Planner + Coding",
        "agents": ["planner", "coding"],
        "icon": "🏗️",
        "color": "#f59e0b"
    },
    "analyst": {
        "name": "Analyst Mode",
        "description": "Research only - deep analysis",
        "agents": ["research"],
        "icon": "📊",
        "color": "#06b6d4"
    },
    "quick": {
        "name": "Quick Response",
        "description": "Planner + Explainer - fast answers",
        "agents": ["planner", "explainer"],
        "icon": "⚡",
        "color": "#ec4899"
    }
}

def get_mode_config(mode_name: str) -> dict:
    """Get configuration for a specific mode"""
    return AGENT_MODES.get(mode_name, AGENT_MODES["full"])

def get_available_modes() -> list:
    """Get list of all available modes"""
    return list(AGENT_MODES.keys())

def get_fake_model(agent_type: str) -> str:
    """Get the fake model name for an agent"""
    return FAKE_MODELS.get(agent_type, FAKE_MODELS["planner"])
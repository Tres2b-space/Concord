"""
Memory Management System
- Short Term Memory: Current task/workflow state
- Agent Memory: Previous outputs and reasoning
- Session Memory: Entire conversation history
- Context Compression: Prevent context explosion
"""
import structlog
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
import json

logger = structlog.get_logger()


@dataclass
class MemoryEntry:
    """Single memory entry"""
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    agent: Optional[str] = None
    step: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "content": self.content,
            "timestamp": self.timestamp.isoformat(),
            "agent": self.agent,
            "step": self.step,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MemoryEntry":
        return cls(
            content=data["content"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            agent=data.get("agent"),
            step=data.get("step"),
            metadata=data.get("metadata", {})
        )


class ShortTermMemory:
    """Current task and workflow state"""
    
    def __init__(self, max_entries: int = 50):
        self.entries: List[MemoryEntry] = []
        self.max_entries = max_entries
        self.current_task: Optional[str] = None
        self.workflow_state: str = "idle"
        self.active_agent: Optional[str] = None
    
    def add(self, content: str, agent: str = None, step: str = None, metadata: Dict = None):
        """Add entry to STM"""
        entry = MemoryEntry(
            content=content,
            agent=agent,
            step=step,
            metadata=metadata or {}
        )
        self.entries.append(entry)
        
        # Trim if needed
        if len(self.entries) > self.max_entries:
            self.entries = self.entries[-self.max_entries:]
        
        logger.debug("STM entry added", agent=agent, step=step)
    
    def get_recent(self, n: int = 10) -> List[MemoryEntry]:
        """Get n most recent entries"""
        return self.entries[-n:]
    
    def clear(self):
        """Clear STM"""
        self.entries = []
        self.current_task = None
        self.workflow_state = "idle"
        self.active_agent = None
    
    def get_state(self) -> Dict[str, Any]:
        return {
            "current_task": self.current_task,
            "workflow_state": self.workflow_state,
            "active_agent": self.active_agent,
            "entry_count": len(self.entries)
        }


class AgentMemory:
    """Per-agent memory of previous outputs and reasoning"""
    
    def __init__(self, max_per_agent: int = 20):
        self.agent_memories: Dict[str, List[MemoryEntry]] = {}
        self.max_per_agent = max_per_agent
    
    def add(self, agent: str, content: str, step: str = None, metadata: Dict = None):
        """Add memory for specific agent"""
        if agent not in self.agent_memories:
            self.agent_memories[agent] = []
        
        entry = MemoryEntry(content=content, agent=agent, step=step, metadata=metadata or {})
        self.agent_memories[agent].append(entry)
        
        # Trim per-agent
        if len(self.agent_memories[agent]) > self.max_per_agent:
            self.agent_memories[agent] = self.agent_memories[agent][-self.max_per_agent:]
        
        logger.debug("Agent memory added", agent=agent)
    
    def get_agent_history(self, agent: str, n: int = 10) -> List[MemoryEntry]:
        """Get history for specific agent"""
        return self.agent_memories.get(agent, [])[-n:]
    
    def get_all_agents(self) -> List[str]:
        return list(self.agent_memories.keys())
    
    def summarize_agent(self, agent: str) -> str:
        """Get summarized history for agent"""
        entries = self.agent_memories.get(agent, [])
        if not entries:
            return ""
        
        # Simple summarization - last 3 entries
        recent = entries[-3:]
        return "\n".join([f"- {e.content[:200]}" for e in recent])


class SessionMemory:
    """Entire conversation history"""
    
    def __init__(self, max_entries: int = 200):
        self.entries: List[MemoryEntry] = []
        self.max_entries = max_entries
        self.session_id: str = ""
        self.started_at: datetime = datetime.now()
    
    def add(self, content: str, role: str = "user", metadata: Dict = None):
        """Add session entry"""
        entry = MemoryEntry(
            content=content,
            metadata={"role": role, **(metadata or {})}
        )
        self.entries.append(entry)
        
        if len(self.entries) > self.max_entries:
            # Compress oldest
            self._compress_oldest()
    
    def _compress_oldest(self):
        """Compress oldest entries"""
        if len(self.entries) < 10:
            return
        
        # Keep first 3 and last max_entries-5, compress middle
        kept_early = self.entries[:3]
        kept_late = self.entries[-(self.max_entries - 5):]
        
        # Summarize middle
        middle = self.entries[3:-(self.max_entries - 5)]
        summary_content = f"[Summary of {len(middle)} earlier interactions]"
        summary = MemoryEntry(content=summary_content, metadata={"type": "summary"})
        
        self.entries = kept_early + [summary] + kept_late
    
    def get_full_history(self) -> List[MemoryEntry]:
        return self.entries
    
    def get_context(self, max_tokens: int = 4000) -> str:
        """Get context string within token limit"""
        # Simple character-based approximation
        max_chars = max_tokens * 4
        result = []
        current_length = 0
        
        for entry in reversed(self.entries):
            if current_length + len(entry.content) > max_chars:
                break
            result.insert(0, f"{entry.metadata.get('role', 'unknown')}: {entry.content}")
            current_length += len(entry.content)
        
        return "\n".join(result)
    
    def reset(self):
        """Start new session"""
        self.entries = []
        self.started_at = datetime.now()


class ContextCompressor:
    """Compress context to prevent explosion"""
    
    def __init__(self, threshold: int = 3000):
        self.threshold = threshold
    
    def compress(self, text: str, target_length: int = None) -> str:
        """Compress text to target length"""
        target = target_length or self.threshold
        
        if len(text) <= target:
            return text
        
        # Simple truncation with summary marker
        summary_point = target // 2
        return f"{text[:summary_point]}...[compressed]...{text[-summary_point:]}"
    
    def summarize_steps(self, steps: List[Dict]) -> str:
        """Summarize workflow steps"""
        if len(steps) <= 3:
            return json.dumps(steps, indent=2)
        
        summary = {
            "total_steps": len(steps),
            "completed": len([s for s in steps if s.get("status") == "completed"]),
            "current": steps[-1] if steps else None,
            "recent_steps": steps[-3:]
        }
        return json.dumps(summary, indent=2)


class MemoryManager:
    """Central memory management"""
    
    def __init__(self):
        self.stm = ShortTermMemory()
        self.agent_memory = AgentMemory()
        self.session_memory = SessionMemory()
        self.compressor = ContextCompressor()
        
        # Workflow state
        self.workflow_history: List[Dict[str, Any]] = []
        self.current_step_idx: int = 0
    
    def add_agent_output(self, agent: str, content: str, step: str = None):
        """Add agent output to all memory layers"""
        self.stm.add(content, agent=agent, step=step)
        self.agent_memory.add(agent, content, step=step)
        self.session_memory.add(content, role="assistant", metadata={"agent": agent})
        
        # Track workflow
        self.workflow_history.append({
            "agent": agent,
            "step": step,
            "content": content,
            "timestamp": datetime.now().isoformat(),
            "status": "completed"
        })
    
    def add_user_input(self, content: str):
        """Add user input"""
        self.session_memory.add(content, role="user")
        self.stm.current_task = content
    
    def get_agent_context(self, agent: str) -> str:
        """Get context for specific agent"""
        agent_history = self.agent_memory.summarize_agent(agent)
        recent_stm = "\n".join([e.content for e in self.stm.get_recent(5)])
        
        context_parts = []
        if agent_history:
            context_parts.append(f"Your previous work:\n{agent_history}")
        if recent_stm:
            context_parts.append(f"Recent workflow state:\n{recent_stm}")
        
        return "\n\n".join(context_parts)
    
    def get_workflow_state(self) -> Dict[str, Any]:
        """Get current workflow state"""
        return {
            "stm": self.stm.get_state(),
            "workflow_history": self.workflow_history[-10:],
            "current_step_idx": self.current_step_idx,
            "total_steps": len(self.workflow_history)
        }
    
    def compress_context(self, max_tokens: int = 4000) -> str:
        """Get compressed session context"""
        return self.session_memory.get_context(max_tokens)
    
    def clear(self):
        """Clear all memories"""
        self.stm.clear()
        self.workflow_history = []
        self.current_step_idx = 0
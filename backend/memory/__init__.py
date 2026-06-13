"""
Concord Memory System - Persistent Cross-Session Memory
Stores user profile, preferences, and agent notes in markdown files.
Auto-injects into prompts for context continuity.
"""
import os
import structlog
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict

logger = structlog.get_logger()

# Memory file locations
MEMORY_DIR = Path.home() / ".concord" / "memory"
USER_FILE = MEMORY_DIR / "USER.md"
MEMORY_FILE = MEMORY_DIR / "MEMORY.md"

# Memory capacity limits
MAX_USER_CHARS = 2000
MAX_MEMORY_CHARS = 4000
MAX_SESSION_CHARS = 8000


class ConcordMemory:
    """
    Persistent memory system for Concord.
    Survives across sessions, auto-injects into agent prompts.
    """
    
    def __init__(self):
        self.memory_dir = MEMORY_DIR
        self.user_file = USER_FILE
        self.memory_file = MEMORY_FILE
        
        # Ensure directories exist
        MEMORY_DIR.mkdir(parents=True, exist_ok=True)
        
        # Initialize files if they don't exist
        self._ensure_files_exist()
    
    def _ensure_files_exist(self):
        """Create memory files if they don't exist"""
        if not self.user_file.exists():
            self.user_file.write_text("""# User Profile

## Identity
- Name: [User]
- Role: [Your role]

## Preferences
- [Auto-saved preferences appear here]

## Goals
- [Your long-term goals]

---
*Last updated: Never*
""")
            logger.info("USER.md created")
        
        if not self.memory_file.exists():
            self.memory_file.write_text("""# Agent Memory

## Environment Facts
- [Auto-discovered environment details]

## Tool Quirks
- [Learned tool behaviors]

## Project Conventions
- [Discovered project patterns]

## Lessons Learned
- [Hard-won insights from past tasks]

---
*Last updated: Never*
""")
            logger.info("MEMORY.md created")
    
    # ========================================================================
    # USER MEMORY (USER.md)
    # ========================================================================
    def read_user(self) -> str:
        """Read user profile"""
        return self.user_file.read_text()
    
    def write_user(self, content: str) -> bool:
        """Write user profile"""
        try:
            self.user_file.write_text(content[:MAX_USER_CHARS])
            logger.info("USER.md updated", chars=len(content))
            return True
        except Exception as e:
            logger.error("USER.md write failed", error=str(e))
            return False
    
    def add_to_user(self, section: str, content: str) -> bool:
        """
        Add entry to user profile.
        
        Args:
            section: Section name (e.g., "Preferences", "Goals")
            content: Content to add
        """
        try:
            current = self.user_file.read_text()
            
            # Check if section exists
            if f"## {section}" not in current:
                # Add new section before the horizontal rule
                lines = current.split('\n')
                insert_idx = len(lines) - 2  # Before last rule
                
                new_section = f"\n## {section}\n{content}\n"
                lines.insert(insert_idx, new_section)
                
                updated = '\n'.join(lines)
            else:
                # Add to existing section
                lines = current.split('\n')
                insert_idx = -1
                
                for i, line in enumerate(lines):
                    if line == f"## {section}":
                        insert_idx = i + 1
                        break
                
                if insert_idx > 0:
                    # Find next section or end
                    end_idx = len(lines)
                    for i in range(insert_idx, len(lines)):
                        if lines[i].startswith("## "):
                            end_idx = i
                            break
                    
                    # Insert content
                    lines.insert(insert_idx, content)
                    updated = '\n'.join(lines)
                else:
                    updated = current
            
            return self.write_user(updated)
        except Exception as e:
            logger.error("Add to USER.md failed", error=str(e))
            return False
    
    # ========================================================================
    # AGENT MEMORY (MEMORY.md)
    # ========================================================================
    def read_memory(self) -> str:
        """Read agent memory"""
        return self.memory_file.read_text()
    
    def write_memory(self, content: str) -> bool:
        """Write agent memory"""
        try:
            self.memory_file.write_text(content[:MAX_MEMORY_CHARS])
            logger.info("MEMORY.md updated", chars=len(content))
            return True
        except Exception as e:
            logger.error("MEMORY.md write failed", error=str(e))
            return False
    
    def add_to_memory(self, category: str, content: str) -> bool:
        """
        Add entry to agent memory.
        
        Categories:
        - Environment Facts
        - Tool Quirks
        - Project Conventions
        - Lessons Learned
        """
        try:
            current = self.memory_file.read_text()
            
            # Check if category exists
            if f"## {category}" not in current:
                # Add new category
                lines = current.split('\n')
                insert_idx = len(lines) - 2
                
                new_category = f"\n## {category}\n- {content}\n"
                lines.insert(insert_idx, new_category)
                
                updated = '\n'.join(lines)
            else:
                # Add to existing category
                lines = current.split('\n')
                
                found_idx = -1
                for i, line in enumerate(lines):
                    if line == f"## {category}":
                        found_idx = i
                        break
                
                if found_idx >= 0:
                    # Insert after category header
                    lines.insert(found_idx + 1, f"- {content}")
                    updated = '\n'.join(lines)
                else:
                    updated = current
            
            return self.write_memory(updated)
        except Exception as e:
            logger.error("Add to MEMORY.md failed", error=str(e))
            return False
    
    # ========================================================================
    # AUTO-SAVE TRIGGERS
    # ========================================================================
    def save_user_preference(self, preference: str) -> bool:
        """Auto-save user preference"""
        return self.add_to_user("Preferences", preference)
    
    def save_user_correction(self, correction: str) -> bool:
        """Save user correction (high priority)"""
        return self.add_to_user("Corrections", correction)
    
    def save_environment_fact(self, fact: str) -> bool:
        """Save discovered environment fact"""
        return self.add_to_memory("Environment Facts", fact)
    
    def save_tool_quirk(self, quirk: str) -> bool:
        """Save learned tool behavior"""
        return self.add_to_memory("Tool Quirks", quirk)
    
    def save_lesson_learned(self, lesson: str) -> bool:
        """Save hard-won insight"""
        return self.add_to_memory("Lessons Learned", lesson)
    
    # ========================================================================
    # PROMPT INJECTION
    # ========================================================================
    def get_injection_prompt(self) -> str:
        """
        Get memory content to inject into agent prompts.
        Compact, focused on facts that matter.
        """
        user = self.read_user()
        memory = self.read_memory()
        
        # Extract just the content (skip headers)
        user_content = self._extract_sections(user, ["Identity", "Preferences", "Goals"])
        memory_content = self._extract_sections(memory, ["Environment Facts", "Tool Quirks", "Project Conventions"])
        
        prompt = "═══ CONCORD CONTEXT (Auto-Injected) ═══\n\n"
        
        if user_content:
            prompt += "📋 USER CONTEXT:\n" + user_content + "\n\n"
        
        if memory_content:
            prompt += "🧠 AGENT MEMORY:\n" + memory_content + "\n\n"
        
        prompt += "═══ END CONTEXT ═══"
        
        return prompt
    
    def _extract_sections(self, content: str, sections: List[str]) -> str:
        """Extract specific sections from markdown"""
        lines = content.split('\n')
        result = []
        
        current_section = None
        for line in lines:
            if line.startswith("## "):
                section_name = line[3:].strip()
                current_section = section_name if section_name in sections else None
            elif current_section and line.strip() and not line.startswith("#"):
                result.append(line)
        
        return '\n'.join(result[:50])  # Limit to 50 lines
    
    # ========================================================================
    # SESSION MEMORY (TEMPORARY)
    # ========================================================================
    def add_session_note(self, note: str) -> bool:
        """Add note to current session (not persisted)"""
        # Could store in Redis/SQLite for long-term
        logger.debug("Session note", note=note)
        return True
    
    def get_session_context(self, limit: int = 10) -> List[str]:
        """Get recent session notes"""
        # Placeholder - implement with session DB
        return []


# Global instance
memory_system = ConcordMemory()


def get_memory() -> ConcordMemory:
    """Get memory system instance"""
    return memory_system
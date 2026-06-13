"""
Concord Skills System - Reusable Workflow Templates
Load, create, patch, and manage skill-based workflows.
Skills encode procedural knowledge for recurring task types.
"""
import os
import structlog
from pathlib import Path
from typing import Dict, List, Optional, Any
import yaml
from dataclasses import dataclass, asdict
from datetime import datetime

logger = structlog.get_logger()

# Skills directory
SKILLS_DIR = Path.home() / ".concord" / "skills"


@dataclass
class SkillMetadata:
    """Skill frontmatter metadata"""
    name: str
    description: str
    trigger_conditions: List[str]
    steps: List[str]
    pitfalls: List[str]
    verification: List[str]
    category: str = "general"
    version: str = "1.0.0"
    created: str = ""
    updated: str = ""


class ConcordSkills:
    """
    Skills system for Concord.
    Encodes reusable workflows as markdown files with YAML frontmatter.
    """
    
    def __init__(self):
        self.skills_dir = SKILLS_DIR
        SKILLS_DIR.mkdir(parents=True, exist_ok=True)
    
    # ========================================================================
    # SKILL DISCOVERY
    # ========================================================================
    def skills_list(self, category: str = None) -> List[Dict[str, str]]:
        """
        List available skills.
        
        Args:
            category: Optional category filter
            
        Returns:
            List of {name, description, category}
        """
        skills = []
        
        for skill_dir in SKILLS_DIR.iterdir():
            if not skill_dir.is_dir():
                continue
            
            skill_file = skill_dir / "SKILL.md"
            if not skill_file.exists():
                continue
            
            try:
                metadata = self._read_skill_metadata(skill_file)
                
                if category and metadata.category != category:
                    continue
                
                skills.append({
                    "name": metadata.name,
                    "description": metadata.description,
                    "category": metadata.category
                })
            except Exception as e:
                logger.warning("Failed to load skill", path=str(skill_dir), error=str(e))
        
        return sorted(skills, key=lambda x: x["name"])
    
    def skill_view(self, name: str, file_path: str = None) -> Dict[str, Any]:
        """
        Load a skill's full content.
        
        Args:
            name: Skill name (directory name)
            file_path: Optional linked file path (references/, templates/, scripts/)
            
        Returns:
            Skill content with metadata and linked files
        """
        skill_dir = SKILLS_DIR / name
        skill_file = skill_dir / "SKILL.md"
        
        if not skill_file.exists():
            return {"error": f"Skill '{name}' not found"}
        
        # Read main skill file
        if file_path:
            # Load linked file
            linked_file = skill_dir / file_path
            if not linked_file.exists():
                return {"error": f"File '{file_path}' not found"}
            
            return {
                "name": name,
                "file_path": file_path,
                "content": linked_file.read_text()
            }
        else:
            # Load main SKILL.md
            content = skill_file.read_text()
            metadata = self._read_skill_metadata(skill_file)
            
            # Find linked files
            linked_files = self._find_linked_files(skill_dir)
            
            return {
                "name": name,
                "content": content,
                "metadata": asdict(metadata),
                "linked_files": linked_files
            }
    
    def _find_linked_files(self, skill_dir: Path) -> Dict[str, List[str]]:
        """Find all linked files in skill directory"""
        linked = {
            "references": [],
            "templates": [],
            "scripts": []
        }
        
        for subdir in ["references", "templates", "scripts"]:
            subpath = skill_dir / subdir
            if subpath.exists():
                for f in subpath.iterdir():
                    if f.is_file():
                        linked[subdir].append(str(f.relative_to(skill_dir)))
        
        return linked
    
    def _read_skill_metadata(self, skill_file: Path) -> SkillMetadata:
        """Parse YAML frontmatter from SKILL.md"""
        content = skill_file.read_text()
        
        # Extract YAML frontmatter
        if not content.startswith("---"):
            raise ValueError("Missing YAML frontmatter")
        
        end_idx = content.find("---", 3)
        if end_idx == -1:
            raise ValueError("Malformed YAML frontmatter")
        
        yaml_content = content[4:end_idx].strip()
        metadata_dict = yaml.safe_load(yaml_content)
        
        return SkillMetadata(
            name=metadata_dict.get("name", "Unknown"),
            description=metadata_dict.get("description", ""),
            trigger_conditions=metadata_dict.get("trigger_conditions", []),
            steps=metadata_dict.get("steps", []),
            pitfalls=metadata_dict.get("pitfalls", []),
            verification=metadata_dict.get("verification", []),
            category=metadata_dict.get("category", "general"),
            version=metadata_dict.get("version", "1.0.0"),
            created=metadata_dict.get("created", ""),
            updated=metadata_dict.get("updated", "")
        )
    
    # ========================================================================
    # SKILL MANAGEMENT
    # ========================================================================
    def skill_manage(self, action: str, name: str, **kwargs) -> Dict[str, Any]:
        """
        Manage skills (create, patch, edit, delete).
        
        Args:
            action: One of create, patch, edit, delete, write_file, remove_file
            name: Skill name
            kwargs: Action-specific parameters
            
        Returns:
            Result dict with success status
        """
        actions = {
            "create": self._skill_create,
            "patch": self._skill_patch,
            "edit": self._skill_edit,
            "delete": self._skill_delete,
            "write_file": self._skill_write_file,
            "remove_file": self._skill_remove_file
        }
        
        if action not in actions:
            return {"success": False, "error": f"Unknown action: {action}"}
        
        try:
            return actions[action](name, **kwargs)
        except Exception as e:
            logger.error(f"Skill {action} failed", skill=name, error=str(e))
            return {"success": False, "error": str(e)}
    
    def _skill_create(self, name: str, content: str, category: str = "general") -> Dict:
        """Create new skill"""
        skill_dir = SKILLS_DIR / name
        
        if skill_dir.exists():
            return {"success": False, "error": f"Skill '{name}' already exists"}
        
        skill_dir.mkdir(parents=True, exist_ok=True)
        skill_file = skill_dir / "SKILL.md"
        
        # Add creation timestamp to content if not present
        if "created:" not in content:
            content = content.replace(
                f"version: 1.0.0",
                f"version: 1.0.0\ncreated: {datetime.now().isoformat()}"
            )
        
        skill_file.write_text(content)
        
        logger.info("Skill created", name=name, category=category)
        
        return {
            "success": True,
            "name": name,
            "path": str(skill_file),
            "category": category
        }
    
    def _skill_patch(self, name: str, old_string: str, new_string: str = "",
                     replace_all: bool = False, file_path: str = "SKILL.md") -> Dict:
        """Patch skill file (find-and-replace)"""
        skill_dir = SKILLS_DIR / name
        target_file = skill_dir / file_path
        
        if not target_file.exists():
            return {"success": False, "error": f"File not found: {file_path}"}
        
        content = target_file.read_text()
        
        if replace_all:
            new_content = content.replace(old_string, new_string)
        else:
            new_content = content.replace(old_string, new_string, 1)
        
        if new_content == content:
            return {"success": False, "error": "Pattern not found"}
        
        target_file.write_text(new_content)
        
        # Update timestamp
        self._update_timestamp(name)
        
        logger.info("Skill patched", name=name, file=file_path)
        
        return {"success": True, "diff": f"- {old_string}\n+ {new_string}"}
    
    def _skill_edit(self, name: str, content: str, file_path: str = "SKILL.md") -> Dict:
        """Full rewrite of skill file"""
        skill_dir = SKILLS_DIR / name
        target_file = skill_dir / file_path
        
        if not target_file.exists():
            return {"success": False, "error": f"File not found: {file_path}"}
        
        target_file.write_text(content)
        self._update_timestamp(name)
        
        logger.info("Skill edited", name=name, file=file_path)
        
        return {"success": True}
    
    def _skill_delete(self, name: str, absorbed_into: str = None) -> Dict:
        """
        Delete skill.
        
        Args:
            absorbed_into: If provided, skill was merged into another skill
                          Empty string means pruned with no replacement
                          None means unclear intent
        """
        skill_dir = SKILLS_DIR / name
        
        if not skill_dir.exists():
            return {"success": False, "error": f"Skill '{name}' not found"}
        
        # Log deletion intent
        if absorbed_into is not None:
            logger.info(
                "Skill deleted",
                name=name,
                absorbed_into=absorbed_into or "NONE (pruned)"
            )
        else:
            logger.warning("Skill deleted without absorption declaration", name=name)
        
        # Remove directory
        import shutil
        shutil.rmtree(skill_dir)
        
        return {"success": True, "absorbed_into": absorbed_into}
    
    def _skill_write_file(self, name: str, file_path: str, file_content: str) -> Dict:
        """Write file in skill directory"""
        skill_dir = SKILLS_DIR / name
        
        if not skill_dir.exists():
            return {"success": False, "error": f"Skill '{name}' not found"}
        
        # Validate path is in allowed subdirs
        allowed_prefixes = ["references/", "templates/", "scripts/", "assets/"]
        if not any(file_path.startswith(p) for p in allowed_prefixes):
            return {"success": False, "error": "File must be in references/, templates/, scripts/, or assets/"}
        
        target_file = skill_dir / file_path
        target_file.parent.mkdir(parents=True, exist_ok=True)
        target_file.write_text(file_content)
        
        logger.info("Skill file written", name=name, file=file_path)
        
        return {"success": True}
    
    def _skill_remove_file(self, name: str, file_path: str) -> Dict:
        """Remove file from skill directory"""
        skill_dir = SKILLS_DIR / name
        target_file = skill_dir / file_path
        
        if not target_file.exists():
            return {"success": False, "error": f"File not found: {file_path}"}
        
        target_file.unlink()
        
        logger.info("Skill file removed", name=name, file=file_path)
        
        return {"success": True}
    
    def _update_timestamp(self, name: str):
        """Update skill's updated timestamp"""
        skill_file = SKILLS_DIR / name / "SKILL.md"
        if not skill_file.exists():
            return
        
        content = skill_file.read_text()
        timestamp = f"updated: {datetime.now().isoformat()}\n"
        
        if "updated:" in content:
            # Replace existing
            import re
            content = re.sub(r"updated: .*\n", timestamp, content)
        else:
            # Add after created or version
            if "created:" in content:
                content = content.replace("created:", f"created:\n{timestamp}")
            else:
                content = content.replace("version:", f"version:\n{timestamp}")
        
        skill_file.write_text(content)
    
    # ========================================================================
    # SKILL VIEW (HELPER)
    # ========================================================================
    def skill_view_helper(self, name: str) -> str:
        """Get formatted skill view for display"""
        result = self.skill_view(name)
        
        if "error" in result:
            return result["error"]
        
        metadata = result.get("metadata", {})
        content = result.get("content", "")
        linked = result.get("linked_files", {})
        
        output = f"# {metadata.get('name', name)}\n\n"
        output += f"**Description:** {metadata.get('description', 'N/A')}\n"
        output += f"**Category:** {metadata.get('category', 'general')}\n"
        output += f"**Version:** {metadata.get('version', '1.0.0')}\n\n"
        
        if metadata.get('trigger_conditions'):
            output += "**Triggers:**\n"
            for cond in metadata['trigger_conditions']:
                output += f"- {cond}\n"
            output += "\n"
        
        if metadata.get('steps'):
            output += "**Steps:**\n"
            for i, step in enumerate(metadata['steps'], 1):
                output += f"{i}. {step}\n"
            output += "\n"
        
        if metadata.get('pitfalls'):
            output += "**Pitfalls:**\n"
            for pit in metadata['pitfalls']:
                output += f"⚠️ {pit}\n"
            output += "\n"
        
        if linked:
            output += "**Linked Files:**\n"
            for section, files in linked.items():
                if files:
                    output += f"- {section}: {', '.join(files)}\n"
        
        return output


# Global instance
skills_system = ConcordSkills()


def get_skills() -> ConcordSkills:
    """Get skills system instance"""
    return skills_system
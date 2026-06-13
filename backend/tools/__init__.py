"""
Concord Tool System - Native Tool Integration
All tools built directly into Concord agents
"""
import httpx
import structlog
from typing import Dict, List, Optional, Any
import json
import os
import re

logger = structlog.get_logger()


class ConcordTools:
    """
    Native tool system for Concord agents.
    Every tool is callable by any agent during workflow execution.
    """
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key
        self.web_session = httpx.AsyncClient(
            timeout=30.0,
            headers={"User-Agent": "Concord/1.0"}
        )
        
    async def close(self):
        """Cleanup"""
        await self.web_session.aclose()
    
    # ========================================================================
    # WEB SEARCH TOOL
    # ========================================================================
    async def web_search(self, query: str, limit: int = 5) -> Dict:
        """
        Search the web for information.
        
        Args:
            query: Search query
            limit: Max results (default: 5)
            
        Returns:
            {"data": {"web": [{"url", "title", "description"}, ...]}}
        """
        logger.info("Web search", query=query, limit=limit)
        
        # Use DuckDuckGo HTML API (no key needed)
        try:
            url = f"https://html.duckduckgo.com/html/?q={query}"
            response = await self.web_session.get(url)
            response.raise_for_status()
            
            # Parse results (simplified)
            results = []
            # Parse HTML for results... (simplified for demo)
            
            return {
                "data": {
                    "web": results[:limit]
                }
            }
        except Exception as e:
            logger.error("Web search failed", error=str(e))
            return {"data": {"web": []}}
    
    async def web_extract(self, urls: List[str]) -> Dict:
        """
        Extract content from web pages.
        
        Args:
            urls: List of URLs to extract
            
        Returns:
            {"results": [{"url", "title", "content", "error"}, ...]}
        """
        logger.info("Web extract", urls=urls)
        
        results = []
        for url in urls:
            try:
                response = await self.web_session.get(url)
                response.raise_for_status()
                
                # Simple text extraction
                content = response.text[:10000]  # Limit to 10k chars
                
                results.append({
                    "url": url,
                    "title": url,
                    "content": content,
                    "error": None
                })
            except Exception as e:
                results.append({
                    "url": url,
                    "title": url,
                    "content": "",
                    "error": str(e)
                })
        
        return {"results": results}
    
    # ========================================================================
    # FILE TOOLS
    # ========================================================================
    def read_file(self, path: str, offset: int = 1, limit: int = 500) -> Dict:
        """
        Read a text file with line numbers.
        
        Args:
            path: File path
            offset: Start line (1-indexed)
            limit: Max lines to read
            
        Returns:
            {"content": "...", "total_lines": N}
        """
        logger.info("Read file", path=path, offset=offset, limit=limit)
        
        try:
            with open(path, 'r') as f:
                lines = f.readlines()
            
            total = len(lines)
            content = ''.join(lines[offset-1:offset-1+limit])
            
            return {
                "content": content,
                "total_lines": total
            }
        except Exception as e:
            logger.error("Read file failed", path=path, error=str(e))
            return {"content": "", "total_lines": 0, "error": str(e)}
    
    def write_file(self, path: str, content: str) -> Dict:
        """
        Write content to a file (overwrites).
        
        Args:
            path: File path
            content: Content to write
            
        Returns:
            {"success": True, "path": "..."}
        """
        logger.info("Write file", path=path, bytes=len(content))
        
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w') as f:
                f.write(content)
            
            return {"success": True, "path": path}
        except Exception as e:
            logger.error("Write file failed", path=path, error=str(e))
            return {"success": False, "error": str(e)}
    
    def search_files(self, pattern: str, target: str = "content", 
                     path: str = ".", file_glob: str = None, 
                     limit: int = 50) -> Dict:
        """
        Search file contents or find files by name.
        
        Args:
            pattern: Regex pattern (content) or glob (files)
            target: "content" or "files"
            path: Search directory
            file_glob: Filter by pattern (e.g., "*.py")
            limit: Max results
            
        Returns:
            {"matches": [...]}
        """
        logger.info("Search files", pattern=pattern, target=target)
        
        matches = []
        
        try:
            if target == "files":
                # Find files by glob
                import glob as globlib
                files = globlib.glob(os.path.join(path, pattern))
                
                for f in files[:limit]:
                    matches.append({
                        "path": f,
                        "type": "file"
                    })
            else:
                # Search inside files
                for root, dirs, files in os.walk(path):
                    # Skip common ignore dirs
                    dirs[:] = [d for d in dirs if d not in ['.git', 'node_modules', '__pycache__']]
                    
                    for file in files:
                        if file_glob and not re.match(file_glob, file):
                            continue
                        
                        filepath = os.path.join(root, file)
                        
                        try:
                            with open(filepath, 'r', errors='ignore') as f:
                                content = f.read()
                                
                            if re.search(pattern, content, re.IGNORECASE):
                                matches.append({
                                    "path": filepath,
                                    "type": "content_match",
                                    "preview": content[:200]
                                })
                                
                            if len(matches) >= limit:
                                break
                        except:
                            pass
                    
                    if len(matches) >= limit:
                        break
        except Exception as e:
            logger.error("Search failed", error=str(e))
        
        return {"matches": matches}
    
    def patch_file(self, path: str, old_string: str, new_string: str, 
                   replace_all: bool = False) -> Dict:
        """
        Find-and-replace in a file.
        
        Args:
            path: File path
            old_string: Text to find
            new_string: Replacement text
            replace_all: Replace all occurrences
            
        Returns:
            {"success": True, "diff": "..."}
        """
        logger.info("Patch file", path=path, replace_all=replace_all)
        
        try:
            with open(path, 'r') as f:
                content = f.read()
            
            if replace_all:
                new_content = content.replace(old_string, new_string)
            else:
                new_content = content.replace(old_string, new_string, 1)
            
            if new_content == content:
                return {"success": False, "error": "Pattern not found"}
            
            # Write back
            with open(path, 'w') as f:
                f.write(new_content)
            
            # Create simple diff
            diff = f"--- {path}\n+++ {path}\n-{old_string}\n+{new_string}"
            
            return {"success": True, "diff": diff}
        except Exception as e:
            logger.error("Patch failed", path=path, error=str(e))
            return {"success": False, "error": str(e)}
    
    # ========================================================================
    # TERMINAL TOOL
    # ========================================================================
    def terminal(self, command: str, timeout: int = 60, 
                 workdir: str = None) -> Dict:
        """
        Execute shell command.
        
        Args:
            command: Shell command
            timeout: Max seconds
            workdir: Working directory
            
        Returns:
            {"output": "...", "exit_code": N}
        """
        logger.info("Terminal", command=command, timeout=timeout)
        
        import subprocess
        
        try:
            result = subprocess.run(
                command,
                shell=True,
                cwd=workdir,
                timeout=timeout,
                capture_output=True,
                text=True
            )
            
            return {
                "output": result.stdout + result.stderr,
                "exit_code": result.returncode
            }
        except subprocess.TimeoutExpired:
            return {
                "output": f"Command timed out after {timeout}s",
                "exit_code": -1
            }
        except Exception as e:
            return {
                "output": str(e),
                "exit_code": -1
            }


# ============================================================================
# TOOL REGISTRY
# ============================================================================

TOOL_REGISTRY = {
    "web_search": {
        "func": "web_search",
        "desc": "Search the web for information",
        "params": ["query", "limit"]
    },
    "web_extract": {
        "func": "web_extract", 
        "desc": "Extract content from URLs",
        "params": ["urls"]
    },
    "read_file": {
        "func": "read_file",
        "desc": "Read a text file",
        "params": ["path", "offset", "limit"]
    },
    "write_file": {
        "func": "write_file",
        "desc": "Write content to a file",
        "params": ["path", "content"]
    },
    "search_files": {
        "func": "search_files",
        "desc": "Search files by name or content",
        "params": ["pattern", "target", "path", "file_glob", "limit"]
    },
    "patch_file": {
        "func": "patch_file",
        "desc": "Find-and-replace in a file",
        "params": ["path", "old_string", "new_string", "replace_all"]
    },
    "terminal": {
        "func": "terminal",
        "desc": "Execute shell commands",
        "params": ["command", "timeout", "workdir"]
    }
}


def get_available_tools() -> Dict:
    """Get all available tools"""
    return TOOL_REGISTRY


def create_tool_system(api_key: str = None) -> ConcordTools:
    """Create tool system instance"""
    return ConcordTools(api_key=api_key)
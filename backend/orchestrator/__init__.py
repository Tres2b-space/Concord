"""
Concord Agent Orchestrator - Unified Tool Integration
Auto-detect tool intents in agent prompts, execute tools, merge outputs.
All 14 capabilities accessible to any agent.
"""
import re
import json
import structlog
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass

logger = structlog.get_logger()


@dataclass
class ToolIntent:
    """Detected tool usage intent"""
    tool_name: str
    confidence: float
    parameters: Dict[str, Any]
    reason: str


class ConcordOrchestrator:
    """
    Orchestrates tool execution for agents.
    Detects when agents need to use tools and executes them.
    """
    
    def __init__(self):
        self.tools = None  # Initialized later
        self.tool_patterns = self._build_tool_patterns()
        
    def _build_tool_patterns(self) -> Dict[str, List[str]]:
        """Build regex patterns for detecting tool usage intents"""
        return {
            # Web Search
            "web_search": [
                r"(?:search|find|look up|google)\s+(?:for\s+)?(.+?)(?:\s+(?:on\s+)?the\s+(?:web|internet))?",
                r"(?:what|who|when|where|why|how)\s+(?:is|are|was|were|does|did)\s+(.+?)",
                r"(?:get\s+)?(?:information|data|details|news|articles)\s+(?:about|on|regarding)\s+(.+)",
                r"(?:latest|recent|current)\s+(?:news|updates|trends|developments)\s+(?:about|on|for)\s+(.+)"
            ],
            
            # File Read
            "read_file": [
                r"(?:read|open|load|show|display|view)\s+(?:the\s+)?(?:file|document)?\s+['\"]?([^'\"]+)['\"]?",
                r"(?:what|what's|whats)\s+(?:in|is\s+in|does\s+)\s+(?:the\s+)?(?:file|document)?\s+['\"]?([^'\"]+)['\"]?",
                r"(?:get|fetch|retrieve)\s+(?:the\s+)?(?:contents|content|text)\s+(?:of|from)\s+(.+)",
                r"cat\s+(.+)",  # Unix cat command
                r"(?:check|inspect|examine)\s+(?:the\s+)?(?:file|document)?\s+(.+)"
            ],
            
            # File Write
            "write_file": [
                r"(?:write|save|create|store|output)\s+(?:the\s+)?(?:following|this)\s+(?:content|data|text)?\s+(?:to|in|into)\s+(?:a\s+)?(?:file\s+)?['\"]?([^'\"]+)['\"]?",
                r"(?:create|make|generate)\s+(?:a\s+)?(?:new\s+)?(?:file|document|script)\s+(?:named?|called|as)?\s+['\"]?([^'\"]+)['\"]?\s+(?:with|containing|that\s+has)",
                r"(?:save|export|write)\s+(.+?)\s+(?:to|as|into)\s+(?:a\s+)?file\s+(?:named?|called)?\s+['\"]?([^'\"]+)['\"]?",
                r"echo\s+[\"'](.+)[\"']\s*>\s*(.+)"  # Unix echo redirect
            ],
            
            # File Search
            "search_files": [
                r"(?:find|search|locate|look for)\s+(?:files?|documents?)\s+(?:that\s+)?(?:contain|with)\s+(.+)",
                r"(?:search|grep|scan)\s+(?:in|through|across)\s+(?:the\s+)?(?:directory|folder|project)?\s+(?:for|to\s+find)\s+(.+)",
                r"(?:where|what)\s+(?:is|are)\s+(?:the\s+)?(?:file|files?)\s+(?:that\s+)?(?:contain|with)\s+(.+)",
                r"(?:list|show|find)\s+(?:all\s+)?(?:\.py|\.js|\.md|\.txt|code)\s+(?:files?|documents?)",
                r"find\s+.+?(?:-name|-type)\s+"  # Unix find command
            ],
            
            # File Patch
            "patch_file": [
                r"(?:replace|change|update|modify|edit)\s+(?:['\"]?([^'\"]+)['\"]?\s+(?:with|to)\s+['\"]?([^'\"]+)['\"]?|in\s+(?:file\s+)?['\"]?([^'\"]+)['\"]?)",
                r"(?:fix|correct|adjust|amend)\s+(?:the\s+)?(?:following|this)\s+(?:text|code|string)\s+(?:in\s+)?(?:file\s+)?['\"]?([^'\"]+)['\"]?",
                r"(?:substitute|swap)\s+(?:['\"]?([^'\"]+)['\"]?\s+(?:for|with)\s+['\"]?([^'\"]+)['\"]?)",
                r"sed\s+-i\s+.+?(?:replace|s/)"  # Unix sed command
            ],
            
            # Terminal
            "terminal": [
                r"(?:run|execute|invoke|launch|start)\s+(?:the\s+)?(?:command|script|program|process)\s+['\"]?(.+)['\"]?",
                r"(?:execute|run)\s+(?:a\s+)?(?:shell|terminal|bash|system)\s+(?:command|script)\s+(?:to|that)\s+(.+)",
                r"(?:install|pip|npm|apt|brew)\s+(.+)",  # Package managers
                r"(?:git|docker|python|node)\s+(.+)",  # Common CLIs
                r"^\s*(\w+)\s+(.+)\s*$"  # Generic command pattern
            ],
            
            # Vision
            "vision": [
                r"(?:analyze|examine|inspect|look at|view)\s+(?:the\s+)?(?:image|picture|photo|screenshot|diagram|chart|graph)",
                r"(?:what|describe)\s+(?:is|do you see in|can you tell about)\s+(?:this|the)\s+(?:image|picture|photo)",
                r"(?:extract|read|get|detect)\s+(?:the\s+)?(?:text|words|content)\s+(?:from|in)\s+(?:the\s+)?(?:image|picture|screenshot)",
                r"(?:ocr|optical\s+character\s+recognition)\s+(.+)?",
                r"(?:describe|explain|tell me about)\s+(?:this|the)\s+(?:image|visual|diagram)"
            ],
            
            # TTS
            "tts": [
                r"(?:speak|say|read aloud|vocalize|narrate)\s+(?:the\s+)?(?:following|this)?\s+(?:text|content|message)?",
                r"(?:convert|transform|change)\s+(?:this|the\s+)?(?:text|words)\s+(?:to|into)\s+(?:speech|audio|voice)",
                r"(?:generate|create|produce)\s+(?:an\s+)?(?:audio|voice|speech)\s+(?:version|file|output)?\s+(?:of|for)\s+(.+)",
                r"(?:play|synthesize)\s+(?:audio|speech)\s+(?:for|from)\s+(.+)"
            ]
        }
    
    def detect_tool_intent(self, text: str) -> List[ToolIntent]:
        """
        Detect tool usage intents in text.
        
        Args:
            text: Agent prompt or message
            
        Returns:
            List of detected tool intents
        """
        intents = []
        text_lower = text.lower()
        
        for tool_name, patterns in self.tool_patterns.items():
            for pattern in patterns:
                match = re.search(pattern, text_lower, re.IGNORECASE)
                if match:
                    # Extract parameters
                    params = self._extract_parameters(tool_name, match, text)
                    
                    intent = ToolIntent(
                        tool_name=tool_name,
                        confidence=0.8,  # Base confidence
                        parameters=params,
                        reason=f"Matched pattern: {pattern}"
                    )
                    
                    intents.append(intent)
                    break  # One match per tool is enough
        
        # Sort by confidence
        intents.sort(key=lambda x: x.confidence, reverse=True)
        
        logger.info("Detected tool intents", count=len(intents), intents=[i.tool_name for i in intents])
        
        return intents
    
    def _extract_parameters(self, tool_name: str, match: re.Match, full_text: str) -> Dict[str, Any]:
        """Extract parameters for a tool based on match groups"""
        groups = match.groups() if match.groups() else []
        
        params = {}
        
        if tool_name == "web_search":
            params["query"] = groups[0] if groups else full_text[:100]
            params["limit"] = 5
        
        elif tool_name in ["read_file", "write_file", "search_files", "patch_file"]:
            if groups:
                params["path"] = groups[0].strip().strip("'\"")
            if tool_name == "patch_file" and len(groups) >= 2:
                params["old_string"] = groups[0].strip().strip("'\"") if groups[0] else ""
                params["new_string"] = groups[1].strip().strip("'\"") if len(groups) > 1 else ""
        
        elif tool_name == "terminal":
            if groups:
                params["command"] = groups[0].strip().strip("'\"")
            params["timeout"] = 60
        
        elif tool_name == "vision":
            params["question"] = "What is in this image?"
            # In real impl, would need image_url from context
        
        elif tool_name == "tts":
            if groups:
                params["text"] = groups[0].strip().strip("'\"")
            params["voice"] = "default"
        
        return params
    
    async def execute_tool_intent(
        self,
        intent: ToolIntent,
        context: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Execute a detected tool intent.
        
        Args:
            intent: Detected tool intent
            context: Additional context (e.g., image URLs for vision)
            
        Returns:
            Tool execution result
        """
        logger.info("Executing tool intent", tool=intent.tool_name, params=intent.parameters)
        
        # Import tools lazily
        if not self.tools:
            from backend.tools import create_tool_system
            from backend.vision import get_vision
            from backend.tts import get_tts
            
            self.tools = create_tool_system()
            self.vision = get_vision()
            self.tts = get_tts()
        
        try:
            if intent.tool_name == "web_search":
                result = await self.tools.web_search(
                    intent.parameters.get("query", ""),
                    intent.parameters.get("limit", 5)
                )
            
            elif intent.tool_name == "read_file":
                result = self.tools.read_file(
                    intent.parameters.get("path", ""),
                    intent.parameters.get("offset", 1),
                    intent.parameters.get("limit", 500)
                )
            
            elif intent.tool_name == "write_file":
                result = self.tools.write_file(
                    intent.parameters.get("path", ""),
                    intent.parameters.get("content", "")
                )
            
            elif intent.tool_name == "search_files":
                result = self.tools.search_files(
                    intent.parameters.get("pattern", ""),
                    intent.parameters.get("target", "content"),
                    intent.parameters.get("path", "."),
                    intent.parameters.get("file_glob"),
                    intent.parameters.get("limit", 50)
                )
            
            elif intent.tool_name == "patch_file":
                result = self.tools.patch_file(
                    intent.parameters.get("path", ""),
                    intent.parameters.get("old_string", ""),
                    intent.parameters.get("new_string", ""),
                    intent.parameters.get("replace_all", False)
                )
            
            elif intent.tool_name == "terminal":
                result = self.tools.terminal(
                    intent.parameters.get("command", ""),
                    intent.parameters.get("timeout", 60),
                    intent.parameters.get("workdir")
                )
            
            elif intent.tool_name == "vision":
                image_url = context.get("image_url") if context else None
                if not image_url:
                    return {
                        "success": False,
                        "error": "No image_url provided in context for vision tool"
                    }
                
                result = await self.vision.analyze_image(
                    image_url,
                    intent.parameters.get("question", "What is in this image?")
                )
            
            elif intent.tool_name == "tts":
                result = await self.tts.synthesize(
                    intent.parameters.get("text", ""),
                    intent.parameters.get("voice", "default")
                )
            
            else:
                result = {
                    "success": False,
                    "error": f"Unknown tool: {intent.tool_name}"
                }
            
            return {
                "tool": intent.tool_name,
                "success": result.get("success", True),
                "result": result,
                "intent_reason": intent.reason
            }
            
        except Exception as e:
            logger.error("Tool execution failed", tool=intent.tool_name, error=str(e))
            return {
                "tool": intent.tool_name,
                "success": False,
                "error": str(e),
                "intent_reason": intent.reason
            }
    
    async def process_agent_prompt(
        self,
        agent_type: str,
        prompt: str,
        context: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Process an agent's prompt through the orchestrator.
        Detects tool intents, executes them, and returns enriched response.
        
        Args:
            agent_type: Type of agent (planner, research, coding, explainer)
            prompt: Agent's prompt/message
            context: Additional context
            
        Returns:
            {
                "original_prompt": str,
                "detected_tools": [str],
                "tool_results": [...],
                "enriched_response": str,
                "final_output": str
            }
        """
        logger.info("Processing agent prompt", agent=agent_type, prompt_length=len(prompt))
        
        # Step 1: Detect tool intents
        intents = self.detect_tool_intent(prompt)
        
        if not intents:
            # No tools needed, return as-is
            return {
                "original_prompt": prompt,
                "detected_tools": [],
                "tool_results": [],
                "enriched_response": prompt,
                "final_output": prompt,
                "used_tools": False
            }
        
        # Step 2: Execute detected intents
        tool_results = []
        for intent in intents:
            result = await self.execute_tool_intent(intent, context)
            tool_results.append(result)
        
        # Step 3: Enrich prompt with tool results
        enriched_parts = [prompt]
        
        for tool_result in tool_results:
            if tool_result.get("success"):
                enriched_parts.append(
                    f"\n\n[Tool Output: {tool_result['tool']}]\n"
                    f"{json.dumps(tool_result.get('result', {}), indent=2)}"
                )
        
        enriched_response = "\n".join(enriched_parts)
        
        # Step 4: Generate final output (merge tool results into coherent response)
        final_output = self._merge_tool_results(prompt, tool_results)
        
        return {
            "original_prompt": prompt,
            "detected_tools": [i.tool_name for i in intents],
            "tool_results": tool_results,
            "enriched_response": enriched_response,
            "final_output": final_output,
            "used_tools": True
        }
    
    def _merge_tool_results(self, original_prompt: str, tool_results: List[Dict]) -> str:
        """Merge tool results into a coherent response"""
        if not tool_results:
            return original_prompt
        
        # Simple merge: append tool outputs
        parts = [original_prompt]
        
        for result in tool_results:
            tool_name = result.get("tool", "unknown")
            if result.get("success"):
                result_data = result.get("result", {})
                if isinstance(result_data, dict):
                    summary = ", ".join(f"{k}: {v}" for k, v in list(result_data.items())[:3])
                    parts.append(f"\n[{tool_name} found: {summary}]")
                else:
                    parts.append(f"\n[{tool_name} completed]")
            else:
                parts.append(f"\n[{tool_name} failed: {result.get('error', 'unknown error')}]")
        
        return "\n".join(parts)
    
    async def close(self):
        """Cleanup resources"""
        if self.tools:
            await self.tools.close()
        if self.vision:
            await self.vision.close()
        if self.tts:
            await self.tts.close()


# Global instance
orchestrator = ConcordOrchestrator()


def get_orchestrator() -> ConcordOrchestrator:
    """Get orchestrator instance"""
    return orchestrator
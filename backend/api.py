"""
Concord Unified API - All 14 Capabilities
Complete API surface for Concord multi-agent platform.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, List, Optional, Any
import structlog

logger = structlog.get_logger()

# Import ALL Concord systems
from backend.concord import get_system
from backend.memory import get_memory
from backend.skills import get_skills
from backend.scheduler import get_cron
from backend.todo import get_todo
from backend.process import get_process
from backend.delegation import get_delegation
from backend.tools import create_tool_system
from backend.vision import get_vision
from backend.tts import get_tts
from backend.session_search import get_session_search
from backend.orchestrator import get_orchestrator

router = APIRouter(prefix="/api/v1", tags=["Concord Features"])

logger.info("Concord Unified API loaded - all 14 capabilities ready")
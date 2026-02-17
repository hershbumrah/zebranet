"""Refium Agent Framework."""

from .base_agent import BaseAgent, BaseTool
from .config import AgentConfig, get_agent_config
from .referee_agent import RefereeMatchingAgent
from .league_agent import LeagueSchedulingAgent
from .availability_agent import AvailabilityAgent
from .models import (
    AgentResponse,
    AgentToolCall,
    RefereeLookupRequest,
    GameAssignmentRequest,
    AvailabilityCheckRequest,
    RatingRequest,
)
from .prompts import (
    REFEREE_MATCHING_SYSTEM_PROMPT,
    LEAGUE_SCHEDULING_SYSTEM_PROMPT,
    AVAILABILITY_AGENT_SYSTEM_PROMPT,
)

__all__ = [
    "BaseAgent",
    "BaseTool",
    "AgentConfig",
    "get_agent_config",
    "RefereeMatchingAgent",
    "LeagueSchedulingAgent",
    "AvailabilityAgent",
    "AgentResponse",
    "AgentToolCall",
    "RefereeLookupRequest",
    "GameAssignmentRequest",
    "AvailabilityCheckRequest",
    "RatingRequest",
    "REFEREE_MATCHING_SYSTEM_PROMPT",
    "LEAGUE_SCHEDULING_SYSTEM_PROMPT",
    "AVAILABILITY_AGENT_SYSTEM_PROMPT",
]

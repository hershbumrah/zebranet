"""Pydantic models for agent requests and responses."""

from typing import Any, Optional
from pydantic import BaseModel, Field


class AgentToolCall(BaseModel):
    """Represents a tool call made by the agent."""

    tool_name: str = Field(..., description="Name of the tool to call")
    tool_input: dict[str, Any] = Field(..., description="Input parameters for the tool")


class AgentResponse(BaseModel):
    """Response from an agent."""

    status: str = Field(..., description="Status of the response (success, error, pending)")
    message: str = Field(..., description="Response message")
    data: Optional[dict[str, Any]] = Field(None, description="Response data")
    tool_calls: list[AgentToolCall] = Field(default_factory=list, description="Tool calls made")
    reasoning: Optional[str] = Field(None, description="Agent reasoning")


class RefereeLookupRequest(BaseModel):
    """Request to find suitable referees."""

    game_id: str = Field(..., description="Game ID")
    position: str = Field(..., description="Position needed (e.g., 'center', 'assistant')")
    date_time: str = Field(..., description="Game date and time")
    location: str = Field(..., description="Game location")
    experience_level: Optional[str] = Field(None, description="Minimum experience level")


class GameAssignmentRequest(BaseModel):
    """Request to assign referees to a game."""

    game_id: str = Field(..., description="Game ID")
    referee_ids: list[str] = Field(..., description="List of referee IDs to assign")
    positions: dict[str, str] = Field(..., description="Mapping of referee_id to position")


class AvailabilityCheckRequest(BaseModel):
    """Request to check referee availability."""

    referee_id: str = Field(..., description="Referee ID")
    start_time: str = Field(..., description="Start time of game")
    end_time: str = Field(..., description="End time of game")


class RatingRequest(BaseModel):
    """Request to rate a referee's performance."""

    referee_id: str = Field(..., description="Referee ID")
    rater_id: str = Field(..., description="User ID giving the rating")
    score: int = Field(..., ge=1, le=5, description="Rating score 1-5")
    notes: Optional[str] = Field(None, description="Optional notes about the rating")

"""Availability management agent - tracks and manages referee availability."""

from typing import Optional, Any, Dict
from sqlalchemy.orm import Session

from .base_agent import BaseAgent, BaseTool
from .prompts import (
    AVAILABILITY_AGENT_SYSTEM_PROMPT,
    AVAILABILITY_CHECK_USER_PROMPT_TEMPLATE,
)


class MarkAvailableTool(BaseTool):
    """Tool for marking referee as available."""

    def __init__(self):
        super().__init__(
            name="mark_available",
            description="Mark referee as available for a date or date range. Supports natural language dates like '1 pm on Feb 20', 'next Monday 2-4pm', 'Saturday', 'tomorrow', etc.",
        )

    async def execute(self, **kwargs) -> Dict[str, Any]:
        """Not used directly - handler registered in agent."""
        pass

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": {
                        "start_date": {
                            "type": "string",
                            "description": "Start date and time. Supports natural language: 'Feb 20 1pm', '1 pm on February 20', 'next Monday 2pm', 'tomorrow 8am', etc.",
                        },
                        "end_date": {
                            "type": "string",
                            "description": "End date and time (optional, defaults to same day at end of day if only start_date provided)",
                        },
                        "reason": {
                            "type": "string",
                            "description": "Optional reason for availability",
                        },
                    },
                    "required": ["start_date"],
                },
            },
        }


class MarkUnavailableTool(BaseTool):
    """Tool for marking referee as unavailable (blackout)."""

    def __init__(self):
        super().__init__(
            name="mark_unavailable",
            description="Mark referee as unavailable for a date or date range (blackout period). Supports natural language dates like 'Feb 20 1-3pm', 'next Monday', 'vacation Feb 20-25', etc.",
        )

    async def execute(self, **kwargs) -> Dict[str, Any]:
        """Not used directly - handler registered in agent."""
        pass

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": {
                        "start_date": {
                            "type": "string",
                            "description": "Start date and time. Supports natural language: 'Feb 20 1pm', '1 pm on February 20', 'next Monday 2pm', etc.",
                        },
                        "end_date": {
                            "type": "string",
                            "description": "End date and time (optional, defaults to same day at end of day)",
                        },
                        "reason": {
                            "type": "string",
                            "description": "Reason for unavailability (injury, vacation, etc.)",
                        },
                    },
                    "required": ["start_date"],
                },
            },
        }


class GetAvailabilityTool(BaseTool):
    """Tool for checking referee's availability schedule."""

    def __init__(self):
        super().__init__(
            name="get_my_availability",
            description="Get the referee's current availability schedule for the next 30 days",
        )

    async def execute(self, **kwargs) -> Dict[str, Any]:
        """Not used directly - handler registered in agent."""
        pass

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": {
                        "days_ahead": {
                            "type": "integer",
                            "description": "How many days ahead to check (default: 30)",
                        },
                    },
                },
            },
        }


class AvailabilityAgent(BaseAgent):
    """Agent for managing referee availability."""

    def __init__(self, db: Session = None, user_id: int = None, user_role: str = None):
        """Initialize availability agent."""
        super().__init__(
            name="AvailabilityAgent",
            system_prompt=AVAILABILITY_AGENT_SYSTEM_PROMPT,
            db=db,
            user_id=user_id,
            user_role=user_role,
        )
        
        # Add tool definitions so LLM knows about them
        self.add_tool(MarkAvailableTool())
        self.add_tool(MarkUnavailableTool())
        self.add_tool(GetAvailabilityTool())
        
        # Register tool handlers
        self._register_handlers()

    def _register_handlers(self) -> None:
        """Register tool handlers for availability management."""
        from .tools.availability_impl import (
            mark_available,
            mark_unavailable,
            get_my_availability,
        )
        
        self.register_tool_handler("mark_available", mark_available)
        self.register_tool_handler("mark_unavailable", mark_unavailable)
        self.register_tool_handler("get_my_availability", get_my_availability)

    async def check_availability(
        self,
        referee_name: str,
        referee_id: str,
        current_rating: float,
        experience_level: str,
        game_time: str,
        duration: int,
        location: str,
        known_commitments: Optional[list[str]] = None,
    ):
        """Check if a referee is available for a game.
        
        Args:
            referee_name: Referee's name
            referee_id: Referee ID
            current_rating: Referee's current rating
            experience_level: Referee's experience level
            game_time: Requested game time
            duration: Game duration in minutes
            location: Game location
            known_commitments: List of known commitments
            
        Returns:
            AgentResponse with availability status
        """
        commitments_str = "\n".join(known_commitments or ["None"])
        
        prompt = AVAILABILITY_CHECK_USER_PROMPT_TEMPLATE.format(
            referee_name=referee_name,
            current_rating=current_rating,
            experience_level=experience_level,
            game_time=game_time,
            duration=duration,
            location=location,
            known_commitments=commitments_str,
        )
        
        return await self.process(prompt)

    async def find_alternatives(
        self,
        original_referee_id: str,
        required_level: str,
        game_time: str,
        location: str,
        available_referees: list[dict],
    ):
        """Find alternative referees if original is unavailable.
        
        Args:
            original_referee_id: Original referee ID
            required_level: Required experience level
            game_time: Game time
            location: Game location
            available_referees: List of potential alternatives
            
        Returns:
            AgentResponse with alternative recommendations
        """
        referees_str = "\n".join(
            f"- {r['name']} (Level: {r['experience']}, Rating: {r['rating']}/5, Distance: {r.get('distance', 'Unknown')}km)"
            for r in available_referees
        )
        
        prompt = f"""
Original referee {original_referee_id} is unavailable.

Game Requirements:
- Time: {game_time}
- Location: {location}
- Required Level: {required_level}

Available Alternatives:
{referees_str}

Please recommend the best alternative referees in priority order.
Consider experience level, ratings, and travel distance.
"""
        
        return await self.process(prompt)

    async def optimize_schedule(
        self,
        referee_id: str,
        current_schedule: list[dict],
        new_request: dict,
    ):
        """Optimize referee's schedule with new request.
        
        Args:
            referee_id: Referee ID
            current_schedule: Current commitments
            new_request: New game request details
            
        Returns:
            AgentResponse with schedule optimization
        """
        schedule_str = "\n".join(
            f"- {s['game_id']}: {s['time']} at {s['location']}"
            for s in current_schedule
        )
        
        prompt = f"""
Referee: {referee_id}

Current Schedule:
{schedule_str}

New Request:
- Game: {new_request.get('game_id')}
- Time: {new_request.get('time')}
- Location: {new_request.get('location')}
- Duration: {new_request.get('duration')} minutes

Can this be accommodated? Consider travel time between games and fatigue.
Suggest schedule adjustments if needed.
"""
        
        return await self.process(prompt)

"""Referee matching agent - finds optimal referees for games."""

from typing import Optional
from .base_agent import BaseAgent
from .prompts import (
    REFEREE_MATCHING_SYSTEM_PROMPT,
    REFEREE_MATCHING_USER_PROMPT_TEMPLATE,
)


class RefereeMatchingAgent(BaseAgent):
    """Agent for matching referees to games."""

    def __init__(self):
        """Initialize referee matching agent."""
        super().__init__(
            name="RefereeMatchingAgent",
            system_prompt=REFEREE_MATCHING_SYSTEM_PROMPT,
        )

    async def find_referees(
        self,
        game_id: str,
        league: str,
        level: str,
        date_time: str,
        location: str,
        duration: int,
        positions: dict[str, str],
        experience_required: Optional[str] = None,
        geographic_radius: int = 50,
        max_travel_time: int = 60,
        special_requirements: Optional[str] = None,
    ):
        """Find suitable referees for a game.
        
        Args:
            game_id: Game ID
            league: League/sport type
            level: Game level/age group
            date_time: Game date and time
            location: Game location
            duration: Game duration in minutes
            positions: Dict of position -> requirements
            experience_required: Minimum experience level
            geographic_radius: Search radius in km
            max_travel_time: Max travel time in minutes
            special_requirements: Special constraints
            
        Returns:
            AgentResponse with referee recommendations
        """
        positions_str = "\n".join(
            f"- {pos}: {req}" for pos, req in positions.items()
        )
        
        prompt = REFEREE_MATCHING_USER_PROMPT_TEMPLATE.format(
            game_id=game_id,
            league=league,
            level=level,
            date_time=date_time,
            location=location,
            duration=duration,
            positions=positions_str,
            experience_required=experience_required or "Not specified",
            geographic_radius=geographic_radius,
            max_travel_time=max_travel_time,
            special_requirements=special_requirements or "None",
        )
        
        return await self.process(prompt)

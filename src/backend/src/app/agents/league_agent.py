"""League scheduling agent - handles game scheduling and resource allocation."""

from typing import Optional
from .base_agent import BaseAgent
from .prompts import (
    LEAGUE_SCHEDULING_SYSTEM_PROMPT,
    GAME_ASSIGNMENT_USER_PROMPT_TEMPLATE,
)


class LeagueSchedulingAgent(BaseAgent):
    """Agent for league game scheduling and referee allocation."""

    def __init__(self):
        """Initialize league scheduling agent."""
        super().__init__(
            name="LeagueSchedulingAgent",
            system_prompt=LEAGUE_SCHEDULING_SYSTEM_PROMPT,
        )

    async def schedule_games(
        self,
        league_id: str,
        games: list[dict],
        referees: list[dict],
        constraints: Optional[dict] = None,
    ):
        """Schedule games with optimal referee allocation.
        
        Args:
            league_id: League ID
            games: List of games to schedule
            referees: List of available referees
            constraints: Optional scheduling constraints
            
        Returns:
            AgentResponse with schedule recommendations
        """
        games_str = "\n".join(
            f"- {g.get('id')}: {g.get('team_a')} vs {g.get('team_b')} on {g.get('date_time')} at {g.get('location')}"
            for g in games
        )
        
        referees_str = "\n".join(
            f"- {r.get('name')} (Level: {r.get('experience')}, Rating: {r.get('rating')}/5)"
            for r in referees
        )
        
        prompt = f"""
League: {league_id}

Games to Schedule:
{games_str}

Available Referees:
{referees_str}

Constraints:
{constraints or 'Standard scheduling rules'}

Please create an optimal schedule that:
1. Assigns appropriate referees to each game
2. Respects referee availability
3. Balances workload fairly
4. Minimizes conflicts

Provide the schedule with reasoning for key decisions.
"""
        
        return await self.process(prompt)

    async def validate_schedule(
        self,
        game_id: str,
        proposed_assignments: dict[str, str],
        date_time: str,
        location: str,
    ):
        """Validate proposed referee assignments.
        
        Args:
            game_id: Game ID
            proposed_assignments: Dict of referee_id -> position
            date_time: Game date/time
            location: Game location
            
        Returns:
            AgentResponse with validation result
        """
        assignments_str = "\n".join(
            f"- {ref_id} -> {position}"
            for ref_id, position in proposed_assignments.items()
        )
        
        prompt = GAME_ASSIGNMENT_USER_PROMPT_TEMPLATE.format(
            game_id=game_id,
            date_time=date_time,
            location=location,
            proposed_assignments=assignments_str,
        )
        
        return await self.process(prompt)

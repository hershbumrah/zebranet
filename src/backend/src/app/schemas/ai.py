"""AI matching schemas."""

from typing import List, Optional

from pydantic import BaseModel

from app.schemas.referee import RefereeWithStats


class FindRefRequest(BaseModel):
    natural_language_query: str
    game_id: Optional[int] = None


class FindRefResult(BaseModel):
    suggested_ref_ids: List[int]
    explanation: str
    suggested_refs: Optional[List[RefereeWithStats]] = None

"""Game schemas."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, model_validator, computed_field


class GameBase(BaseModel):
    field_location_id: Optional[int] = None
    location: Optional[str] = None  # Accept location string as alternative
    scheduled_start: datetime
    age_group: Optional[str] = None
    gender_focus: Optional[str] = None
    competition_level: Optional[str] = None
    status: Optional[str] = None
    center_fee: Optional[float] = None
    ar_fee: Optional[float] = None


class GameCreate(GameBase):
    @model_validator(mode='after')
    def check_location_provided(self):
        if not self.field_location_id and not self.location:
            raise ValueError('Either field_location_id or location must be provided')
        return self


class GameUpdate(BaseModel):
    field_location_id: Optional[int] = None
    scheduled_start: Optional[datetime] = None
    age_group: Optional[str] = None
    gender_focus: Optional[str] = None
    competition_level: Optional[str] = None
    status: Optional[str] = None
    center_fee: Optional[float] = None
    ar_fee: Optional[float] = None


class GameResponse(BaseModel):
    id: int
    league_id: int
    field_location_id: int
    scheduled_start: datetime
    age_group: Optional[str] = None
    gender_focus: Optional[str] = None
    competition_level: Optional[str] = None
    status: Optional[str] = None
    center_fee: Optional[float] = None
    ar_fee: Optional[float] = None
    location: Optional[str] = None  # Will be populated from field_location
    assignments: Optional[List['AssignmentResponse']] = None  # Include assignments
    
    class Config:
        from_attributes = True


# Import at the end to avoid circular import
from app.schemas.assignment import AssignmentResponse
GameResponse.model_rebuild()

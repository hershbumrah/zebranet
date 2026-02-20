"""Referee-related business logic."""

from datetime import datetime
from typing import Dict, List, Optional, Tuple

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.models.assignment import Assignment
from app.models.note import RefNote
from app.models.rating import Rating
from app.models.referee import RefereeProfile
from app.models.user import User


def get_referee_stats(db: Session, ref_id: int) -> Dict[str, object]:
    games_reffed = (
        db.query(Assignment)
        .filter(Assignment.referee_id == ref_id, Assignment.status == "accepted")
        .count()
    )
    avg_rating = (
        db.query(func.avg(Rating.score))
        .filter(Rating.referee_id == ref_id)
        .scalar()
    )
    notes = (
        db.query(RefNote)
        .filter(RefNote.referee_id == ref_id)
        .order_by(RefNote.created_at.desc())
        .limit(5)
        .all()
    )
    return {
        "games_reffed": games_reffed,
        "average_rating": float(avg_rating) if avg_rating is not None else None,
        "recent_notes": notes,
    }


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    from math import asin, cos, radians, sin, sqrt

    r = 6371.0
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    c = 2 * asin(sqrt(a))
    return r * c


def search_candidate_refs(db: Session, constraints: Dict[str, object]) -> List[RefereeProfile]:
    min_rating = constraints.get("min_rating")
    max_distance_km = constraints.get("max_distance_km")
    location = constraints.get("location") or {}
    lat = location.get("lat")
    lon = location.get("lon")
    location_text = constraints.get("location_text")  # e.g., "New Brunswick"

    query = db.query(RefereeProfile)

    if min_rating is not None:
        query = query.join(Rating, Rating.referee_id == RefereeProfile.id).group_by(
            RefereeProfile.id
        ).having(func.avg(Rating.score) >= float(min_rating))

    refs = query.all()
    
    # If no location constraints, return all matching refs
    if lat is None or lon is None or max_distance_km is None:
        # But if there's a text location, try to match by home_location
        if location_text:
            location_lower = location_text.lower()
            return [ref for ref in refs if ref.home_location and location_lower in ref.home_location.lower()]
        return refs

    # Location-based filtering with coordinates
    filtered: List[RefereeProfile] = []
    for ref in refs:
        # Include refs with coordinates within distance
        if ref.latitude is not None and ref.longitude is not None:
            distance = _haversine_km(lat, lon, ref.latitude, ref.longitude)
            if distance <= float(max_distance_km):
                filtered.append(ref)
        # Also include refs without coordinates but with matching text location
        elif location_text and ref.home_location:
            if location_text.lower() in ref.home_location.lower():
                filtered.append(ref)
    
    return filtered


def search_refs_by_name_or_email(
    db: Session, query: str, limit: int = 10
) -> List[tuple[RefereeProfile, User]]:
    if not query:
        return []

    like = f"%{query.strip()}%"
    return (
        db.query(RefereeProfile, User)
        .join(User, User.id == RefereeProfile.user_id)
        .filter(or_(RefereeProfile.full_name.ilike(like), User.email.ilike(like)))
        .order_by(RefereeProfile.full_name.asc().nulls_last())
        .limit(limit)
        .all()
    )

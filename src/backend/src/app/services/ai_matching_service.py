"""AI matching logic for referee assignments."""

from typing import List

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.integrations.openai_client import parse_ref_request
from app.models.rating import Rating
from app.models.referee import RefereeProfile
from app.schemas.ai import FindRefRequest, FindRefResult
from app.services.referee_service import get_referee_stats, search_candidate_refs


def find_best_refs_from_nl(db: Session, req: FindRefRequest) -> FindRefResult:
    # Note: game_id is optional, we don't use it in basic constraint parsing yet
    constraints = parse_ref_request(req.natural_language_query, game_id=req.game_id)
    candidates = search_candidate_refs(db, constraints)

    if not candidates:
        # If no candidates found with constraints, try without constraints
        all_refs = db.query(RefereeProfile).all()
        if not all_refs:
            return FindRefResult(suggested_ref_ids=[], explanation="No referees found in the system.")
        candidates = all_refs

    rating_map = {
        ref_id: avg
        for ref_id, avg in (
            db.query(Rating.referee_id, func.avg(Rating.score))
            .group_by(Rating.referee_id)
            .all()
        )
    }

    def score(ref: RefereeProfile) -> float:
        avg_rating = rating_map.get(ref.id, 0) or 0
        return float(avg_rating)

    ranked = sorted(candidates, key=score, reverse=True)
    top_ids = [ref.id for ref in ranked[:5]]
    
    # Build full referee objects with stats
    from app.schemas.referee import RefereeWithStats
    suggested_refs = []
    for ref in ranked[:5]:
        stats = get_referee_stats(db, ref.id)
        ref_with_stats = RefereeWithStats(
            id=ref.id,
            full_name=ref.full_name or "",
            email="",  # We don't expose email in suggestions
            phone=None,  # Phone not in RefereeProfile model
            home_location=ref.home_location,
            latitude=ref.latitude,
            longitude=ref.longitude,
            certifications=ref.cert_level,  # Using cert_level as certifications
            games_reffed=stats["games_reffed"],
            average_rating=stats["average_rating"],
        )
        suggested_refs.append(ref_with_stats)
    
    explanation = "Ranked by average rating and constraints from the request."
    return FindRefResult(
        suggested_ref_ids=top_ids,
        explanation=explanation,
        suggested_refs=suggested_refs,
    )

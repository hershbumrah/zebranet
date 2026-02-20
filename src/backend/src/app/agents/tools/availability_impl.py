"""Real availability management tools with database integration."""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict
from sqlalchemy.orm import Session
import pytz

try:
    import dateparser
    HAS_DATEPARSER = True
except ImportError:
    HAS_DATEPARSER = False

from app.models.availability import AvailabilitySlot
from app.models.referee import RefereeProfile
from app.models.user import User


async def mark_available(
    db: Session,
    user_id: int,
    user_role: str,
    start_date: str,
    end_date: str = None,
    reason: str = None,
) -> Dict[str, Any]:
    """Mark referee as available for a date range.
    
    Args:
        db: Database session
        user_id: Referee user ID
        user_role: Should be 'referee'
        start_date: Start date (ISO format or natural language)
        end_date: End date (ISO format or natural language, defaults to same as start)
        reason: Optional reason for availability
        
    Returns:
        Success confirmation
    """
    if user_role != "referee":
        return {"success": False, "error": "Only referees can mark availability"}

    # Get referee profile
    ref_profile = db.query(RefereeProfile).filter(
        RefereeProfile.user_id == user_id
    ).first()
    
    if not ref_profile:
        return {"success": False, "error": "Referee profile not found"}

    try:
        # Parse dates (simple implementation - can be enhanced with NLP)
        start = _parse_date(start_date)
        end = _parse_date(end_date) if end_date else start
        
        # Only set end_time to end of day if end_date wasn't explicitly provided
        # This prevents overriding specific times
        if not end_date and end.date() == start.date():
            # No end_date provided and same day, so fill rest of day
            end = end.replace(hour=23, minute=59, second=59)
        
        # Ensure end_time is after start_time
        if end <= start:
            end = start + timedelta(hours=1)
        
        # Convert to UTC (naive datetimes are treated as local time)
        # Assume times are in UTC+0 for now, but store as timezone-aware
        start_utc = start.replace(tzinfo=timezone.utc)
        end_utc = end.replace(tzinfo=timezone.utc)

        # Create availability record
        availability = AvailabilitySlot(
            referee_id=ref_profile.id,
            start_time=start_utc,
            end_time=end_utc,
            is_available=True,
            notes=reason or f"Available from {start.date()} to {end.date()}",
        )
        
        db.add(availability)
        db.commit()

        # Format times in local timezone for display
        try:
            import tzlocal
            local_tz = tzlocal.get_localzone()
            start_local = start_utc.astimezone(local_tz)
            end_local = end_utc.astimezone(local_tz)
            time_format = "%I:%M %p"  # e.g., "01:00 PM"
            start_time_str = start_local.strftime(time_format)
            end_time_str = end_local.strftime(time_format)
            
            if start.date() == end.date():
                message = f"Marked available on {start_local.strftime('%A, %B %d')} from {start_time_str} to {end_time_str}"
            else:
                message = f"Marked available from {start_local.strftime('%B %d')} at {start_time_str} to {end_local.strftime('%B %d')} at {end_time_str}"
        except Exception:
            # Fallback if timezone conversion fails
            message = f"Marked available from {start.date()} to {end.date()}"

        return {
            "success": True,
            "message": message,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
        }
    except Exception as e:
        db.rollback()
        return {"success": False, "error": str(e)}


async def mark_unavailable(
    db: Session,
    user_id: int,
    user_role: str,
    start_date: str,
    end_date: str = None,
    reason: str = None,
) -> Dict[str, Any]:
    """Mark referee as unavailable for a date range (blackout).
    
    Args:
        db: Database session
        user_id: Referee user ID
        user_role: Should be 'referee'
        start_date: Start date (ISO format or natural language)
        end_date: End date
        reason: Reason for unavailability
        
    Returns:
        Success confirmation
    """
    if user_role != "referee":
        return {"success": False, "error": "Only referees can update availability"}

    # Get referee profile
    ref_profile = db.query(RefereeProfile).filter(
        RefereeProfile.user_id == user_id
    ).first()
    
    if not ref_profile:
        return {"success": False, "error": "Referee profile not found"}

    try:
        start = _parse_date(start_date)
        end = _parse_date(end_date) if end_date else start
        
        # Only set end_time to end of day if end_date wasn't explicitly provided
        if not end_date and end.date() == start.date():
            # No end_date provided and same day, so fill rest of day
            end = end.replace(hour=23, minute=59, second=59)
        
        # Ensure end_time is after start_time
        if end <= start:
            end = start + timedelta(hours=1)

        # Convert to UTC
        start_utc = start.replace(tzinfo=timezone.utc)
        end_utc = end.replace(tzinfo=timezone.utc)

        # Create unavailability record
        availability = AvailabilitySlot(
            referee_id=ref_profile.id,
            start_time=start_utc,
            end_time=end_utc,
            is_available=False,
            notes=reason or f"Unavailable from {start.date()} to {end.date()}",
        )
        
        db.add(availability)
        db.commit()

        # Format times in local timezone for display
        try:
            import tzlocal
            local_tz = tzlocal.get_localzone()
            start_local = start_utc.astimezone(local_tz)
            end_local = end_utc.astimezone(local_tz)
            time_format = "%I:%M %p"
            start_time_str = start_local.strftime(time_format)
            end_time_str = end_local.strftime(time_format)
            
            if start.date() == end.date():
                message = f"Marked unavailable on {start_local.strftime('%A, %B %d')} from {start_time_str} to {end_time_str}"
            else:
                message = f"Marked unavailable from {start_local.strftime('%B %d')} at {start_time_str} to {end_local.strftime('%B %d')} at {end_time_str}"
        except Exception:
            message = f"Marked unavailable from {start.date()} to {end.date()}"

        return {
            "success": True,
            "message": message,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
        }
    except Exception as e:
        db.rollback()
        return {"success": False, "error": str(e)}


async def get_my_availability(
    db: Session,
    user_id: int,
    user_role: str,
    days_ahead: int = 30,
) -> Dict[str, Any]:
    """Get referee's availability schedule.
    
    Args:
        db: Database session
        user_id: Referee user ID
        user_role: Should be 'referee'
        days_ahead: How many days to look ahead
        
    Returns:
        List of availability records
    """
    if user_role != "referee":
        return {"success": False, "error": "Only referees can view availability"}

    # Get referee profile
    ref_profile = db.query(RefereeProfile).filter(
        RefereeProfile.user_id == user_id
    ).first()
    
    if not ref_profile:
        return {"success": False, "error": "Referee profile not found"}

    try:
        # Get availability records for next N days
        now = datetime.now()
        future = now + timedelta(days=days_ahead)
        
        records = db.query(AvailabilitySlot).filter(
            AvailabilitySlot.referee_id == ref_profile.id,
            AvailabilitySlot.start_time >= now,
            AvailabilitySlot.start_time <= future,
        ).all()

        return {
            "success": True,
            "referee_id": ref_profile.id,
            "availability": [
                {
                    "start_date": r.start_time.isoformat(),
                    "end_date": r.end_time.isoformat(),
                    "is_available": r.is_available,
                    "notes": r.notes,
                }
                for r in records
            ],
            "total": len(records),
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


def _parse_date(date_str: str) -> datetime:
    """Parse a date string (ISO format or natural language).
    
    Supports:
    - ISO format: 2026-02-20, 2026-02-20T13:00:00
    - Natural language: "Feb 20", "February 20", "1 pm", "3 pm on feb 20", etc.
    - Time ranges: "1-3 pm on Feb 20" (only extracts first time)
    """
    if not date_str:
        return datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    
    # Try ISO format first
    try:
        parsed = datetime.fromisoformat(date_str)
        return parsed
    except (ValueError, TypeError):
        pass

    original_str = date_str
    
    # If contains time range like "1-3 pm", extract just the first time
    if "-" in date_str.lower():
        # Look for pattern like "1-3 pm" or "1pm-3pm"
        import re
        # Pattern: number followed by optional "am/pm", then dash, then another time spec
        match = re.search(r'(\d+(?:\s*(?:am|pm))?)\s*-\s*(\d+\s*(?:am|pm)?)', date_str.lower())
        if match:
            first_time = match.group(1)
            second_time = match.group(2)
            # Get the "am/pm" from the second time if it's there, otherwise try first
            meridiem_match = re.search(r'(am|pm)', second_time)
            if not meridiem_match:
                meridiem_match = re.search(r'(am|pm)', first_time)
            
            if meridiem_match:
                meridiem = meridiem_match.group(1)
                first_time_with_meridiem = f"{first_time.split()[0]} {meridiem}".strip()
            else:
                first_time_with_meridiem = first_time
            
            # Replace the range with just the first time
            date_str = date_str.replace(match.group(0), first_time_with_meridiem)

    # Try dateparser for natural language
    if HAS_DATEPARSER:
        try:
            # Parse as naive datetime (will be in system's local timezone)
            parsed = dateparser.parse(
                date_str,
                settings={
                    'PREFER_DATES_FROM': 'future',
                    'RETURN_AS_TIMEZONE_AWARE': False,
                }
            )
            if parsed:
                # Get system's local timezone and convert to UTC
                try:
                    import tzlocal
                    local_tz = tzlocal.get_localzone()
                    
                    # Handle both pytz and zoneinfo timezones
                    if hasattr(local_tz, 'localize'):
                        # pytz timezone
                        local_aware = local_tz.localize(parsed)
                    else:
                        # zoneinfo or other timezone
                        local_aware = parsed.replace(tzinfo=local_tz)
                    
                    # Convert to UTC
                    parsed_utc = local_aware.astimezone(pytz.UTC)
                    # Return naive UTC datetime for consistency
                    parsed_utc = parsed_utc.replace(tzinfo=None)
                    return parsed_utc
                except Exception as tz_e:
                    # Fallback: assume input is already UTC
                    return parsed
        except Exception as e:
            pass

    # Fallback: simple patterns
    date_str_lower = date_str.lower().strip()
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

    if date_str_lower == "today":
        return today
    elif date_str_lower == "tomorrow":
        return today + timedelta(days=1)
    elif "monday" in date_str_lower:
        days_until_monday = (7 - today.weekday()) % 7
        if days_until_monday == 0:
            days_until_monday = 7
        return today + timedelta(days=days_until_monday)
    elif "next monday" in date_str_lower or "next week" in date_str_lower:
        days_until_monday = (7 - today.weekday()) % 7
        if days_until_monday <= 0:
            days_until_monday = 7
        return today + timedelta(days=days_until_monday)
    elif "saturday" in date_str_lower:
        days_until_sat = (5 - today.weekday()) % 7
        if days_until_sat == 0:
            days_until_sat = 7
        return today + timedelta(days=days_until_sat)
    elif "sunday" in date_str_lower:
        days_until_sun = (6 - today.weekday()) % 7
        if days_until_sun == 0:
            days_until_sun = 7
        return today + timedelta(days=days_until_sun)

    # Default to today if unparseable
    return today

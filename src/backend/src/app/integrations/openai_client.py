"""OpenAI client helpers for parsing referee requests."""

from typing import Any, Dict, Optional

from openai import OpenAI

from app.agents import get_agent_config


def _client() -> OpenAI:
    """Get OpenAI client configured for LM Studio."""
    config = get_agent_config()
    return OpenAI(
        api_key=config.llm_api_key,
        base_url=config.llm_base_url,
    )


def parse_ref_request(user_query: str, game_id: Optional[int] = None) -> Dict[str, Any]:
    if not user_query:
        return {}

    client = _client()
    config = get_agent_config()
    system_prompt = (
        "You are an assistant that extracts structured referee assignment constraints. "
        "Return function call arguments only."
    )

    tool_schema = {
        "type": "function",
        "function": {
            "name": "ref_constraints",
            "description": "Extract constraints for referee search",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {
                        "type": "object",
                        "properties": {
                            "lat": {"type": "number"},
                            "lon": {"type": "number"},
                        },
                    },
                    "location_text": {
                        "type": "string",
                        "description": "Text description of location (e.g., 'New Brunswick', 'New Jersey')",
                    },
                    "kickoff": {"type": "string"},
                    "age_group": {"type": "string"},
                    "competition_level": {"type": "string"},
                    "role": {"type": "string"},
                    "max_distance_km": {"type": "number"},
                    "min_rating": {"type": "number"},
                },
            },
        },
    }

    response = client.chat.completions.create(
        model=config.llm_model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_query},
        ],
        tools=[tool_schema],
        tool_choice="auto",  # LM Studio only supports 'none', 'auto', or 'required'
    )

    tool_calls = response.choices[0].message.tool_calls
    if not tool_calls:
        return {}
    arguments = tool_calls[0].function.arguments
    if isinstance(arguments, str):
        import json

        try:
            return json.loads(arguments)
        except json.JSONDecodeError:
            return {}
    return arguments

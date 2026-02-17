"""Base agent class with LLM client integration."""

import json
import logging
from typing import Any, Optional, Callable, Dict
from abc import ABC, abstractmethod

from openai import OpenAI
from sqlalchemy.orm import Session

from .config import get_agent_config
from .models import AgentResponse, AgentToolCall

logger = logging.getLogger(__name__)


class BaseTool(ABC):
    """Base class for agent tools."""

    def __init__(self, name: str, description: str):
        """Initialize tool.
        
        Args:
            name: Tool name
            description: Tool description for LLM
        """
        self.name = name
        self.description = description

    @abstractmethod
    async def execute(self, **kwargs) -> dict[str, Any]:
        """Execute the tool.
        
        Args:
            **kwargs: Tool-specific parameters
            
        Returns:
            Tool execution result
        """
        pass

    def to_dict(self) -> dict[str, Any]:
        """Convert tool to OpenAI function schema."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": [],
                },
            },
        }


class BaseAgent(ABC):
    """Base agent class with LLM integration."""

    def __init__(
        self,
        name: str,
        system_prompt: str,
        tools: Optional[list[BaseTool]] = None,
        db: Optional[Session] = None,
        user_id: Optional[int] = None,
        user_role: Optional[str] = None,
    ):
        """Initialize agent.
        
        Args:
            name: Agent name
            system_prompt: System prompt for the agent
            tools: Optional list of tools the agent can use
            db: Optional database session for tool execution
            user_id: Optional user ID for tool context
            user_role: Optional user role for tool context
        """
        self.name = name
        self.system_prompt = system_prompt
        self.tools = tools or []
        self.config = get_agent_config()
        self.db = db
        self.user_id = user_id
        self.user_role = user_role
        
        # Initialize LM Studio client
        self.client = OpenAI(
            api_key=self.config.llm_api_key,
            base_url=self.config.llm_base_url,
        )
        
        self.conversation_history: list[dict[str, str]] = []
        self.tool_handlers: Dict[str, Callable] = {}

    def add_tool(self, tool: BaseTool) -> None:
        """Add a tool to the agent."""
        self.tools.append(tool)

    def register_tool_handler(self, tool_name: str, handler: Callable) -> None:
        """Register a handler for tool execution.
        
        Args:
            tool_name: Name of the tool
            handler: Async function to handle tool execution
        """
        self.tool_handlers[tool_name] = handler

    def _build_messages(self, user_message: str) -> list[dict[str, str]]:
        """Build messages for API call."""
        messages = [
            {"role": "system", "content": self.system_prompt},
            *self.conversation_history,
            {"role": "user", "content": user_message},
        ]
        return messages

    async def _execute_tool_call(self, tool_name: str, tool_input: dict) -> dict[str, Any]:
        """Execute a tool call.
        
        Args:
            tool_name: Name of tool to execute
            tool_input: Tool input arguments
            
        Returns:
            Tool execution result
        """
        if tool_name in self.tool_handlers:
            handler = self.tool_handlers[tool_name]
            try:
                result = await handler(
                    self.db,
                    self.user_id,
                    self.user_role,
                    **tool_input,
                )
                return result
            except Exception as e:
                logger.error(f"Tool {tool_name} failed: {str(e)}")
                return {"success": False, "error": str(e)}
        
        return {"success": False, "error": f"No handler for tool: {tool_name}"}

    async def process(self, user_message: str) -> AgentResponse:
        """Process a user message and return agent response.
        
        Args:
            user_message: User input message
            
        Returns:
            AgentResponse with result
        """
        try:
            messages = self._build_messages(user_message)
            
            # Prepare tool schemas for LLM Studio
            tools_schema = [tool.to_dict() for tool in self.tools] if self.tools else None
            
            # Call LM Studio LLM
            response = self.client.chat.completions.create(
                model=self.config.llm_model,
                messages=messages,
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens,
                top_p=self.config.top_p,
                tools=tools_schema,
                tool_choice="auto" if self.tools else None,
            )
            
            # Add user message and assistant response to history
            self.conversation_history.append({"role": "user", "content": user_message})
            
            # Extract response content
            assistant_message = response.choices[0].message
            self.conversation_history.append({
                "role": "assistant",
                "content": assistant_message.content or "",
            })
            
            # Parse tool calls if any and execute them
            tool_calls = []
            tool_results = {}
            
            if hasattr(assistant_message, "tool_calls") and assistant_message.tool_calls:
                for tool_call in assistant_message.tool_calls:
                    tool_name = tool_call.function.name
                    tool_input = json.loads(tool_call.function.arguments)
                    
                    # Execute the tool
                    result = await self._execute_tool_call(tool_name, tool_input)
                    tool_results[tool_name] = result
                    
                    tool_calls.append(
                        AgentToolCall(
                            tool_name=tool_name,
                            tool_input=tool_input,
                        )
                    )
                
                # Build response message from tool results
                response_message = assistant_message.content or ""
                if not response_message and tool_results:
                    # If LLM didn't provide text response, build one from tool results
                    for tool_name, result in tool_results.items():
                        if isinstance(result, dict) and result.get("success"):
                            response_message = result.get("message", f"{tool_name} completed successfully")
                        elif isinstance(result, dict) and not result.get("success"):
                            response_message = result.get("error", f"{tool_name} failed")
            else:
                response_message = assistant_message.content or "No response"
            
            return AgentResponse(
                status="success",
                message=response_message,
                data=tool_results if tool_results else None,
                tool_calls=tool_calls,
                reasoning=assistant_message.content,
            )
            
        except Exception as e:
            logger.error(f"Agent {self.name} error: {str(e)}")
            return AgentResponse(
                status="error",
                message=f"Agent processing failed: {str(e)}",
                data=None,
            )

    def reset_history(self) -> None:
        """Reset conversation history."""
        self.conversation_history = []

    def get_history(self) -> list[dict[str, str]]:
        """Get conversation history."""
        return self.conversation_history.copy()

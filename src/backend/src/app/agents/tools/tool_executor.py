"""Tool execution engine for agents."""

import logging
from typing import Any, Callable, Dict, Optional
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class ToolExecutor:
    """Manages tool execution with database context."""

    def __init__(self, db: Session, user_id: int, user_role: str):
        """Initialize tool executor.
        
        Args:
            db: Database session
            user_id: Current user ID
            user_role: User role (referee or league)
        """
        self.db = db
        self.user_id = user_id
        self.user_role = user_role
        self.tools: Dict[str, Callable] = {}

    def register_tool(self, name: str, func: Callable) -> None:
        """Register a tool.
        
        Args:
            name: Tool name
            func: Async callable that takes (db, user_id, user_role, **kwargs)
        """
        self.tools[name] = func

    async def execute(self, tool_name: str, **kwargs) -> Dict[str, Any]:
        """Execute a tool.
        
        Args:
            tool_name: Name of tool to execute
            **kwargs: Tool-specific arguments
            
        Returns:
            Tool execution result
        """
        if tool_name not in self.tools:
            return {
                "success": False,
                "error": f"Unknown tool: {tool_name}",
            }

        try:
            tool_func = self.tools[tool_name]
            result = await tool_func(
                self.db,
                self.user_id,
                self.user_role,
                **kwargs,
            )
            return result
        except Exception as e:
            logger.error(f"Tool execution failed: {tool_name}: {str(e)}")
            return {
                "success": False,
                "error": str(e),
            }

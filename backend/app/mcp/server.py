"""Official MCP SDK tool server exposing the 5 task-management tools.

Run as a short-lived subprocess over stdio (`python -m app.mcp.server`),
spawned once per chat turn by `app.agents.chat_agent.build_mcp_server`
(research.md R2) — never invoked directly by a client and never exposed on
a network port. See `app.mcp.tools` for the trust-boundary rule that keeps
every tool scoped to the authenticated user regardless of what the model
supplies as `user_id` (research.md R3, Constitution VI).
"""

from mcp.server.fastmcp import FastMCP

from app.mcp.tools import add_task, complete_task, delete_task, list_tasks, update_task

mcp = FastMCP(name="todo-task-tools")

mcp.tool(name="add_task", description="Create a new task.")(add_task)
mcp.tool(
    name="list_tasks", description="Retrieve tasks, optionally filtered by status."
)(list_tasks)
mcp.tool(name="complete_task", description="Mark a task as complete.")(complete_task)
mcp.tool(name="delete_task", description="Remove a task from the list.")(delete_task)
mcp.tool(
    name="update_task", description="Modify a task's title or description."
)(update_task)


if __name__ == "__main__":
    mcp.run()

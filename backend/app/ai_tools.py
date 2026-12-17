"""Explicit AI tool registry and authorization policy.

Only read-only bio drafting is enabled. Mutating tools remain disabled until a
reviewed agent runtime, confirmation UI, and action audit integration exist.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class AIToolDefinition:
    name: str
    description: str
    required_permission: str
    side_effects: bool
    requires_confirmation: bool
    enabled: bool


AI_TOOL_REGISTRY: dict[str, AIToolDefinition] = {
    "generate_bio_draft": AIToolDefinition(
        name="generate_bio_draft",
        description="Generate an editable creator bio draft from creator-provided details.",
        required_permission="creator:read",
        side_effects=False,
        requires_confirmation=False,
        enabled=True,
    ),
    "save_creator_profile": AIToolDefinition(
        name="save_creator_profile",
        description="Save profile changes after explicit creator review.",
        required_permission="creator:write",
        side_effects=True,
        requires_confirmation=True,
        enabled=False,
    ),
    "publish_creator_page": AIToolDefinition(
        name="publish_creator_page",
        description="Publish the creator page after explicit creator approval.",
        required_permission="creator:publish",
        side_effects=True,
        requires_confirmation=True,
        enabled=False,
    ),
    "delete_creator_account": AIToolDefinition(
        name="delete_creator_account",
        description="Delete a creator account and associated personal data.",
        required_permission="creator:delete",
        side_effects=True,
        requires_confirmation=True,
        enabled=False,
    ),
}


class ToolAuthorizationError(PermissionError):
    """Raised when a requested AI tool is unknown or outside its permission boundary."""


def authorize_ai_tool(
    tool_name: str,
    *,
    granted_permissions: set[str],
    user_confirmed: bool = False,
) -> AIToolDefinition:
    tool = AI_TOOL_REGISTRY.get(tool_name)
    if tool is None:
        raise ToolAuthorizationError("Unknown AI tool")
    if not tool.enabled:
        raise ToolAuthorizationError("AI tool is disabled")
    if tool.required_permission not in granted_permissions:
        raise ToolAuthorizationError("Permission denied for AI tool")
    if tool.side_effects and tool.requires_confirmation and not user_confirmed:
        raise ToolAuthorizationError("Explicit user confirmation is required")
    return tool


def list_enabled_ai_tools() -> list[AIToolDefinition]:
    """Return enabled tool definitions without exposing secrets or handlers."""
    return [tool for tool in AI_TOOL_REGISTRY.values() if tool.enabled]

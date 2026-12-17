import pytest

from app.ai_tools import (
    AI_TOOL_REGISTRY,
    ToolAuthorizationError,
    authorize_ai_tool,
    list_enabled_ai_tools,
)


def test_registry_allows_only_read_only_bio_drafting():
    tool = authorize_ai_tool(
        "generate_bio_draft",
        granted_permissions={"creator:read"},
    )
    assert tool.side_effects is False
    assert tool.enabled is True
    assert tool.requires_confirmation is False
    assert [item.name for item in list_enabled_ai_tools()] == ["generate_bio_draft"]


@pytest.mark.parametrize(
    "tool_name",
    ["save_creator_profile", "publish_creator_page", "delete_creator_account"],
)
def test_registry_blocks_mutating_tools_even_when_user_confirms(tool_name):
    tool = AI_TOOL_REGISTRY[tool_name]
    assert tool.side_effects is True
    assert tool.requires_confirmation is True
    with pytest.raises(ToolAuthorizationError, match="disabled"):
        authorize_ai_tool(
            tool_name,
            granted_permissions={tool.required_permission},
            user_confirmed=True,
        )


def test_registry_rejects_unknown_tools():
    with pytest.raises(ToolAuthorizationError, match="Unknown"):
        authorize_ai_tool("run_shell_command", granted_permissions={"creator:read"})


def test_registry_rejects_missing_permissions():
    with pytest.raises(ToolAuthorizationError, match="Permission denied"):
        authorize_ai_tool("generate_bio_draft", granted_permissions=set())

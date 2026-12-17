"""Tests for deterministic, environment-independent OpenAPI export."""

from scripts.openapi_contract import render_contract


def test_openapi_yaml_export_is_deterministic():
    assert render_contract() == render_contract()


def test_openapi_contract_does_not_embed_deployment_server_urls():
    rendered = render_contract()
    assert "servers:" not in rendered

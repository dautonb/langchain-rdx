from __future__ import annotations

import os
from typing import Any

import pytest
from langchain_core.tools import BaseTool
from langchain_tests.integration_tests import ToolsIntegrationTests

from langchain_rdx import get_rdx_tool


class TestCatalogToolIntegration(ToolsIntegrationTests):
    """list_rdx_catalog is free and never pays, so this runs without any credentials."""

    @property
    def tool_constructor(self) -> BaseTool:
        return get_rdx_tool("list_rdx_catalog")

    @property
    def tool_invoke_params_example(self) -> dict[str, Any]:
        return {}


@pytest.mark.skipif(not os.environ.get("RDX_API_KEY"), reason="needs RDX_API_KEY (spends about 0.001 USDC)")
def test_live_paid_call_with_api_key() -> None:
    out = get_rdx_tool("get_crypto_market_pulse").invoke({})
    assert "error" not in out, out

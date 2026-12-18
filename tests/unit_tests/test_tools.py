from __future__ import annotations

import asyncio
from decimal import Decimal
from typing import Any

import pytest
from langchain_core.tools import BaseTool
from langchain_tests.unit_tests import ToolsUnitTests
from rdx_data_mcp import server as rdx_server
from rdx_data_mcp.catalog import BY_NAME, TOOLS

from langchain_rdx import CATEGORIES, TOOL_NAMES, RdxToolkit, get_rdx_tool, load_rdx_tools


class TestFundingToolStandard(ToolsUnitTests):
    @property
    def tool_constructor(self) -> BaseTool:
        return get_rdx_tool("get_funding_rate_arbitrage")

    @property
    def tool_invoke_params_example(self) -> dict[str, Any]:
        return {"limit": 3, "venues": "binance,bybit", "watchlist": 0}


class TestCatalogToolStandard(ToolsUnitTests):
    @property
    def tool_constructor(self) -> BaseTool:
        return get_rdx_tool("list_rdx_catalog")


@pytest.fixture
def calls(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    """Capture paid requests instead of sending them."""
    seen: list[dict[str, Any]] = []

    async def fake_call(url: str, **kwargs: Any) -> dict[str, Any]:
        seen.append({"url": url, **kwargs})
        return {"status": "success", "echo": url}

    monkeypatch.setattr(rdx_server, "call_rdx_endpoint", fake_call)
    return seen


def test_every_catalog_tool_is_exposed() -> None:
    assert TOOL_NAMES[0] == "list_rdx_catalog"
    assert set(TOOL_NAMES[1:]) == {t.name for t in TOOLS}
    tools = RdxToolkit().get_tools()
    assert [t.name for t in tools] == list(TOOL_NAMES)
    for tool in tools:
        assert tool.description and tool.args_schema is not None
        if tool.name in BY_NAME:
            assert tool.metadata["price_usdc"] == format(BY_NAME[tool.name].price_usdc, "f")
            assert BY_NAME[tool.name].price_label() in tool.description  # agents see the price


def test_filters() -> None:
    cheap = load_rdx_tools(max_price_usdc="0.01", include_catalog=False)
    assert cheap and all(BY_NAME[t.name].price_usdc <= Decimal("0.01") for t in cheap)
    market = RdxToolkit(categories=[CATEGORIES[0]], include_catalog=False).get_tools()
    assert market and all(BY_NAME[t.name].category == CATEGORIES[0] for t in market)
    two = RdxToolkit(names=["get_funding_rate_arbitrage", "list_rdx_catalog"]).get_tools()
    assert [t.name for t in two] == ["get_funding_rate_arbitrage", "list_rdx_catalog"]
    with pytest.raises(ValueError):
        load_rdx_tools(["not_a_tool"])
    with pytest.raises(ValueError):
        load_rdx_tools(categories=["Gambling"])
    with pytest.raises(ValueError):
        get_rdx_tool("nope")


def test_api_key_param_sets_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("RDX_API_KEY", raising=False)
    RdxToolkit(api_key="rdx_live_test")
    import os

    assert os.environ["RDX_API_KEY"] == "rdx_live_test"
    assert rdx_server.payment_status()["api_key_configured"] is True


def test_sync_invoke_builds_the_request(calls: list[dict[str, Any]]) -> None:
    tool = get_rdx_tool("get_funding_rate_arbitrage")
    out = tool.invoke({"limit": 5, "coins": "btc,eth", "venues": "Binance,Bybit"})
    assert out["status"] == "success"
    assert calls[0]["url"] == "https://funding.rdxdata.xyz/v1/funding/arbitrage"
    assert calls[0]["params"] == {"limit": 5, "coins": "BTC,ETH", "venues": "binance,bybit"}
    assert calls[0]["price_usdc"] == BY_NAME["get_funding_rate_arbitrage"].price_usdc


def test_async_invoke(calls: list[dict[str, Any]]) -> None:
    tool = get_rdx_tool("get_crypto_market_pulse")
    out = asyncio.run(tool.ainvoke({}))
    assert out["echo"].startswith("https://pulse.rdxdata.xyz/")


def test_sync_invoke_inside_a_running_loop(calls: list[dict[str, Any]]) -> None:
    tool = get_rdx_tool("get_crypto_market_pulse")

    async def inside() -> Any:
        return tool.invoke({})  # e.g. a notebook cell calling the sync API

    assert asyncio.run(inside())["status"] == "success"


def test_bad_input_returns_an_error_without_paying(calls: list[dict[str, Any]]) -> None:
    out = get_rdx_tool("get_funding_rate_arbitrage").invoke({"venues": "binance"})
    assert out["error"] == "invalid_input" and not calls


def test_tool_call_gives_string_content(calls: list[dict[str, Any]]) -> None:
    msg = get_rdx_tool("get_crypto_market_pulse").invoke(
        {"name": "get_crypto_market_pulse", "args": {}, "id": "1", "type": "tool_call"}
    )
    assert isinstance(msg.content, str) and '"status"' in msg.content

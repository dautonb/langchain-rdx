"""RDX Data Network feeds as LangChain tools.

Every tool is the matching ``rdx-data-mcp`` tool wrapped in a ``StructuredTool``: same name, same arguments, same
input checks and the same payment handling. Payment is chosen per call, in this order:

1. ``RDX_API_KEY``: a prepaid RDX API key (``rdx_live_...``), sent as ``X-API-Key``; nothing is signed.
2. ``BUYER_PRIVATE_KEY``: a dedicated wallet holding USDC on Base, paying over x402 v2.
3. ``SKYFIRE_API_KEY``: a Skyfire buyer agent key.

``RDX_MAX_PAYMENT_USDC`` (default 0.25) caps what a single on-chain payment may cost. A tool never raises on a paid
endpoint's error: it returns a dict with ``error`` and ``message`` (for example ``payment_required`` with how to pay).
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import functools
import os
from collections.abc import Awaitable, Callable, Iterable
from decimal import Decimal
from typing import Any

from langchain_core.tools import BaseTool, StructuredTool
from rdx_data_mcp import server as _server
from rdx_data_mcp.catalog import BY_NAME, TOOLS

API_KEY_ENV = "RDX_API_KEY"
FREE_TOOL = "list_rdx_catalog"
TOOL_NAMES: tuple[str, ...] = (FREE_TOOL,) + tuple(t.name for t in TOOLS)
CATEGORIES: tuple[str, ...] = tuple(dict.fromkeys(t.category for t in TOOLS))


def _run_sync(coro_fn: Callable[..., Awaitable[Any]]) -> Callable[..., Any]:
    """Blocking twin of an async tool, safe to call from inside a running event loop (e.g. Jupyter)."""

    @functools.wraps(coro_fn)
    def run(*args: Any, **kwargs: Any) -> Any:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(coro_fn(*args, **kwargs))
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(asyncio.run, coro_fn(*args, **kwargs)).result()

    return run


def set_api_key(api_key: str) -> None:
    """Use a prepaid RDX API key for every RDX tool in this process (sets ``RDX_API_KEY``)."""
    key = (api_key or "").strip()
    if not key:
        raise ValueError("api_key is empty")
    os.environ[API_KEY_ENV] = key


def get_rdx_tool(name: str) -> BaseTool:
    """Return one RDX tool by name, e.g. ``get_rdx_tool("get_funding_rate_arbitrage")``."""
    if name not in TOOL_NAMES:
        raise ValueError(f"unknown RDX tool {name!r}; available: {', '.join(TOOL_NAMES)}")
    coro_fn = getattr(_server, name)
    description = (coro_fn.__doc__ or "").strip()
    if not description:
        raise RuntimeError(f"{name} has no description")
    tool = StructuredTool.from_function(
        func=_run_sync(coro_fn),
        coroutine=coro_fn,
        name=name,
        description=description,
    )
    spec = BY_NAME.get(name)
    tool.metadata = {
        "provider": "rdx-data-network",
        "price_usdc": format(spec.price_usdc, "f") if spec else "0",
        "category": spec.category if spec else "Discovery",
        "endpoint": spec.url if spec else None,
    }
    tool.tags = ["rdx", "paid" if spec else "free"]
    return tool


def load_rdx_tools(
    names: Iterable[str] | None = None,
    *,
    categories: Iterable[str] | None = None,
    max_price_usdc: str | float | Decimal | None = None,
    include_catalog: bool = True,
) -> list[BaseTool]:
    """Load RDX tools, optionally filtered by name, category or per-call price.

    Args:
        names: exact tool names to load (default: all).
        categories: keep tools in these categories (see ``CATEGORIES``).
        max_price_usdc: keep tools priced at or below this many USDC per call.
        include_catalog: also include the free ``list_rdx_catalog`` tool.
    """
    wanted = list(dict.fromkeys(names)) if names is not None else list(TOOL_NAMES)
    unknown = [n for n in wanted if n not in TOOL_NAMES]
    if unknown:
        raise ValueError(f"unknown RDX tool(s): {', '.join(unknown)}")
    cats = set(categories) if categories is not None else None
    if cats is not None and not cats <= set(CATEGORIES):
        raise ValueError(f"unknown category; use any of: {', '.join(CATEGORIES)}")
    cap = Decimal(str(max_price_usdc)) if max_price_usdc is not None else None
    tools: list[BaseTool] = []
    for name in wanted:
        spec = BY_NAME.get(name)
        if spec is None:  # the free catalog tool
            if include_catalog:
                tools.append(get_rdx_tool(name))
            continue
        if cats is not None and spec.category not in cats:
            continue
        if cap is not None and spec.price_usdc > cap:
            continue
        tools.append(get_rdx_tool(name))
    return tools

"""RdxToolkit: every RDX Data Network feed as LangChain tools."""

from __future__ import annotations

from decimal import Decimal
from typing import Optional

from langchain_core.tools import BaseTool, BaseToolkit
from pydantic import ConfigDict, SecretStr, model_validator

from .tools import load_rdx_tools, set_api_key


class RdxToolkit(BaseToolkit):
    """RDX Data Network toolkit: crypto market and trading alpha, Web3 security, web utilities, commodities and travel.

    Setup:
        Pay per call with one of (checked in this order):

        .. code-block:: bash

            export RDX_API_KEY="rdx_live_..."            # prepaid RDX API key
            export BUYER_PRIVATE_KEY="0x..."             # or: dedicated Base wallet with USDC (x402)
            export SKYFIRE_API_KEY="..."                 # or: Skyfire buyer agent key

    Instantiate:
        .. code-block:: python

            from langchain_rdx import RdxToolkit

            toolkit = RdxToolkit()  # all tools
            toolkit = RdxToolkit(categories=["Market & Trading Alpha"], max_price_usdc="0.01")

    Tools:
        .. code-block:: python

            tools = toolkit.get_tools()

    Use within an agent:
        .. code-block:: python

            from langchain.agents import create_agent

            agent = create_agent("anthropic:claude-sonnet-4-5", tools=toolkit.get_tools())
            agent.invoke({"messages": [{"role": "user", "content": "Best funding-rate trade on Binance vs Bybit now?"}]})
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    names: Optional[list[str]] = None
    """Exact tool names to include (default: all)."""
    categories: Optional[list[str]] = None
    """Keep only tools in these categories."""
    max_price_usdc: Optional[Decimal] = None
    """Keep only tools priced at or below this many USDC per call."""
    include_catalog: bool = True
    """Include the free list_rdx_catalog tool."""
    api_key: Optional[SecretStr] = None
    """Prepaid RDX API key. Sets RDX_API_KEY for this process; leave unset to use the environment."""

    @model_validator(mode="after")
    def _apply_key(self) -> "RdxToolkit":
        if self.api_key is not None:
            set_api_key(self.api_key.get_secret_value())
        return self

    def get_tools(self) -> list[BaseTool]:
        return load_rdx_tools(
            self.names,
            categories=self.categories,
            max_price_usdc=self.max_price_usdc,
            include_catalog=self.include_catalog,
        )

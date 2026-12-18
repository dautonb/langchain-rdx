"""LangChain integration for RDX Data Network (rdxdata.xyz): pay-per-call data feeds for AI agents."""

from importlib.metadata import PackageNotFoundError, version

from .toolkit import RdxToolkit
from .tools import CATEGORIES, TOOL_NAMES, get_rdx_tool, load_rdx_tools, set_api_key

try:
    __version__ = version("langchain-rdx")
except PackageNotFoundError:  # running from a source checkout
    __version__ = "0.1.0"

__all__ = [
    "CATEGORIES",
    "TOOL_NAMES",
    "RdxToolkit",
    "__version__",
    "get_rdx_tool",
    "load_rdx_tools",
    "set_api_key",
]

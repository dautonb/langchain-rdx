# langchain-rdx

LangChain tools for [RDX Data Network](https://rdxdata.xyz): 25 pay-per-call data feeds for AI agents covering crypto
market and trading alpha, Web3 security, web and document utilities, commodities and travel. Each call costs
$0.001-$0.05 USDC. There is no account or subscription.

The tools wrap the open-source [`rdx-data-mcp`](https://github.com/dautonb/rdx-data-mcp) server. They take the same
arguments, run the same input checks (a bad input is never charged) and use the same payment handling.

## Install

```bash
pip install -U langchain-rdx
```

## Credentials

Set one of these. They are checked in this order on every call:

| Variable | Pays with |
|---|---|
| `RDX_API_KEY` | A prepaid RDX API key (`rdx_live_...`), sent as `X-API-Key`. Nothing is signed. Request a key at [rdxdata.xyz](https://rdxdata.xyz) (inquiry form, path "Prepaid API key"). |
| `BUYER_PRIVATE_KEY` | A **dedicated** wallet holding USDC on Base mainnet, paying over x402 v2. Keep only small amounts in it. |
| `SKYFIRE_API_KEY` | A Skyfire buyer agent key. |

`RDX_MAX_PAYMENT_USDC` (default `0.25`) caps a single on-chain payment. `list_rdx_catalog` is free and needs no
credentials.

```python
import getpass, os

if not os.environ.get("RDX_API_KEY"):
    os.environ["RDX_API_KEY"] = getpass.getpass("RDX API key: ")
```

## Toolkit

```python
from langchain_rdx import RdxToolkit

toolkit = RdxToolkit()  # all 26 tools (25 paid + the free catalog)
tools = toolkit.get_tools()

# Or narrow it down:
toolkit = RdxToolkit(categories=["Market & Trading Alpha"], max_price_usdc="0.01")
toolkit = RdxToolkit(names=["get_funding_rate_arbitrage", "audit_smart_contract_security"])
```

You can also pass `api_key=...`. It sets `RDX_API_KEY` for the whole process.

## Single tool

```python
from langchain_rdx import get_rdx_tool

funding = get_rdx_tool("get_funding_rate_arbitrage")
funding.invoke({"limit": 5, "venues": "binance,bybit,hyperliquid"})
# -> {"status": "success", "summary": {...}, "opportunities": [...], "watchlist": {...}}

await funding.ainvoke({"coins": "BTC,ETH"})  # async works too
```

A tool returns the feed's JSON as a dict. On a problem it returns a dict with `error` and `message` and does not raise.
For example, `invalid_input` means you were not charged, and `payment_required` includes instructions on how to pay.

## Use within an agent

```python
from langchain.agents import create_agent
from langchain_rdx import RdxToolkit

agent = create_agent(
    "anthropic:claude-sonnet-4-5",
    tools=RdxToolkit(categories=["Market & Trading Alpha", "Web3 Security & Infrastructure"]).get_tools(),
)
agent.invoke({"messages": [{"role": "user", "content": "Best delta-neutral funding trade between Binance and Bybit right now?"}]})
```

Each tool's description states its price, so the model can weigh cost before calling it.

## Tools

**Market & Trading Alpha**

| Tool | Price (USDC) | What it returns |
|---|---|---|
| `get_crypto_market_pulse` | $0.001 | BTC, ETH and SOL prices, the Fear & Greed Index and BTC/ETH dominance. |
| `get_global_fx_and_macro_rates` | $0.005 | ECB and central-bank fiat exchange rates (USD base: EUR, GBP, JPY, CHF, CNY, CAD, AUD, VND, SGD, KRW, INR, THB, BRL, MXN) plus World Bank CPI inflation and GDP growth benchmarks for the USA, Eurozone, Japan and Vietnam. |
| `convert_fiat_currency_pair` | $0.005 | Exact cross-rate conversion of an amount between two fiat currencies (for example USD to VND). |
| `get_social_sentiment_velocity` | $0.03 | Narrative velocity across Hacker News, GitHub and crypto social. |
| `get_web3_grants_and_airdrop_alpha` | $0.03 | Tokenless high-TVL protocols (airdrop candidates) and open developer bounties. |
| `get_prediction_market_arbitrage` | $0.05 | Matched Polymarket vs Kalshi events with price spreads. |
| `get_rwa_premium_analytics` | $0.05 | NAV premium/discount and liquidity for tokenized real-world assets (Ondo, PAXG). |
| `get_dex_stablecoin_arbitrage` | $0.05 | Cross-chain USDC/USDT de-peg detection and DEX routes. |
| `get_funding_rate_arbitrage` | $0.05 | Ranked cross-venue perpetual funding-rate arbitrage for ~120 coins on Binance, Bybit, OKX, Bitget, Gate, Hyperliquid and dYdX: net of fees and adverse basis, history-checked signal, risk flags, contract symbol and next funding per leg, plus a weak-signal watchlist. |
| `get_expired_domains_alpha` | $0.02 | AI-scored high-value pending-delete (expiring) domains. |

**Web3 Security & Infrastructure**

| Tool | Price (USDC) | What it returns |
|---|---|---|
| `score_web3_wallet_intelligence` | $0.01 | Base/ETH balance, transaction history, Sybil risk and persona trust score for a wallet. |
| `get_cross_chain_gas_and_mev_oracle` | $0.01 | Gas prices and MEV risk for Base, Arbitrum, Optimism, Solana and Ethereum. |
| `audit_smart_contract_security` | $0.02 | Honeypot and rug-pull scanner for Base and Solana tokens; without an address it returns the trending audits. |
| `get_depin_gpu_compute_prices` | $0.02 | DePIN GPU compute prices (H100, A100, RTX 4090) across io.net, Akash and Render. |

**AI & Web Utilities**

| Tool | Price (USDC) | What it returns |
|---|---|---|
| `extract_clean_web_markdown` | $0.005 | Converts any public webpage into clean, LLM-ready Markdown. |
| `audit_package_dependency` | $0.005 | Checks a package for known CVEs via Google OSV.dev and reports the latest registry version. |
| `evaluate_math_or_quant_expression` | $0.002 | Deterministic SymPy/NumPy math coprocessor for exact and numeric expressions. |
| `calculate_quant_finance_model` | $0.002 | Quant finance calculators: Kelly Criterion, AMM slippage, compound APY, Black-Scholes and binomial options, impermanent loss, value at risk and NPV/IRR. |
| `verify_citation_or_url` | $0.01 | Anti-hallucination grounding: URL liveness plus Crossref/Wikipedia citation checks. |
| `check_product_price_and_stock` | $0.01 | Real-time price and stock/inventory from Schema.org and OpenGraph product data. |
| `get_llm_cost_routing_recommendations` | $0.01 | The cheapest high-performing LLM for each task type. |
| `audit_domain_trust_and_ssl` | $0.005 | Domain trust check: RDAP domain age, TLS/SSL certificate validity, SPF/DMARC records and URLhaus anti-phishing status. |
| `parse_remote_pdf_document` | $0.01 | Page-by-page text and metadata (title, author, page count, word count, estimated tokens) from any public PDF URL (15 MB limit). |

**Commodities & Travel**

| Tool | Price (USDC) | What it returns |
|---|---|---|
| `get_global_coffee_commodities` | $0.01 | Arabica and Robusta prices plus Vietnam farmgate prices (VND/kg). |
| `get_travel_flash_deals` | $0.05 | Flight error fares and hotel flash discounts. |

`list_rdx_catalog` (free) returns every tool with its endpoint, price and freshness, and shows which payment method is
configured.

## Development

```bash
pip install -e ".[test]"
pytest tests/unit_tests          # offline
pytest tests/integration_tests   # free catalog tool; the paid check runs only with RDX_API_KEY set
```

## License

MIT

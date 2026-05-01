"""
bot/orders.py
Business-logic layer: translates validated inputs into Binance API calls
and formats the responses for human display.
"""

from __future__ import annotations
import logging
from decimal import Decimal
from bot.client import BinanceClient, BinanceClientError
from bot.validators import validate_all

logger = logging.getLogger("trading_bot.orders")


def _build_order_params(validated: dict) -> dict:
    """Convert validated dict → Binance API keyword args."""
    params: dict = {
        "symbol":   validated["symbol"],
        "side":     validated["side"],
        "type":     validated["order_type"],
        "quantity": str(validated["quantity"]),
    }

    ot = validated["order_type"]

    if ot == "LIMIT":
        params["price"]       = str(validated["price"])
        params["timeInForce"] = "GTC"          # Good-Till-Cancelled

    elif ot == "STOP_MARKET":
        params["stopPrice"] = str(validated["stop_price"])

    return params


def _format_response(data: dict) -> str:
    """Pretty-format the Binance order response for CLI output."""
    lines = [
        "",
        "┌─────────────────────────────────────────┐",
        "│           ORDER RESPONSE                │",
        "├─────────────────────────────────────────┤",
        f"│  Order ID   : {str(data.get('orderId', 'N/A')):<27}│",
        f"│  Symbol     : {str(data.get('symbol', '')):<27}│",
        f"│  Side       : {str(data.get('side', '')):<27}│",
        f"│  Type       : {str(data.get('type', '')):<27}│",
        f"│  Status     : {str(data.get('status', '')):<27}│",
        f"│  Orig Qty   : {str(data.get('origQty', '')):<27}│",
        f"│  Exec Qty   : {str(data.get('executedQty', '')):<27}│",
        f"│  Avg Price  : {str(data.get('avgPrice', 'N/A')):<27}│",
        f"│  Price      : {str(data.get('price', 'N/A')):<27}│",
        "└─────────────────────────────────────────┘",
    ]
    return "\n".join(lines)


def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: str | float | None = None,
    stop_price: str | float | None = None,
) -> dict:
    """
    Validate inputs, place the order, log everything, return the response dict.
    Raises ValueError on bad input, BinanceClientError on API failures.
    """
    # ── 1. Validate ────────────────────────────────────────────────────
    logger.info(
        "Validating order: symbol=%s side=%s type=%s qty=%s price=%s",
        symbol, side, order_type, quantity, price,
    )
    validated = validate_all(symbol, side, order_type, quantity, price, stop_price)

    # ── 2. Summary echo ────────────────────────────────────────────────
    summary_lines = [
        "",
        "╔═══════════════════════════════════════════╗",
        "║           ORDER REQUEST SUMMARY           ║",
        "╠═══════════════════════════════════════════╣",
        f"║  Symbol     : {validated['symbol']:<28}║",
        f"║  Side       : {validated['side']:<28}║",
        f"║  Type       : {validated['order_type']:<28}║",
        f"║  Quantity   : {str(validated['quantity']):<28}║",
    ]
    if validated["price"] is not None:
        summary_lines.append(f"║  Price      : {str(validated['price']):<28}║")
    if validated["stop_price"] is not None:
        summary_lines.append(f"║  Stop Price : {str(validated['stop_price']):<28}║")
    summary_lines.append("╚═══════════════════════════════════════════╝")

    print("\n".join(summary_lines))

    # ── 3. Build & send ────────────────────────────────────────────────
    params = _build_order_params(validated)

    try:
        data = client.place_order(**params)
    except BinanceClientError as exc:
        logger.error("Order failed: %s", exc)
        print(f"\n✗  Order FAILED — {exc}\n")
        raise

    # ── 4. Display & return ────────────────────────────────────────────
    print(_format_response(data))
    print("\n✓  Order placed SUCCESSFULLY!\n")
    return data
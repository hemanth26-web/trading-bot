"""
bot/cli.py
Command-line interface for the Binance Futures Testnet trading bot.

Sub-commands
────────────
  place   — place a MARKET, LIMIT, or STOP_MARKET order
  orders  — list open orders for a symbol
  cancel  — cancel an order by ID
  price   — fetch the current mark price of a symbol
"""

from __future__ import annotations
import argparse
import logging
import os
import sys

from bot.client   import BinanceClient, BinanceClientError
from bot.orders   import place_order
from bot.logging_config import setup_logging

logger = logging.getLogger("trading_bot.cli")


# ──────────────────────────────────────────────────────────────────────
#  Credential loading
# ──────────────────────────────────────────────────────────────────────

def _get_credentials() -> tuple[str, str]:
    key    = os.getenv("BINANCE_API_KEY", "").strip()
    secret = os.getenv("BINANCE_API_SECRET", "").strip()
    if not key or not secret:
        print(
            "\n✗  Missing credentials.\n"
            "   Set BINANCE_API_KEY and BINANCE_API_SECRET as environment variables.\n"
            "   Example:\n"
            "     export BINANCE_API_KEY='your_key'\n"
            "     export BINANCE_API_SECRET='your_secret'\n"
        )
        sys.exit(1)
    return key, secret


# ──────────────────────────────────────────────────────────────────────
#  Sub-command handlers
# ──────────────────────────────────────────────────────────────────────

def cmd_place(args: argparse.Namespace, client: BinanceClient) -> None:
    try:
        place_order(
            client      = client,
            symbol      = args.symbol,
            side        = args.side,
            order_type  = args.type,
            quantity    = args.quantity,
            price       = args.price,
            stop_price  = args.stop_price,
        )
    except ValueError as exc:
        logger.error("Validation error: %s", exc)
        print(f"\n✗  Validation error: {exc}\n")
        sys.exit(2)
    except BinanceClientError as exc:
        sys.exit(3)
    except Exception as exc:
        logger.exception("Unexpected error during order placement")
        print(f"\n✗  Unexpected error: {exc}\n")
        sys.exit(4)


def cmd_orders(args: argparse.Namespace, client: BinanceClient) -> None:
    try:
        open_orders = client.get_open_orders(symbol=args.symbol)
        if not open_orders:
            print(f"\n  No open orders for {args.symbol or 'all symbols'}.\n")
            return
        print(f"\n  Open orders ({len(open_orders)}):")
        for o in open_orders:
            print(
                f"  • {o['orderId']:>12}  {o['symbol']:<10}  "
                f"{o['side']:<4}  {o['type']:<12}  "
                f"qty={o['origQty']}  price={o['price']}  status={o['status']}"
            )
        print()
    except BinanceClientError as exc:
        logger.error("Failed to fetch open orders: %s", exc)
        print(f"\n✗  {exc}\n")
        sys.exit(3)


def cmd_cancel(args: argparse.Namespace, client: BinanceClient) -> None:
    try:
        result = client.cancel_order(symbol=args.symbol, order_id=args.order_id)
        print(f"\n✓  Order {result.get('orderId')} cancelled — status: {result.get('status')}\n")
    except BinanceClientError as exc:
        logger.error("Cancel failed: %s", exc)
        print(f"\n✗  {exc}\n")
        sys.exit(3)


def cmd_price(args: argparse.Namespace, client: BinanceClient) -> None:
    try:
        price = client.get_symbol_price(args.symbol)
        print(f"\n  Mark price for {args.symbol.upper()}: {price:,.4f} USDT\n")
    except BinanceClientError as exc:
        logger.error("Price fetch failed: %s", exc)
        print(f"\n✗  {exc}\n")
        sys.exit(3)


# ──────────────────────────────────────────────────────────────────────
#  Argument parser
# ──────────────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog        = "trading-bot",
        description = "Binance Futures Testnet Trading Bot",
        formatter_class = argparse.RawDescriptionHelpFormatter,
        epilog = """
Examples:
  # Market BUY 0.01 BTC
  python -m bot.cli place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

  # Limit SELL 0.01 BTC at $95,000
  python -m bot.cli place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 95000

  # Stop-Market SELL 0.01 BTC trigger $90,000
  python -m bot.cli place --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.01 --stop-price 90000

  # List open orders
  python -m bot.cli orders --symbol BTCUSDT

  # Cancel an order
  python -m bot.cli cancel --symbol BTCUSDT --order-id 123456789

  # Get mark price
  python -m bot.cli price --symbol BTCUSDT
""",
    )

    parser.add_argument("--verbose", "-v", action="store_true",
                        help="Enable DEBUG-level console output")

    sub = parser.add_subparsers(dest="command", required=True)

    # ── place ──────────────────────────────────────────────────────────
    p_place = sub.add_parser("place", help="Place a new order")
    p_place.add_argument("--symbol",     required=True, help="Trading pair, e.g. BTCUSDT")
    p_place.add_argument("--side",       required=True, choices=["BUY", "SELL"],
                         help="Order direction")
    p_place.add_argument("--type",       required=True,
                         choices=["MARKET", "LIMIT", "STOP_MARKET"],
                         help="Order type")
    p_place.add_argument("--quantity",   required=True, type=float, help="Order quantity")
    p_place.add_argument("--price",      type=float, default=None,
                         help="Limit price (required for LIMIT orders)")
    p_place.add_argument("--stop-price", dest="stop_price", type=float, default=None,
                         help="Stop trigger price (required for STOP_MARKET orders)")

    # ── orders ────────────────────────────────────────────────────────
    p_orders = sub.add_parser("orders", help="List open orders")
    p_orders.add_argument("--symbol", default=None, help="Filter by symbol (optional)")

    # ── cancel ────────────────────────────────────────────────────────
    p_cancel = sub.add_parser("cancel", help="Cancel an open order")
    p_cancel.add_argument("--symbol",   required=True)
    p_cancel.add_argument("--order-id", dest="order_id", required=True, type=int)

    # ── price ─────────────────────────────────────────────────────────
    p_price = sub.add_parser("price", help="Get current mark price of a symbol")
    p_price.add_argument("--symbol", required=True)

    return parser


# ──────────────────────────────────────────────────────────────────────
#  Entry point
# ──────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = build_parser()
    args   = parser.parse_args()

    setup_logging(verbose=args.verbose)
    logger.debug("CLI args: %s", vars(args))

    key, secret = _get_credentials()
    client = BinanceClient(api_key=key, api_secret=secret)

    dispatch = {
        "place":  cmd_place,
        "orders": cmd_orders,
        "cancel": cmd_cancel,
        "price":  cmd_price,
    }
    dispatch[args.command](args, client)


if __name__ == "__main__":
    main()
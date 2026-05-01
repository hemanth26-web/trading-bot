"""
bot/client.py
Low-level Binance Futures Testnet REST client.
Handles request signing, sending, and raw error propagation.
"""

import time
import hmac
import hashlib
import logging
import requests
from urllib.parse import urlencode

logger = logging.getLogger("trading_bot.client")

TESTNET_BASE_URL = "https://testnet.binancefuture.com"


class BinanceClientError(Exception):
    """Raised when Binance returns a non-2xx or error-code response."""
    def __init__(self, message: str, code: int | None = None):
        super().__init__(message)
        self.code = code


class BinanceClient:
    """
    Thin wrapper around the Binance Futures Testnet REST API.
    Responsible ONLY for signing, sending requests, and surfacing errors.
    """

    def __init__(self, api_key: str, api_secret: str, base_url: str = TESTNET_BASE_URL):
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({
            "X-MBX-APIKEY": self.api_key,
            "Content-Type": "application/x-www-form-urlencoded",
        })

    # ------------------------------------------------------------------ #
    #  Private helpers                                                     #
    # ------------------------------------------------------------------ #

    def _timestamp(self) -> int:
        return int(time.time() * 1000)

    def _sign(self, params: dict) -> dict:
        query = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _handle_response(self, response: requests.Response) -> dict:
        logger.debug("HTTP %s  ←  %s", response.status_code, response.url)
        try:
            data = response.json()
        except ValueError:
            response.raise_for_status()
            return {}

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            code = data.get("code")
            msg  = data.get("msg", "Unknown Binance error")
            logger.error("Binance API error  code=%s  msg=%s", code, msg)
            raise BinanceClientError(f"Binance error {code}: {msg}", code=code)

        response.raise_for_status()
        return data

    # ------------------------------------------------------------------ #
    #  Public API methods                                                  #
    # ------------------------------------------------------------------ #

    def get_exchange_info(self) -> dict:
        """Fetch symbol rules (tick size, min qty, etc.)."""
        url = f"{self.base_url}/fapi/v1/exchangeInfo"
        logger.info("GET exchangeInfo")
        resp = self.session.get(url, timeout=10)
        return self._handle_response(resp)

    def get_symbol_price(self, symbol: str) -> float:
        """Return the latest mark price for *symbol*."""
        url = f"{self.base_url}/fapi/v1/premiumIndex"
        params = {"symbol": symbol.upper()}
        logger.info("GET markPrice  symbol=%s", symbol)
        resp = self.session.get(url, params=params, timeout=10)
        data = self._handle_response(resp)
        return float(data["markPrice"])

    def place_order(self, **kwargs) -> dict:
        """
        POST /fapi/v1/order
        Accepts the same keyword args as the Binance API (symbol, side,
        type, quantity, price, timeInForce, …).
        """
        url = f"{self.base_url}/fapi/v1/order"
        params = {k.upper() if k not in ("recvWindow",) else k: v
                  for k, v in kwargs.items()}
        params["timestamp"] = self._timestamp()
        params["recvWindow"] = 5000
        params = self._sign(params)

        # Log request (mask nothing — testnet only)
        logger.info("POST /fapi/v1/order  payload=%s", {k: v for k, v in params.items() if k != "signature"})

        resp = self.session.post(url, data=params, timeout=10)
        data = self._handle_response(resp)
        logger.info("Order response: %s", data)
        return data

    def get_open_orders(self, symbol: str | None = None) -> list:
        """Fetch open orders, optionally filtered by symbol."""
        url = f"{self.base_url}/fapi/v1/openOrders"
        params: dict = {"timestamp": self._timestamp(), "recvWindow": 5000}
        if symbol:
            params["symbol"] = symbol.upper()
        params = self._sign(params)
        logger.info("GET openOrders  symbol=%s", symbol)
        resp = self.session.get(url, params=params, timeout=10)
        return self._handle_response(resp)

    def cancel_order(self, symbol: str, order_id: int) -> dict:
        """Cancel a specific order by orderId."""
        url = f"{self.base_url}/fapi/v1/order"
        params = {
            "symbol": symbol.upper(),
            "orderId": order_id,
            "timestamp": self._timestamp(),
            "recvWindow": 5000,
        }
        params = self._sign(params)
        logger.info("DELETE /fapi/v1/order  symbol=%s  orderId=%s", symbol, order_id)
        resp = self.session.delete(url, params=params, timeout=10)
        return self._handle_response(resp)
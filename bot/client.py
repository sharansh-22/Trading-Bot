import time
import hmac
import hashlib
import urllib.parse
from typing import Dict, Any, Optional, List
import requests

from .config import Config
from .exceptions import BinanceAPIError, ConfigurationError
from .logging_config import logger

class BinanceFuturesClient:
    """
    Binance USDT-M Futures Client wrapper.
    Supports authenticated REST endpoints for placement of Market, Limit, and Stop orders.
    """

    def __init__(self, api_key: Optional[str] = None, api_secret: Optional[str] = None, use_testnet: Optional[bool] = None):
        self.api_key = api_key or Config.BINANCE_API_KEY
        self.api_secret = api_secret or Config.BINANCE_API_SECRET
        self.use_testnet = Config.USE_TESTNET if use_testnet is None else use_testnet
        self.base_url = Config.BASE_URL_TESTNET if self.use_testnet else Config.BASE_URL_MAINNET
        
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/x-www-form-urlencoded",
            "X-MBX-APIKEY": self.api_key
        })

    def _generate_signature(self, params: Dict[str, Any]) -> str:
        if not self.api_secret:
            raise ConfigurationError("BINANCE_API_SECRET is required to sign authenticated requests.")
        query_string = urllib.parse.urlencode(params)
        return hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()

    def _request(self, method: str, endpoint: str, signed: bool = False, params: Optional[Dict[str, Any]] = None) -> Any:
        url = f"{self.base_url}{endpoint}"
        params = params or {}

        if signed:
            params["timestamp"] = int(time.time() * 1000)
            params["signature"] = self._generate_signature(params)

        try:
            logger.debug(f"Sending {method} request to {url} with params: {params}")
            if method.upper() == "GET":
                response = self.session.get(url, params=params, timeout=10)
            elif method.upper() == "POST":
                response = self.session.post(url, data=params, timeout=10)
            elif method.upper() == "DELETE":
                response = self.session.delete(url, params=params, timeout=10)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

            data = response.json()
            if response.status_code >= 400 or (isinstance(data, dict) and "code" in data and data["code"] != 200):
                code = data.get("code", response.status_code)
                msg = data.get("msg", response.text)
                raise BinanceAPIError(code, msg)

            return data
        except requests.RequestException as e:
            logger.error(f"HTTP Request failed: {e}")
            raise BinanceAPIError(-1, f"Network/HTTP error: {str(e)}")

    def get_ping(self) -> bool:
        """Test connectivity to Binance Futures API."""
        res = self._request("GET", "/fapi/v1/ping")
        return res == {}

    def get_ticker_price(self, symbol: str) -> float:
        """Fetch current mark price / ticker price for a symbol."""
        data = self._request("GET", "/fapi/v1/ticker/price", params={"symbol": symbol.upper()})
        return float(data.get("price", 0.0))

    def set_leverage(self, symbol: str, leverage: int) -> Dict[str, Any]:
        """Change user's leverage for a specific symbol."""
        return self._request("POST", "/fapi/v1/leverage", signed=True, params={
            "symbol": symbol.upper(),
            "leverage": leverage
        })

    def get_account_balance(self) -> List[Dict[str, Any]]:
        """Fetch account futures balance."""
        return self._request("GET", "/fapi/v2/balance", signed=True)

    def place_order(self, order_params: Dict[str, Any]) -> Dict[str, Any]:
        """Send order request to Binance Futures."""
        return self._request("POST", "/fapi/v1/order", signed=True, params=order_params)

    def cancel_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Cancel an open order."""
        return self._request("DELETE", "/fapi/v1/order", signed=True, params={
            "symbol": symbol.upper(),
            "orderId": order_id
        })

    def get_open_orders(self, symbol: Optional[str] = None) -> List[Dict[str, Any]]:
        """Fetch all open orders."""
        params = {}
        if symbol:
            params["symbol"] = symbol.upper()
        return self._request("GET", "/fapi/v1/openOrders", signed=True, params=params)

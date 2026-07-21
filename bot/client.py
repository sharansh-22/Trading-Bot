import time
import hmac
import hashlib
import urllib.parse
from typing import Dict, Any, Optional, List
import requests

from .config import Config, mask_secret
from .exceptions import BinanceAPIError, ConfigurationError, ValidationError
from .logging_config import logger

class BinanceFuturesClient:
    """
    Binance USDT-M Futures Client wrapper.
    Implements network resilience, exchange rules caching, and API authentication validation.
    """

    def __init__(self, api_key: Optional[str] = None, api_secret: Optional[str] = None, use_testnet: Optional[bool] = None, base_url: Optional[str] = None):
        self.api_key = (api_key or Config.BINANCE_API_KEY).strip()
        self.api_secret = (api_secret or Config.BINANCE_API_SECRET).strip()
        self.use_testnet = Config.USE_TESTNET if use_testnet is None else use_testnet
        if base_url and base_url.strip():
            self.base_url = base_url.strip().rstrip('/')
        else:
            self.base_url = Config.BASE_URL_TESTNET if self.use_testnet else Config.BASE_URL_MAINNET
        
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/x-www-form-urlencoded",
            "X-MBX-APIKEY": self.api_key
        })
        self._exchange_info_cache: Optional[Dict[str, Any]] = None

    def _generate_signature(self, params: Dict[str, Any]) -> str:
        if not self.api_secret:
            raise ConfigurationError("Missing BINANCE_API_SECRET in .env")
        str_params = {k: str(v) for k, v in params.items()}
        query_string = urllib.parse.urlencode(str_params)
        return hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()

    def _request(self, method: str, endpoint: str, signed: bool = False, params: Optional[Dict[str, Any]] = None) -> Any:
        url = f"{self.base_url}{endpoint}"
        params = params or {}

        if signed:
            if not self.api_key or not self.api_secret:
                raise ConfigurationError("Missing BINANCE_API_KEY or BINANCE_API_SECRET in .env")
            params["timestamp"] = str(int(time.time() * 1000))
            params["signature"] = self._generate_signature(params)

        str_params = {k: str(v) for k, v in params.items()}

        try:
            # Mask sensitive params for debug logs
            log_params = {k: (mask_secret(v) if k in ("signature", "timestamp") else v) for k, v in str_params.items()}
            logger.debug(f"Sending {method} request to {url} with params: {log_params}")

            if method.upper() == "GET":
                response = self.session.get(url, params=str_params, timeout=10)
            elif method.upper() == "POST":
                response = self.session.post(url, data=str_params, timeout=10)
            elif method.upper() == "DELETE":
                response = self.session.delete(url, params=str_params, timeout=10)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

            # Rule 15: Handle 500 / HTTP errors cleanly
            if response.status_code >= 500:
                raise BinanceAPIError(response.status_code, "Binance API unavailable.")

            try:
                data = response.json()
            except ValueError:
                raise BinanceAPIError(response.status_code, f"Unexpected non-JSON API response: {response.text}")

            if isinstance(data, dict) and "code" in data and data["code"] != 200:
                code = data.get("code", response.status_code)
                msg = data.get("msg", response.text)
                
                # Rule 12: API Authentication failure
                if code in (-2014, -2015, 401):
                    raise BinanceAPIError(code, "Authentication Failed.\n\nCheck your API credentials.")
                # Rule 18: Handle Insufficient Margin / Order Rejection
                if code == -2019:
                    raise BinanceAPIError(code, "Order rejected.\n\nReason:\nInsufficient Margin.")
                
                raise BinanceAPIError(code, msg)

            return data

        except (requests.Timeout, requests.ConnectionError) as e:
            # Rule 14: Internet Connection / Timeout validation
            net_name = "Binance Testnet" if self.use_testnet else "Binance Mainnet"
            logger.error(f"Network Error connecting to {net_name}: {e}")
            raise BinanceAPIError(-1, f"Network Error.\n\nUnable to connect to {net_name}.")
        except requests.RequestException as e:
            logger.error(f"HTTP Request failed: {e}")
            raise BinanceAPIError(-1, f"Network/HTTP error: {str(e)}")

    def check_connection_and_auth(self) -> str:
        """
        Rules 12, 13, 14: Test ping, auth, and futures permissions.
        """
        # 1. Connectivity Check
        try:
            self._request("GET", "/fapi/v1/ping")
        except Exception as e:
            net_name = "Binance Testnet" if self.use_testnet else "Binance Mainnet"
            raise BinanceAPIError(-1, f"Network Error.\n\nUnable to connect to {net_name}.")

        # 2. Account & Authentication Check
        try:
            acc = self._request("GET", "/fapi/v2/account", signed=True)
            # Rule 13: Check Futures Trading Permission
            can_trade = acc.get("canTrade", True)
            if not can_trade:
                raise BinanceAPIError(-1, "Futures Permission Disabled.\n\nEnable Futures API permission.")
        except BinanceAPIError as e:
            if "Authentication Failed" in str(e):
                raise
            raise

        return "Authentication Successful.\nFutures Trading Enabled."

    def get_exchange_info(self, force_refresh: bool = False) -> Dict[str, Any]:
        """Fetch and cache exchange info trading rules."""
        if self._exchange_info_cache is None or force_refresh:
            self._exchange_info_cache = self._request("GET", "/fapi/v1/exchangeInfo")
        return self._exchange_info_cache

    def get_symbol_rules(self, symbol: str) -> Dict[str, Any]:
        """
        Rules 3, 8, 9, 10, 11: Extract trading rules (stepSize, tickSize, minQty, maxQty).
        """
        info = self.get_exchange_info()
        symbols = info.get("symbols", [])
        symbol_upper = symbol.strip().upper()

        sym_info = next((s for s in symbols if s.get("symbol") == symbol_upper), None)
        if not sym_info:
            raise ValidationError("symbol", "Unknown trading pair.")

        if sym_info.get("status") != "TRADING":
            raise ValidationError("symbol", f"Trading pair '{symbol_upper}' is currently not trading.")

        rules = {
            "symbol": symbol_upper,
            "stepSize": 0.001,
            "tickSize": 0.1,
            "minQty": 0.001,
            "maxQty": 1000000.0,
            "minNotional": 5.0,
        }

        for f in sym_info.get("filters", []):
            filter_type = f.get("filterType")
            if filter_type == "LOT_SIZE":
                rules["stepSize"] = float(f.get("stepSize", 0.001))
                rules["minQty"] = float(f.get("minQty", 0.001))
                rules["maxQty"] = float(f.get("maxQty", 1000000.0))
            elif filter_type == "PRICE_FILTER":
                rules["tickSize"] = float(f.get("tickSize", 0.1))
            elif filter_type in ("MIN_NOTIONAL", "NOTIONAL"):
                if "notional" in f:
                    rules["minNotional"] = float(f.get("notional"))
                elif "minNotional" in f:
                    rules["minNotional"] = float(f.get("minNotional"))

        return rules

    def get_ticker_price(self, symbol: str) -> float:
        """Fetch current mark price for a symbol."""
        data = self._request("GET", "/fapi/v1/ticker/price", params={"symbol": symbol.upper()})
        return float(data.get("price", 0.0))

    def set_leverage(self, symbol: str, leverage: int) -> Dict[str, Any]:
        """Change leverage for symbol."""
        return self._request("POST", "/fapi/v1/leverage", signed=True, params={
            "symbol": symbol.upper(),
            "leverage": leverage
        })

    def get_account_balance(self) -> List[Dict[str, Any]]:
        """Fetch account futures balance."""
        return self._request("GET", "/fapi/v2/balance", signed=True)

    def get_usdt_balance(self) -> float:
        """Fetch total available USDT balance."""
        balances = self.get_account_balance()
        usdt = next((b for b in balances if b.get("asset") == "USDT"), {})
        return float(usdt.get("availableBalance", usdt.get("balance", 0.0)))

    def place_order(self, order_params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Rules 16 & 18: Submit order and validate response schema.
        """
        raw_res = self._request("POST", "/fapi/v1/order", signed=True, params=order_params)
        
        # Rule 16: Response Parsing Validation
        if not isinstance(raw_res, dict) or "orderId" not in raw_res:
            raise BinanceAPIError(-1, "Unexpected API response.")

        return raw_res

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

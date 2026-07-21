from typing import Optional, Dict, Any, List
from .client import BinanceFuturesClient
from .models import OrderRequest, OrderResponse, OrderType, OrderSide, TimeInForce
from .validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_quantity_precision,
    validate_tick_size,
    validate_quantity_bounds,
    validate_balance
)
from .logging_config import logger, market_order_logger, limit_order_logger
from .exceptions import OrderExecutionError, ValidationError, BinanceAPIError

class OrderService:
    """
    High-level order execution manager implementing pre-trade validation,
    exchange rules enforcement, balance check, and response parsing.
    """

    def __init__(self, client: Optional[BinanceFuturesClient] = None):
        self.client = client or BinanceFuturesClient()

    def place_order_params(self, symbol: str, side: str, order_type: str, quantity: Any, price: Optional[Any] = None, leverage: int = 1, time_in_force: str = "GTC") -> OrderResponse:
        """
        Validates raw inputs before constructing OrderRequest.
        """
        valid_symbol = validate_symbol(symbol)
        valid_side = validate_side(side)
        valid_type = validate_order_type(order_type)
        valid_qty = validate_quantity(quantity)
        valid_price = validate_price(price, valid_type)

        req = OrderRequest(
            symbol=valid_symbol,
            side=valid_side,
            order_type=valid_type,
            quantity=valid_qty,
            price=valid_price,
            leverage=leverage,
            time_in_force=TimeInForce(time_in_force.upper()) if valid_type == OrderType.LIMIT else TimeInForce.GTC
        )
        return self.place_order(req)

    def place_order(self, request: OrderRequest) -> OrderResponse:
        """
        Executes complete 22-step validation & order submission pipeline.
        """
        # Step 1: Input Validation
        request.symbol = validate_symbol(request.symbol)
        request.side = validate_side(request.side)
        request.order_type = validate_order_type(request.order_type)
        request.quantity = validate_quantity(request.quantity)
        request.price = validate_price(request.price, request.order_type)

        # Step 2: Fetch Exchange Symbol Rules (validates symbol existence & trading state)
        rules = self.client.get_symbol_rules(request.symbol)
        request.symbol = rules["symbol"]

        # Step 3: Validate Quantity Precision (Step Size)
        validate_quantity_precision(request.quantity, rules["stepSize"])

        # Step 4: Validate Price Precision (Tick Size) if LIMIT
        if request.order_type == OrderType.LIMIT and request.price is not None:
            validate_tick_size(request.price, rules["tickSize"])

        # Step 5: Validate Min/Max Quantity & Notional Bounds
        current_price = request.price if request.price else self.client.get_ticker_price(request.symbol)
        validate_quantity_bounds(request.quantity, rules["minQty"], rules["maxQty"], price=current_price, min_notional=rules.get("minNotional"))

        # Step 6: Pre-Order Balance Check (Rule 17)
        try:
            current_price = request.price if request.price else self.client.get_ticker_price(request.symbol)
            estimated_cost = (request.quantity * current_price) / max(request.leverage, 1)
            avail_bal = self.client.get_usdt_balance()
            validate_balance(estimated_cost, avail_bal)
        except (BinanceAPIError, Exception) as bal_err:
            if isinstance(bal_err, ValidationError):
                raise bal_err
            logger.warning(f"Could not perform pre-trade balance check: {bal_err}")

        # Select logger
        if request.order_type == OrderType.MARKET:
            active_logger = market_order_logger
        elif request.order_type == OrderType.LIMIT:
            active_logger = limit_order_logger
        else:
            active_logger = logger

        # Step 7: Structured Logging (Masked & Contextual)
        active_logger.info(
            f"SENDING ORDER | Symbol: {request.symbol} | Type: {request.order_type.value} | "
            f"Side: {request.side.value} | Qty: {request.quantity} | Price: {request.price} | "
            f"Leverage: {request.leverage}x"
        )

        try:
            # Set leverage
            try:
                self.client.set_leverage(request.symbol, request.leverage)
            except Exception as lev_err:
                logger.warning(f"Could not set leverage to {request.leverage}x: {lev_err}")

            # Step 8: Submit Order to Binance
            params = request.to_dict()
            raw_response = self.client.place_order(params)

            # Step 9: Parse & Validate Response
            response = OrderResponse.from_binance_response(raw_response)

            active_logger.info(
                f"ORDER SUCCESS | OrderID: {response.order_id} | Status: {response.status} | "
                f"ExecutedQty: {response.executed_qty} | AvgPrice: {response.avg_price}"
            )
            return response

        except (ValidationError, BinanceAPIError):
            raise
        except Exception as e:
            active_logger.error(f"ORDER FAILED | Symbol: {request.symbol} | Error: {str(e)}")
            raise OrderExecutionError(f"Failed to place {request.order_type.value} order: {str(e)}") from e

    def place_market_order(self, symbol: str, side: str, quantity: Any, leverage: int = 1) -> OrderResponse:
        """Helper for placing a Market Order."""
        return self.place_order_params(symbol, side, "MARKET", quantity, price=None, leverage=leverage)

    def place_limit_order(self, symbol: str, side: str, quantity: Any, price: Any, leverage: int = 1, time_in_force: str = "GTC") -> OrderResponse:
        """Helper for placing a Limit Order."""
        return self.place_order_params(symbol, side, "LIMIT", quantity, price=price, leverage=leverage, time_in_force=time_in_force)

    def cancel_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Cancel an open order."""
        rules = self.client.get_symbol_rules(symbol)
        symbol_upper = rules["symbol"]
        logger.info(f"CANCEL ORDER | Symbol: {symbol_upper} | OrderID: {order_id}")
        return self.client.cancel_order(symbol_upper, order_id)

    def get_open_orders(self, symbol: Optional[str] = None) -> List[Dict[str, Any]]:
        """Fetch current open orders."""
        if symbol:
            rules = self.client.get_symbol_rules(symbol)
            symbol = rules["symbol"]
        return self.client.get_open_orders(symbol)

from typing import Optional, Dict, Any, List
from .client import BinanceFuturesClient
from .models import OrderRequest, OrderResponse, OrderType, OrderSide, TimeInForce
from .validators import (
    validate_symbol,
    validate_quantity,
    validate_side,
    validate_order_type,
    validate_price,
    validate_stop_price,
    validate_leverage
)
from .logging_config import logger, market_order_logger, limit_order_logger
from .exceptions import OrderExecutionError, ValidationError

class OrderService:
    """
    High-level order manager service responsible for validating input parameters,
    executing market/limit/stop orders, and routing log output.
    """

    def __init__(self, client: Optional[BinanceFuturesClient] = None):
        self.client = client or BinanceFuturesClient()

    def place_order(self, request: OrderRequest) -> OrderResponse:
        """Validate and place any supported order type."""
        # 1. Validate fields
        request.symbol = validate_symbol(request.symbol)
        request.quantity = validate_quantity(request.quantity)
        request.side = validate_side(request.side)
        request.order_type = validate_order_type(request.order_type)
        request.price = validate_price(request.price, request.order_type)
        request.stop_price = validate_stop_price(request.stop_price, request.order_type)
        request.leverage = validate_leverage(request.leverage)

        # 2. Select appropriate logger
        if request.order_type == OrderType.MARKET:
            active_logger = market_order_logger
        elif request.order_type == OrderType.LIMIT:
            active_logger = limit_order_logger
        else:
            active_logger = logger

        active_logger.info(
            f"PLACING ORDER | Symbol: {request.symbol} | Type: {request.order_type.value} | "
            f"Side: {request.side.value} | Qty: {request.quantity} | Price: {request.price} | "
            f"StopPrice: {request.stop_price} | Leverage: {request.leverage}x"
        )

        try:
            # 3. Set leverage first
            try:
                self.client.set_leverage(request.symbol, request.leverage)
            except Exception as lev_err:
                logger.warning(f"Could not set leverage to {request.leverage}x: {lev_err}")

            # 4. Prepare params & send to Binance
            params = request.to_dict()
            raw_response = self.client.place_order(params)
            response = OrderResponse.from_binance_response(raw_response)

            active_logger.info(
                f"ORDER SUCCESS | OrderID: {response.order_id} | Status: {response.status} | "
                f"ExecutedQty: {response.executed_qty} | AvgPrice: {response.avg_price}"
            )
            return response

        except Exception as e:
            active_logger.error(f"ORDER FAILED | Symbol: {request.symbol} | Error: {str(e)}")
            raise OrderExecutionError(f"Failed to place {request.order_type.value} order: {str(e)}") from e

    def place_market_order(self, symbol: str, side: str, quantity: float, leverage: int = 1) -> OrderResponse:
        """Helper for placing a Market Order."""
        req = OrderRequest(
            symbol=symbol,
            side=OrderSide(side.upper()),
            order_type=OrderType.MARKET,
            quantity=quantity,
            leverage=leverage
        )
        return self.place_order(req)

    def place_limit_order(self, symbol: str, side: str, quantity: float, price: float, leverage: int = 1, time_in_force: str = "GTC") -> OrderResponse:
        """Helper for placing a Limit Order."""
        req = OrderRequest(
            symbol=symbol,
            side=OrderSide(side.upper()),
            order_type=OrderType.LIMIT,
            quantity=quantity,
            price=price,
            leverage=leverage,
            time_in_force=TimeInForce(time_in_force.upper())
        )
        return self.place_order(req)

    def place_stop_order(self, symbol: str, side: str, quantity: float, stop_price: float, price: Optional[float] = None, leverage: int = 1) -> OrderResponse:
        """Helper for placing a Stop/Stop-Limit Order."""
        order_type = OrderType.STOP if price else OrderType.STOP_MARKET
        req = OrderRequest(
            symbol=symbol,
            side=OrderSide(side.upper()),
            order_type=order_type,
            quantity=quantity,
            stop_price=stop_price,
            price=price,
            leverage=leverage
        )
        return self.place_order(req)

    def cancel_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Cancel an open order."""
        symbol = validate_symbol(symbol)
        logger.info(f"CANCEL ORDER | Symbol: {symbol} | OrderID: {order_id}")
        return self.client.cancel_order(symbol, order_id)

    def get_open_orders(self, symbol: Optional[str] = None) -> List[Dict[str, Any]]:
        """Fetch current open orders."""
        if symbol:
            symbol = validate_symbol(symbol)
        return self.client.get_open_orders(symbol)

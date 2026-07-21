from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Dict, Any

class OrderType(str, Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP = "STOP"
    STOP_MARKET = "STOP_MARKET"
    TAKE_PROFIT = "TAKE_PROFIT"
    TAKE_PROFIT_MARKET = "TAKE_PROFIT_MARKET"

class OrderSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"

class PositionSide(str, Enum):
    BOTH = "BOTH"
    LONG = "LONG"
    SHORT = "SHORT"

class TimeInForce(str, Enum):
    GTC = "GTC"  # Good Till Cancel
    IOC = "IOC"  # Immediate Or Cancel
    FOK = "FOK"  # Fill Or Kill
    GTX = "GTX"  # Post Only

@dataclass
class OrderRequest:
    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None
    time_in_force: Optional[TimeInForce] = TimeInForce.GTC
    position_side: PositionSide = PositionSide.BOTH
    reduce_only: bool = False
    leverage: int = 1

    def to_dict(self) -> Dict[str, Any]:
        params = {
            "symbol": self.symbol.upper(),
            "side": self.side.value,
            "type": self.order_type.value,
            "quantity": self.quantity,
            "positionSide": self.position_side.value,
        }
        if self.order_type == OrderType.LIMIT:
            params["price"] = self.price
            params["timeInForce"] = self.time_in_force.value
        elif self.order_type in (OrderType.STOP, OrderType.STOP_MARKET, OrderType.TAKE_PROFIT, OrderType.TAKE_PROFIT_MARKET):
            if self.stop_price is not None:
                params["stopPrice"] = self.stop_price
            if self.order_type == OrderType.LIMIT and self.price is not None:
                params["price"] = self.price
                params["timeInForce"] = self.time_in_force.value
        if self.reduce_only:
            params["reduceOnly"] = "true"
        return params

@dataclass
class OrderResponse:
    order_id: int
    client_order_id: str
    symbol: str
    status: str
    executed_qty: float
    avg_price: float
    orig_qty: float
    price: float
    side: str
    type: str
    time_in_force: str
    update_time: int
    raw_response: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_binance_response(cls, data: Dict[str, Any]) -> "OrderResponse":
        return cls(
            order_id=data.get("orderId", 0),
            client_order_id=data.get("clientOrderId", ""),
            symbol=data.get("symbol", ""),
            status=data.get("status", "UNKNOWN"),
            executed_qty=float(data.get("executedQty", 0.0)),
            avg_price=float(data.get("avgPrice", data.get("price", 0.0))),
            orig_qty=float(data.get("origQty", 0.0)),
            price=float(data.get("price", 0.0)),
            side=data.get("side", ""),
            type=data.get("type", ""),
            time_in_force=data.get("timeInForce", "GTC"),
            update_time=data.get("updateTime", 0),
            raw_response=data
        )

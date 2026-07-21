import re
from typing import Optional
from .models import OrderType, OrderSide, TimeInForce
from .exceptions import ValidationError

SYMBOL_PATTERN = re.compile(r"^[A-Z0-9]{5,15}$")

def validate_symbol(symbol: str) -> str:
    if not symbol or not isinstance(symbol, str):
        raise ValidationError("symbol", "Symbol must be a non-empty string.")
    cleaned = symbol.strip().upper()
    if not SYMBOL_PATTERN.match(cleaned):
        raise ValidationError("symbol", f"Invalid symbol format: '{symbol}'. Must be alphanumeric uppercase (e.g. BTCUSDT).")
    return cleaned

def validate_quantity(quantity: float) -> float:
    try:
        qty = float(quantity)
    except (ValueError, TypeError):
        raise ValidationError("quantity", f"Quantity must be a valid number, got '{quantity}'.")
    if qty <= 0:
        raise ValidationError("quantity", f"Quantity must be greater than zero, got '{qty}'.")
    return qty

def validate_side(side: str) -> OrderSide:
    if isinstance(side, OrderSide):
        return side
    if not side or not isinstance(side, str):
        raise ValidationError("side", "Order side must be BUY or SELL.")
    normalized = side.strip().upper()
    try:
        return OrderSide(normalized)
    except ValueError:
        raise ValidationError("side", f"Invalid order side: '{side}'. Must be BUY or SELL.")

def validate_order_type(order_type: str) -> OrderType:
    if isinstance(order_type, OrderType):
        return order_type
    if not order_type or not isinstance(order_type, str):
        raise ValidationError("order_type", "Order type must be a valid order type (e.g. MARKET, LIMIT).")
    normalized = order_type.strip().upper()
    try:
        return OrderType(normalized)
    except ValueError:
        valid_types = ", ".join([t.value for t in OrderType])
        raise ValidationError("order_type", f"Invalid order type: '{order_type}'. Supported: {valid_types}.")

def validate_price(price: Optional[float], order_type: OrderType) -> Optional[float]:
    if order_type == OrderType.LIMIT:
        if price is None:
            raise ValidationError("price", "Price is required for LIMIT orders.")
        try:
            val = float(price)
        except (ValueError, TypeError):
            raise ValidationError("price", f"Price must be a valid number, got '{price}'.")
        if val <= 0:
            raise ValidationError("price", f"Price must be greater than zero, got '{val}'.")
        return val
    elif price is not None:
        try:
            val = float(price)
            if val <= 0:
                raise ValidationError("price", f"Price must be greater than zero, got '{val}'.")
            return val
        except (ValueError, TypeError):
            raise ValidationError("price", f"Price must be a valid number, got '{price}'.")
    return None

def validate_stop_price(stop_price: Optional[float], order_type: OrderType) -> Optional[float]:
    if order_type in (OrderType.STOP, OrderType.STOP_MARKET, OrderType.TAKE_PROFIT, OrderType.TAKE_PROFIT_MARKET):
        if stop_price is None:
            raise ValidationError("stop_price", f"Stop price is required for {order_type.value} orders.")
        try:
            val = float(stop_price)
        except (ValueError, TypeError):
            raise ValidationError("stop_price", f"Stop price must be a valid number, got '{stop_price}'.")
        if val <= 0:
            raise ValidationError("stop_price", f"Stop price must be greater than zero, got '{val}'.")
        return val
    return None

def validate_leverage(leverage: int) -> int:
    try:
        lev = int(leverage)
    except (ValueError, TypeError):
        raise ValidationError("leverage", f"Leverage must be an integer, got '{leverage}'.")
    if lev < 1 or lev > 125:
        raise ValidationError("leverage", f"Leverage must be between 1 and 125, got '{lev}'.")
    return lev

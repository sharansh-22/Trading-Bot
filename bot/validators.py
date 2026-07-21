import re
from decimal import Decimal, InvalidOperation
from typing import Optional, Any
from .models import OrderType, OrderSide
from .exceptions import ValidationError

SYMBOL_PATTERN = re.compile(r"^[A-Z0-9]{5,15}$")

def validate_symbol(symbol: str, exchange_symbols: Optional[list] = None) -> str:
    """
    Rule 3: Symbol Validation.
    Validates symbol format and exchange trading pair existence.
    """
    if not symbol or not isinstance(symbol, str):
        raise ValidationError("symbol", "Symbol must be a non-empty string.")
    cleaned = symbol.strip().upper()
    if not SYMBOL_PATTERN.match(cleaned):
        raise ValidationError("symbol", "Invalid symbol format.\n\nUse uppercase alphanumeric symbols.")
    
    if exchange_symbols is not None:
        if cleaned not in exchange_symbols:
            raise ValidationError("symbol", "Unknown trading pair.")
            
    return cleaned

def validate_side(side: str) -> OrderSide:
    """
    Rule 4: Side Validation.
    """
    if isinstance(side, OrderSide):
        return side
    if not side or not isinstance(side, str):
        raise ValidationError("side", "Invalid side.\n\nAllowed values:\n\nBUY\nSELL")
    normalized = side.strip().upper()
    if normalized not in ("BUY", "SELL"):
        raise ValidationError("side", "Invalid side.\n\nAllowed values:\n\nBUY\nSELL")
    return OrderSide(normalized)

def validate_order_type(order_type: str) -> OrderType:
    """
    Rule 5: Order Type Validation.
    """
    if isinstance(order_type, OrderType):
        return order_type
    if not order_type or not isinstance(order_type, str):
        raise ValidationError("order_type", "Unsupported order type.\n\nSupported:\n\nMARKET\n\nLIMIT")
    normalized = order_type.strip().upper()
    try:
        return OrderType(normalized)
    except ValueError:
        raise ValidationError("order_type", "Unsupported order type.\n\nSupported:\n\nMARKET\n\nLIMIT")

def validate_quantity(quantity: Any) -> float:
    """
    Rule 6: Quantity Validation.
    """
    try:
        qty = float(quantity)
    except (ValueError, TypeError):
        raise ValidationError("quantity", "Quantity must be numeric.")
    if qty <= 0:
        raise ValidationError("quantity", "Quantity must be greater than zero.")
    return qty

def validate_price(price: Optional[Any], order_type: OrderType) -> Optional[float]:
    """
    Rule 7: Price Validation.
    """
    if order_type == OrderType.LIMIT:
        if price is None or price == "" or (isinstance(price, str) and price.lower() == "none"):
            raise ValidationError("price", "Price required for LIMIT order.")
        try:
            val = float(price)
        except (ValueError, TypeError):
            raise ValidationError("price", "Price must be numeric.")
        if val <= 0:
            raise ValidationError("price", "Price must be positive.")
        return val
    elif price is not None:
        try:
            val = float(price)
            if val <= 0:
                raise ValidationError("price", "Price must be positive.")
            return val
        except (ValueError, TypeError):
            raise ValidationError("price", "Price must be numeric.")
    return None

def validate_quantity_precision(quantity: float, step_size: float) -> None:
    """
    Rule 8: Quantity Precision (Step Size) Validation.
    """
    if step_size <= 0:
        return
    try:
        d_qty = Decimal(str(quantity))
        d_step = Decimal(str(step_size))
        remainder = d_qty % d_step
        if remainder != Decimal('0'):
            raise ValidationError("quantity", "Quantity precision exceeds exchange rules.")
    except InvalidOperation:
        raise ValidationError("quantity", "Quantity precision exceeds exchange rules.")

def validate_tick_size(price: float, tick_size: float) -> None:
    """
    Rule 9: Tick Size / Price Precision Validation.
    """
    if tick_size <= 0:
        return
    try:
        d_price = Decimal(str(price))
        d_tick = Decimal(str(tick_size))
        remainder = d_price % d_tick
        if remainder != Decimal('0'):
            raise ValidationError("price", f"Price precision invalid.\n\nTick size = {tick_size:.2f}")
    except InvalidOperation:
        raise ValidationError("price", f"Price precision invalid.\n\nTick size = {tick_size:.2f}")

def validate_quantity_bounds(quantity: float, min_qty: float, max_qty: float, price: Optional[float] = None, min_notional: Optional[float] = None) -> None:
    """
    Rules 10 & 11: Minimum and Maximum Quantity & Notional Validation.
    """
    if quantity < min_qty:
        raise ValidationError("quantity", "Quantity below minimum.")
    if quantity > max_qty:
        raise ValidationError("quantity", "Quantity exceeds exchange limit.")
    if price and min_notional and (quantity * price) < min_notional:
        raise ValidationError("quantity", "Quantity below minimum.")

def validate_balance(estimated_cost: float, available_balance: float) -> None:
    """
    Rule 17: Pre-Order Balance Validation.
    """
    if available_balance <= 0 or estimated_cost > available_balance:
        raise ValidationError("balance", "Insufficient balance.")

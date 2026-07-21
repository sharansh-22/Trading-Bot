import math
import json
from typing import Any, Dict

def round_step_size(quantity: float, step_size: float) -> float:
    """Rounds a quantity down to the nearest allowed step size precision."""
    if step_size <= 0:
        return quantity
    precision = int(round(-math.log10(step_size)))
    factor = 10 ** precision
    return math.floor(quantity * factor) / factor

def round_price(price: float, tick_size: float) -> float:
    """Rounds a price to the nearest allowed tick size precision."""
    if tick_size <= 0:
        return price
    precision = int(round(-math.log10(tick_size)))
    return round(price, precision)

def format_json(data: Dict[str, Any]) -> str:
    """Format dictionary into a clean pretty JSON string."""
    return json.dumps(data, indent=2, default=str)

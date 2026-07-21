class TradingBotException(Exception):
    """Base exception for all trading bot errors."""
    pass

class ValidationError(TradingBotException):
    """Raised when request parameters fail input validation."""
    def __init__(self, field: str, message: str):
        self.field = field
        self.message = message
        super().__init__(f"Validation error for '{field}': {message}")

class BinanceAPIError(TradingBotException):
    """Raised when Binance API returns an error response."""
    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"Binance API Error [{code}]: {message}")

class OrderExecutionError(TradingBotException):
    """Raised when an order placement or cancellation fails."""
    pass

class ConfigurationError(TradingBotException):
    """Raised when environment variables or API keys are missing or invalid."""
    pass

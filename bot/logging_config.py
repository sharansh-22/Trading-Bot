import logging
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
LOGS_DIR = BASE_DIR / "logs"
LOGS_DIR.mkdir(parents=True, exist_ok=True)

BOT_LOG_PATH = LOGS_DIR / "bot.log"
MARKET_ORDER_LOG_PATH = LOGS_DIR / "market_order.log"
LIMIT_ORDER_LOG_PATH = LOGS_DIR / "limit_order.log"

FORMATTER = logging.Formatter(
    "%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

def _get_file_handler(log_path: Path) -> logging.FileHandler:
    handler = logging.FileHandler(log_path, encoding="utf-8")
    handler.setFormatter(FORMATTER)
    handler.setLevel(logging.INFO)
    return handler

def setup_loggers():
    # Base Root Logger
    root_logger = logging.getLogger("trading_bot")
    root_logger.setLevel(logging.INFO)
    
    if not root_logger.handlers:
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(FORMATTER)
        console_handler.setLevel(logging.INFO)
        root_logger.addHandler(console_handler)

        # General Bot file handler
        root_logger.addHandler(_get_file_handler(BOT_LOG_PATH))

    # Market Order Logger
    market_logger = logging.getLogger("trading_bot.market_order")
    if not any(isinstance(h, logging.FileHandler) and h.baseFilename == str(MARKET_ORDER_LOG_PATH) for h in market_logger.handlers):
        market_logger.addHandler(_get_file_handler(MARKET_ORDER_LOG_PATH))

    # Limit Order Logger
    limit_logger = logging.getLogger("trading_bot.limit_order")
    if not any(isinstance(h, logging.FileHandler) and h.baseFilename == str(LIMIT_ORDER_LOG_PATH) for h in limit_logger.handlers):
        limit_logger.addHandler(_get_file_handler(LIMIT_ORDER_LOG_PATH))

setup_loggers()

logger = logging.getLogger("trading_bot")
market_order_logger = logging.getLogger("trading_bot.market_order")
limit_order_logger = logging.getLogger("trading_bot.limit_order")

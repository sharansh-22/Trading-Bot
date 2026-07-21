import os
from pathlib import Path

# Find root directory (where .env is located)
BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"

def _load_env_file(env_path: Path):
    """Fallback manual .env loader if python-dotenv is not installed."""
    if not env_path.exists():
        return
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, val = line.split("=", 1)
                key = key.strip()
                val = val.strip().strip("'\"")
                if key not in os.environ:
                    os.environ[key] = val

try:
    from dotenv import load_dotenv
    load_dotenv(dotenv_path=ENV_PATH)
except ImportError:
    _load_env_file(ENV_PATH)

class Config:
    BINANCE_API_KEY: str = os.getenv("BINANCE_API_KEY", "")
    BINANCE_API_SECRET: str = os.getenv("BINANCE_API_SECRET", "")
    USE_TESTNET: bool = os.getenv("USE_TESTNET", "true").lower() in ("true", "1", "t", "yes")

    BASE_URL_MAINNET: str = "https://fapi.binance.com"
    BASE_URL_TESTNET: str = "https://testnet.binancefuture.com"

    DEFAULT_SYMBOL: str = os.getenv("DEFAULT_SYMBOL", "BTCUSDT")
    DEFAULT_LEVERAGE: int = int(os.getenv("DEFAULT_LEVERAGE", "5"))

    @classmethod
    def get_base_url(cls) -> str:
        return cls.BASE_URL_TESTNET if cls.USE_TESTNET else cls.BASE_URL_MAINNET

    @classmethod
    def validate(cls) -> None:
        from .exceptions import ConfigurationError
        if not cls.BINANCE_API_KEY or not cls.BINANCE_API_SECRET:
            pass

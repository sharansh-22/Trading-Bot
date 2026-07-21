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

def mask_secret(value: str) -> str:
    """Mask sensitive string like API key/secret (e.g. BkIg*************)."""
    if not value:
        return "Not Set"
    if len(value) <= 6:
        return "*" * len(value)
    return value[:4] + "*" * (len(value) - 4)

class Config:
    BINANCE_API_KEY: str = os.getenv("BINANCE_API_KEY", "").strip()
    BINANCE_API_SECRET: str = os.getenv("BINANCE_API_SECRET", "").strip()
    USE_TESTNET: bool = os.getenv("USE_TESTNET", "true").lower() in ("true", "1", "t", "yes")

    BASE_URL_MAINNET: str = "https://fapi.binance.com"
    BASE_URL_TESTNET: str = "https://testnet.binancefuture.com"

    DEFAULT_SYMBOL: str = os.getenv("DEFAULT_SYMBOL", "BTCUSDT")
    DEFAULT_LEVERAGE: int = int(os.getenv("DEFAULT_LEVERAGE", "5"))

    @classmethod
    def get_base_url(cls) -> str:
        return cls.BASE_URL_TESTNET if cls.USE_TESTNET else cls.BASE_URL_MAINNET

    @classmethod
    def validate_startup(cls) -> str:
        """
        Rule 1 & 21: Configuration & Security Validation.
        Validates API credentials and configuration on startup.
        Returns clean status report string or raises ConfigurationError.
        """
        from .exceptions import ConfigurationError

        missing = []
        if not cls.BINANCE_API_KEY:
            missing.append("BINANCE_API_KEY")
        if not cls.BINANCE_API_SECRET:
            missing.append("BINANCE_API_SECRET")

        if missing:
            raise ConfigurationError(
                f"Configuration Error\n\nMissing {', '.join(missing)} in .env"
            )

        base_url = cls.get_base_url()
        masked_key = mask_secret(cls.BINANCE_API_KEY)

        report = (
            "Loaded configuration successfully.\n\n"
            f"API Key: {masked_key}\n"
            f"API Secret: ✓ (Configured)\n"
            f"Base URL: {base_url}\n"
        )
        return report

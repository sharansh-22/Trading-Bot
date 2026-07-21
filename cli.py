#!/usr/bin/env python3
import sys
import argparse
from bot import (
    OrderService,
    BinanceFuturesClient,
    Config,
    ValidationError,
    BinanceAPIError,
    ConfigurationError,
    TradingBotException
)

class FriendlyArgumentParser(argparse.ArgumentParser):
    """Custom ArgumentParser that outputs clean error messages for missing required arguments."""
    def error(self, message):
        if "required" in message or "the following arguments are required" in message:
            print("Missing required arguments.\n\nRequired:\n--symbol\n--side\n--quantity")
            sys.exit(1)
        print(f"Error: {message}")
        sys.exit(1)

def main():
    # Rule 22 & 1: Startup Configuration Check
    try:
        startup_report = Config.validate_startup()
    except ConfigurationError as e:
        print(f"Configuration Error\n\n{str(e)}")
        sys.exit(1)

    parser = FriendlyArgumentParser(
        description="Binance Futures Trading Bot CLI",
        formatter_class=argparse.RawTextHelpFormatter
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Command: ticker
    ticker_parser = subparsers.add_parser("ticker", help="Fetch current mark price for a symbol")
    ticker_parser.add_argument("--symbol", "-s", default="BTCUSDT", help="Trading symbol (e.g. BTCUSDT)")

    # Command: balance
    subparsers.add_parser("balance", help="Fetch futures account balance")

    # Command: market
    market_parser = subparsers.add_parser("market", help="Place a Market Order")
    market_parser.add_argument("--symbol", "-s", required=True, help="Trading symbol (e.g. BTCUSDT)")
    market_parser.add_argument("--side", "-side", required=True, help="Order side (BUY/SELL)")
    market_parser.add_argument("--quantity", "-q", required=True, help="Order quantity")
    market_parser.add_argument("--leverage", "-l", type=int, default=1, help="Leverage multiplier")

    # Command: limit
    limit_parser = subparsers.add_parser("limit", help="Place a Limit Order")
    limit_parser.add_argument("--symbol", "-s", required=True, help="Trading symbol (e.g. BTCUSDT)")
    limit_parser.add_argument("--side", "-side", required=True, help="Order side (BUY/SELL)")
    limit_parser.add_argument("--quantity", "-q", required=True, help="Order quantity")
    limit_parser.add_argument("--price", "-p", required=True, help="Limit price")
    limit_parser.add_argument("--leverage", "-l", type=int, default=1, help="Leverage multiplier")
    limit_parser.add_argument("--tif", default="GTC", help="Time In Force")

    # Command: cancel
    cancel_parser = subparsers.add_parser("cancel", help="Cancel an open order")
    cancel_parser.add_argument("--symbol", "-s", required=True, help="Trading symbol (e.g. BTCUSDT)")
    cancel_parser.add_argument("--order-id", "-id", required=True, type=int, help="Order ID to cancel")

    # Command: open-orders
    open_orders_parser = subparsers.add_parser("open-orders", help="Fetch open orders")
    open_orders_parser.add_argument("--symbol", "-s", help="Filter by symbol")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    try:
        client = BinanceFuturesClient()
        order_service = OrderService(client=client)

        if args.command == "ticker":
            price = client.get_ticker_price(args.symbol)
            print(f"📈 [TICKER] {args.symbol.upper()}: ${price:,.2f}")

        elif args.command == "balance":
            # Rule 12 & 13: Connection & Auth check
            auth_msg = client.check_connection_and_auth()
            balances = client.get_account_balance()
            print(f"✅ {auth_msg}\n")
            print("💰 Account Futures Balances:")
            print("-" * 50)
            for b in balances:
                bal = float(b.get("balance", 0))
                if bal > 0:
                    asset = b.get("asset", "")
                    avail = float(b.get("crossWalletBalance", 0))
                    print(f"  Asset: {asset:<8} | Total: {bal:<12.4f} | Wallet: {avail:<12.4f}")
            print("-" * 50)

        elif args.command == "market":
            res = order_service.place_market_order(
                symbol=args.symbol,
                side=args.side,
                quantity=args.quantity,
                leverage=args.leverage
            )
            print(f"Order Placed Successfully\n\nOrder ID: {res.order_id}\nStatus:   {res.status}")

        elif args.command == "limit":
            res = order_service.place_limit_order(
                symbol=args.symbol,
                side=args.side,
                quantity=args.quantity,
                price=args.price,
                leverage=args.leverage,
                time_in_force=args.tif
            )
            print(f"Order Placed Successfully\n\nOrder ID: {res.order_id}\nStatus:   {res.status}")

        elif args.command == "open-orders":
            orders = order_service.get_open_orders(args.symbol)
            print(f"\n📋 Open Orders ({len(orders)}):")
            print("-" * 60)
            for o in orders:
                print(f"  ID: {o.get('orderId')} | Symbol: {o.get('symbol')} | Side: {o.get('side')} | Type: {o.get('type')} | Price: {o.get('price')} | Qty: {o.get('origQty')}")
            print("-" * 60)

        elif args.command == "cancel":
            res = order_service.cancel_order(args.symbol, args.order_id)
            print(f"Order cancelled successfully.\nOrder ID: {args.order_id}")

    # Rule 20 & Exceptions Handling (No tracebacks displayed to user)
    except ValidationError as e:
        print(f"Validation Error\n\n{e.message}")
        sys.exit(1)
    except BinanceAPIError as e:
        print(f"API Error\n\n{e.message}")
        sys.exit(1)
    except ConfigurationError as e:
        print(f"Configuration Error\n\n{str(e)}")
        sys.exit(1)
    except TradingBotException as e:
        print(f"Trading Bot Error\n\n{str(e)}")
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected Error\n\n{str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()

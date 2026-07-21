#!/usr/bin/env python3
import sys
import argparse
from bot import OrderService, BinanceFuturesClient, OrderRequest, OrderType, OrderSide, TimeInForce, ValidationError, BinanceAPIError, TradingBotException

def main():
    parser = argparse.ArgumentParser(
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
    market_parser.add_argument("--side", "-side", required=True, choices=["BUY", "SELL", "buy", "sell"], help="Order side")
    market_parser.add_argument("--quantity", "-q", required=True, type=float, help="Order quantity")
    market_parser.add_argument("--leverage", "-l", type=int, default=1, help="Leverage multiplier (1-125)")

    # Command: limit
    limit_parser = subparsers.add_parser("limit", help="Place a Limit Order")
    limit_parser.add_argument("--symbol", "-s", required=True, help="Trading symbol (e.g. BTCUSDT)")
    limit_parser.add_argument("--side", "-side", required=True, choices=["BUY", "SELL", "buy", "sell"], help="Order side")
    limit_parser.add_argument("--quantity", "-q", required=True, type=float, help="Order quantity")
    limit_parser.add_argument("--price", "-p", required=True, type=float, help="Limit price")
    limit_parser.add_argument("--leverage", "-l", type=int, default=1, help="Leverage multiplier (1-125)")
    limit_parser.add_argument("--tif", default="GTC", choices=["GTC", "IOC", "FOK", "GTX"], help="Time In Force")

    # Command: stop
    stop_parser = subparsers.add_parser("stop", help="Place a Stop Order")
    stop_parser.add_argument("--symbol", "-s", required=True, help="Trading symbol (e.g. BTCUSDT)")
    stop_parser.add_argument("--side", "-side", required=True, choices=["BUY", "SELL", "buy", "sell"], help="Order side")
    stop_parser.add_argument("--quantity", "-q", required=True, type=float, help="Order quantity")
    stop_parser.add_argument("--stop-price", "-sp", required=True, type=float, help="Stop trigger price")
    stop_parser.add_argument("--price", "-p", type=float, help="Limit price (optional; if omitted, executes as Stop-Market)")
    stop_parser.add_argument("--leverage", "-l", type=int, default=1, help="Leverage multiplier (1-125)")

    # Command: open-orders
    open_orders_parser = subparsers.add_parser("open-orders", help="Fetch open orders")
    open_orders_parser.add_argument("--symbol", "-s", help="Filter by symbol (e.g. BTCUSDT)")

    # Command: cancel
    cancel_parser = subparsers.add_parser("cancel", help="Cancel an open order")
    cancel_parser.add_argument("--symbol", "-s", required=True, help="Trading symbol (e.g. BTCUSDT)")
    cancel_parser.add_argument("--order-id", "-id", required=True, type=int, help="Order ID to cancel")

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
            balances = client.get_account_balance()
            print("\n💰 Account Futures Balances:")
            print("-" * 50)
            for b in balances:
                bal = float(b.get("balance", 0))
                if bal > 0:
                    asset = b.get("asset", "")
                    cross_wallet = float(b.get("crossWalletBalance", 0))
                    print(f"  Asset: {asset:<8} | Total: {bal:<12.4f} | Wallet: {cross_wallet:<12.4f}")
            print("-" * 50)

        elif args.command == "market":
            res = order_service.place_market_order(
                symbol=args.symbol,
                side=args.side,
                quantity=args.quantity,
                leverage=args.leverage
            )
            print(f"✅ Market Order Executed Successfully!")
            print(f"   Order ID: {res.order_id}")
            print(f"   Status:   {res.status}")
            print(f"   Symbol:   {res.symbol}")
            print(f"   Side:     {res.side}")
            print(f"   Qty:      {res.executed_qty} / {res.orig_qty}")

        elif args.command == "limit":
            res = order_service.place_limit_order(
                symbol=args.symbol,
                side=args.side,
                quantity=args.quantity,
                price=args.price,
                leverage=args.leverage,
                time_in_force=args.tif
            )
            print(f"✅ Limit Order Placed Successfully!")
            print(f"   Order ID: {res.order_id}")
            print(f"   Status:   {res.status}")
            print(f"   Symbol:   {res.symbol}")
            print(f"   Side:     {res.side}")
            print(f"   Price:    ${res.price}")
            print(f"   Qty:      {res.orig_qty}")

        elif args.command == "stop":
            res = order_service.place_stop_order(
                symbol=args.symbol,
                side=args.side,
                quantity=args.quantity,
                stop_price=args.stop_price,
                price=args.price,
                leverage=args.leverage
            )
            print(f"✅ Stop Order Placed Successfully!")
            print(f"   Order ID: {res.order_id}")
            print(f"   Status:   {res.status}")
            print(f"   Symbol:   {res.symbol}")
            print(f"   Side:     {res.side}")
            print(f"   Stop Price: ${args.stop_price}")

        elif args.command == "open-orders":
            orders = order_service.get_open_orders(args.symbol)
            print(f"\n📋 Open Orders ({len(orders)}):")
            print("-" * 60)
            for o in orders:
                print(f"  ID: {o.get('orderId')} | Symbol: {o.get('symbol')} | Side: {o.get('side')} | Type: {o.get('type')} | Price: {o.get('price')} | Qty: {o.get('origQty')}")
            print("-" * 60)

        elif args.command == "cancel":
            res = order_service.cancel_order(args.symbol, args.order_id)
            print(f"❌ Order {args.order_id} cancelled successfully.")

    except ValidationError as e:
        print(f"❌ Input Validation Error: {e.message}")
        sys.exit(1)
    except BinanceAPIError as e:
        print(f"❌ Binance API Error [{e.code}]: {e.message}")
        sys.exit(1)
    except TradingBotException as e:
        print(f"❌ Trading Bot Error: {str(e)}")
        sys.exit(1)
    except Exception as e:
        print(f"💥 Unexpected Error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()

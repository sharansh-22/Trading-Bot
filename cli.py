#!/usr/bin/env python3
import sys
import argparse
from typing import Optional, Dict, Any, List
from pathlib import Path

# Rich imports for minimalist terminal rendering
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.prompt import Prompt
from rich.align import Align
from rich.syntax import Syntax
from rich import box

from bot import (
    OrderService,
    BinanceFuturesClient,
    Config,
    ValidationError,
    BinanceAPIError,
    ConfigurationError,
    TradingBotException,
    mask_secret
)

console = Console()

class FriendlyArgumentParser(argparse.ArgumentParser):
    """Custom ArgumentParser that outputs clean error messages for missing required arguments."""
    def error(self, message):
        if "required" in message or "the following arguments are required" in message:
            console.print(
                "[bold red]Missing required arguments.[/bold red]\n\n"
                "[yellow]Required:[/yellow]\n"
                "  [cyan]--symbol[/cyan]\n"
                "  [cyan]--side[/cyan]\n"
                "  [cyan]--quantity[/cyan]"
            )
            sys.exit(1)
        console.print(f"[bold red]Error:[/bold red] {message}")
        sys.exit(1)

def print_header():
    """Prints minimalist terminal header banner."""
    header_text = Text()
    header_text.append("BINANCE FUTURES TRADING TERMINAL\n", style="bold gold1")
    header_text.append("Algorithmic Order Execution Engine • Pre-Trade Risk Controls & Validation", style="dim white")
    
    panel = Panel(
        Align.center(header_text),
        border_style="gold1",
        box=box.ROUNDED,
        padding=(1, 2)
    )
    console.print(panel)

def display_balance(client: BinanceFuturesClient):
    """Fetches and displays futures account balances in a clean table."""
    auth_msg = client.check_connection_and_auth()
    balances = client.get_account_balance()

    console.print(f"\n[bold green]{auth_msg}[/bold green]\n")

    table = Table(
        title="Futures Account Balances",
        header_style="bold gold1",
        border_style="dim white",
        box=box.ROUNDED,
        expand=True
    )
    table.add_column("Asset", style="cyan", justify="left")
    table.add_column("Total Balance", style="bold white", justify="right")
    table.add_column("Available Balance", style="bold green", justify="right")

    active_count = 0
    for b in balances:
        bal = float(b.get("balance", 0))
        if bal > 0:
            active_count += 1
            asset = b.get("asset", "")
            avail = float(b.get("crossWalletBalance", bal))
            table.add_row(asset, f"{bal:,.4f}", f"{avail:,.4f}")

    if active_count == 0:
        table.add_row("USDT", "0.0000", "0.0000")

    console.print(table)

def display_ticker(client: BinanceFuturesClient, symbol: str):
    """Fetches mark price and prints formatted card."""
    symbol_upper = symbol.strip().upper()
    price = client.get_ticker_price(symbol_upper)

    panel_content = Text()
    panel_content.append("MARK PRICE QUERY\n\n", style="dim white")
    panel_content.append(f"{symbol_upper}: ", style="bold cyan")
    panel_content.append(f"${price:,.2f} USDT", style="bold gold1")

    console.print(Panel(panel_content, title="Ticker Price", border_style="cyan", box=box.ROUNDED, expand=False))

def display_open_orders(order_service: OrderService, symbol: Optional[str] = None):
    """Fetches and displays open orders in a clean table."""
    orders = order_service.get_open_orders(symbol)
    title = f"Open Orders ({len(orders)})" if not symbol else f"Open Orders for {symbol.upper()} ({len(orders)})"

    if not orders:
        console.print(Panel(f"[dim]No open orders found{' for ' + symbol.upper() if symbol else ''}.[/dim]", title=title, border_style="dim white", box=box.ROUNDED))
        return

    table = Table(title=title, header_style="bold gold1", border_style="dim white", box=box.ROUNDED, expand=True)
    table.add_column("Order ID", style="dim white", justify="left")
    table.add_column("Symbol", style="cyan", justify="left")
    table.add_column("Side", justify="center")
    table.add_column("Type", style="bold white", justify="center")
    table.add_column("Price (USDT)", style="gold1", justify="right")
    table.add_column("Quantity", style="bold white", justify="right")
    table.add_column("Status", style="green", justify="center")

    for o in orders:
        side = o.get("side", "")
        side_styled = f"[bold green]{side}[/bold green]" if side == "BUY" else f"[bold red]{side}[/bold red]"
        price_val = float(o.get("price", 0.0))
        price_str = f"${price_val:,.2f}" if price_val > 0 else "MARKET"

        table.add_row(
            str(o.get("orderId")),
            o.get("symbol"),
            side_styled,
            o.get("type"),
            price_str,
            str(o.get("origQty")),
            o.get("status")
        )

    console.print(table)

def display_exchange_rules(client: BinanceFuturesClient, symbol: str):
    """Fetches and prints exchange trading rules."""
    rules = client.get_symbol_rules(symbol)

    table = Table(title=f"Exchange Trading Rules ({rules['symbol']})", header_style="bold gold1", border_style="dim white", box=box.ROUNDED)
    table.add_column("Rule / Filter", style="cyan")
    table.add_column("Value", style="bold gold1")

    table.add_row("Min Quantity", str(rules.get("minQty")))
    table.add_row("Max Quantity", f"{rules.get('maxQty'):,.0f}")
    table.add_row("Step Size (Quantity Precision)", str(rules.get("stepSize")))
    table.add_row("Tick Size (Price Precision)", str(rules.get("tickSize")))
    table.add_row("Min Notional Value", f"${rules.get('minNotional', 5.0):,.2f} USDT")

    console.print(table)

def interactive_mode():
    """Minimalist interactive TUI menu mode."""
    print_header()

    try:
        client = BinanceFuturesClient()
        order_service = OrderService(client=client)
    except ConfigurationError as e:
        console.print(Panel(f"[bold red]Configuration Error[/bold red]\n\n{str(e)}", title="Startup Error", border_style="red", box=box.ROUNDED))
        sys.exit(1)

    while True:
        console.print("\n[bold gold1]COMMAND MENU[/bold gold1]")
        console.print("  [bold cyan]1.[/bold cyan] Ticker Price        ([dim]ticker[/dim])")
        console.print("  [bold cyan]2.[/bold cyan] Account Balances    ([dim]balance[/dim])")
        console.print("  [bold cyan]3.[/bold cyan] Market Order        ([dim]market[/dim])")
        console.print("  [bold cyan]4.[/bold cyan] Limit Order         ([dim]limit[/dim])")
        console.print("  [bold cyan]5.[/bold cyan] Open Orders         ([dim]open-orders[/dim])")
        console.print("  [bold cyan]6.[/bold cyan] Cancel Order        ([dim]cancel[/dim])")
        console.print("  [bold cyan]7.[/bold cyan] Exchange Rules      ([dim]rules[/dim])")
        console.print("  [bold cyan]8.[/bold cyan] System Logs         ([dim]logs[/dim])")
        console.print("  [bold cyan]9.[/bold cyan] Exit Terminal")

        choice = Prompt.ask("\nSelect option", choices=["1", "2", "3", "4", "5", "6", "7", "8", "9"], default="1")

        try:
            if choice == "1":
                sym = Prompt.ask("Enter Symbol", default="BTCUSDT")
                display_ticker(client, sym)

            elif choice == "2":
                display_balance(client)

            elif choice == "3":
                sym = Prompt.ask("Symbol", default="BTCUSDT")
                side = Prompt.ask("Side", choices=["BUY", "SELL", "buy", "sell"], default="BUY")
                qty = Prompt.ask("Quantity")
                lev = Prompt.ask("Leverage Multiplier", default="5")
                
                res = order_service.place_market_order(symbol=sym, side=side, quantity=qty, leverage=int(lev))
                
                result_panel = (
                    f"[bold green]Order Placed Successfully[/bold green]\n\n"
                    f"Order ID: [bold white]{res.order_id}[/bold white]\n"
                    f"Status:   [bold green]{res.status}[/bold green]\n"
                    f"Symbol:   [cyan]{res.symbol}[/cyan]\n"
                    f"Side:     [bold]{res.side}[/bold]\n"
                    f"Qty:      {res.executed_qty} / {res.orig_qty}"
                )
                console.print(Panel(result_panel, title="Market Order Executed", border_style="green", box=box.ROUNDED))

            elif choice == "4":
                sym = Prompt.ask("Symbol", default="BTCUSDT")
                side = Prompt.ask("Side", choices=["BUY", "SELL", "buy", "sell"], default="BUY")
                qty = Prompt.ask("Quantity")
                price = Prompt.ask("Limit Price (USDT)")
                lev = Prompt.ask("Leverage Multiplier", default="5")
                tif = Prompt.ask("Time In Force", choices=["GTC", "IOC", "FOK", "GTX"], default="GTC")

                res = order_service.place_limit_order(symbol=sym, side=side, quantity=qty, price=price, leverage=int(lev), time_in_force=tif)

                result_panel = (
                    f"[bold green]Order Placed Successfully[/bold green]\n\n"
                    f"Order ID: [bold white]{res.order_id}[/bold white]\n"
                    f"Status:   [bold yellow]{res.status}[/bold yellow]\n"
                    f"Symbol:   [cyan]{res.symbol}[/cyan]\n"
                    f"Side:     [bold]{res.side}[/bold]\n"
                    f"Price:    [gold1]${res.price}[/gold1]\n"
                    f"Qty:      {res.orig_qty}"
                )
                console.print(Panel(result_panel, title="Limit Order Submitted", border_style="gold1", box=box.ROUNDED))

            elif choice == "5":
                sym = Prompt.ask("Filter by symbol (Press Enter for all)", default="")
                display_open_orders(order_service, sym if sym else None)

            elif choice == "6":
                sym = Prompt.ask("Symbol", default="BTCUSDT")
                oid = Prompt.ask("Order ID to cancel")
                res = order_service.cancel_order(sym, int(oid))
                console.print(Panel(f"[bold green]Order cancelled successfully.[/bold green]\n\nOrder ID: {oid}", title="Order Cancelled", border_style="red", box=box.ROUNDED))

            elif choice == "7":
                sym = Prompt.ask("Symbol", default="BTCUSDT")
                display_exchange_rules(client, sym)

            elif choice == "8":
                log_file = Prompt.ask("Select log stream", choices=["bot.log", "market_order.log", "limit_order.log"], default="bot.log")
                log_path = Path(__file__).resolve().parent / "logs" / log_file
                if log_path.exists():
                    txt = log_path.read_text(encoding="utf-8")
                    syntax = Syntax(txt if txt else "Log file empty.", "log", theme="monokai", line_numbers=True)
                    console.print(Panel(syntax, title=f"Log File Stream ({log_file})", border_style="cyan", box=box.ROUNDED))
                else:
                    console.print("[dim]Log file not found.[/dim]")

            elif choice == "9":
                console.print("[bold gold1]Exiting Terminal.[/bold gold1]")
                sys.exit(0)

        except ValidationError as e:
            console.print(Panel(f"[bold red]Validation Error[/bold red]\n\n{e.message}", title="Input Validation Error", border_style="red", box=box.ROUNDED))
        except BinanceAPIError as e:
            console.print(Panel(f"[bold red]Binance API Error[/bold red]\n\n{e.message}", title="Exchange Error", border_style="red", box=box.ROUNDED))
        except Exception as e:
            console.print(Panel(f"[bold red]Unexpected Error[/bold red]\n\n{str(e)}", title="Exception", border_style="red", box=box.ROUNDED))

def main():
    # Execute Startup Check
    try:
        Config.validate_startup()
    except ConfigurationError as e:
        console.print(Panel(f"[bold red]Configuration Error[/bold red]\n\n{str(e)}", title="Configuration Check Failed", border_style="red", box=box.ROUNDED))
        sys.exit(1)

    # If launched with no subcommands, launch Interactive TUI mode
    if len(sys.argv) == 1:
        interactive_mode()
        return

    parser = FriendlyArgumentParser(
        description="Binance Futures Trading Bot CLI",
        formatter_class=argparse.RawTextHelpFormatter
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Command: interactive
    subparsers.add_parser("interactive", help="Launch interactive terminal menu")

    # Command: ticker
    ticker_parser = subparsers.add_parser("ticker", help="Fetch current mark price for a symbol")
    ticker_parser.add_argument("--symbol", "-s", default="BTCUSDT", help="Trading symbol (e.g. BTCUSDT)")

    # Command: balance
    subparsers.add_parser("balance", help="Fetch futures account balance")

    # Command: rules
    rules_parser = subparsers.add_parser("rules", help="Fetch symbol exchange trading rules")
    rules_parser.add_argument("--symbol", "-s", default="BTCUSDT", help="Trading symbol (e.g. BTCUSDT)")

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

    if args.command == "interactive":
        interactive_mode()
        return

    try:
        client = BinanceFuturesClient()
        order_service = OrderService(client=client)

        if args.command == "ticker":
            display_ticker(client, args.symbol)

        elif args.command == "balance":
            display_balance(client)

        elif args.command == "rules":
            display_exchange_rules(client, args.symbol)

        elif args.command == "market":
            res = order_service.place_market_order(
                symbol=args.symbol,
                side=args.side,
                quantity=args.quantity,
                leverage=args.leverage
            )
            console.print(
                f"Order Placed Successfully\n\n"
                f"Order ID: {res.order_id}\n"
                f"Status:   {res.status}"
            )

        elif args.command == "limit":
            res = order_service.place_limit_order(
                symbol=args.symbol,
                side=args.side,
                quantity=args.quantity,
                price=args.price,
                leverage=args.leverage,
                time_in_force=args.tif
            )
            console.print(
                f"Order Placed Successfully\n\n"
                f"Order ID: {res.order_id}\n"
                f"Status:   {res.status}"
            )

        elif args.command == "open-orders":
            display_open_orders(order_service, args.symbol)

        elif args.command == "cancel":
            res = order_service.cancel_order(args.symbol, args.order_id)
            console.print(f"Order cancelled successfully.\n\nOrder ID: {args.order_id}")

    except ValidationError as e:
        console.print(f"Validation Error\n\n{e.message}")
        sys.exit(1)
    except BinanceAPIError as e:
        console.print(f"API Error\n\n{e.message}")
        sys.exit(1)
    except ConfigurationError as e:
        console.print(f"Configuration Error\n\n{str(e)}")
        sys.exit(1)
    except TradingBotException as e:
        console.print(f"Trading Bot Error\n\n{str(e)}")
        sys.exit(1)
    except Exception as e:
        console.print(f"Unexpected Error\n\n{str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()

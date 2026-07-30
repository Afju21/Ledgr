#!/usr/bin/env python3
"""ValuationEngine — one-command DCF / LBO / trading-comps valuation.

Usage:
    python valuate.py AAPL
    python valuate.py AAPL --model dcf --years 7
    python valuate.py CAKE --model lbo --leverage 6 --exit-multiple 10
    python valuate.py MSFT --peers AAPL,GOOGL,ORCL --export
"""
from __future__ import annotations

import argparse
import sys

from rich.console import Console

console = Console()


def parse_args(argv=None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="valuate.py",
        description="Instant DCF, LBO, and trading-comps valuation for a ticker.",
        epilog="Educational tool — not investment advice.")
    p.add_argument("ticker", help="Stock ticker, e.g. AAPL")
    p.add_argument("--model", choices=["dcf", "lbo", "comps", "all"],
                   default="all")
    p.add_argument("--years", type=int, default=5,
                   help="Forecast years (default 5)")
    p.add_argument("--export", action="store_true",
                   help="Write <TICKER>_valuation.xlsx")
    p.add_argument("--assumptions", action="store_true",
                   help="Print every assumption used (audit mode)")
    p.add_argument("--no-cache", action="store_true",
                   help="Ignore the 24h local cache and re-pull data")
    p.add_argument("--mc", type=int, default=4000, metavar="DRAWS",
                   help="Monte Carlo draws for the DCF (0 disables; "
                        "default 4000)")
    # DCF overrides
    d = p.add_argument_group("DCF overrides")
    d.add_argument("--growth", type=float, default=None,
                   help="Year-1 revenue growth, e.g. 0.08")
    d.add_argument("--terminal-growth", type=float, default=0.025)
    d.add_argument("--margin", type=float, default=None,
                   help="EBITDA margin override, e.g. 0.32")
    # LBO overrides
    l = p.add_argument_group("LBO overrides")
    l.add_argument("--hold", type=int, default=None,
                   help="LBO hold years (default = --years)")
    l.add_argument("--leverage", type=float, default=5.0,
                   help="Total debt / EBITDA (default 5.0)")
    l.add_argument("--senior-leverage", type=float, default=None,
                   help="Senior tranche turns (default leverage - 1)")
    l.add_argument("--sofr", type=float, default=0.043)
    l.add_argument("--senior-spread", type=float, default=0.035)
    l.add_argument("--mezz-rate", type=float, default=0.11)
    l.add_argument("--fees", type=float, default=0.03)
    l.add_argument("--exit-multiple", type=float, default=None,
                   help="Exit EV/EBITDA (default = entry multiple)")
    # Comps
    c = p.add_argument_group("Comps overrides")
    c.add_argument("--peers", type=str, default=None,
                   help="Comma-separated peer tickers")
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)

    from data import fetch_company
    import report
    from dcf import ForecastAssumptions, run_dcf, run_monte_carlo
    from lbo import LBOAssumptions, run_lbo
    from comps import run_comps

    try:
        with console.status(f"[cyan]Pulling data for {args.ticker.upper()}..."):
            snap = fetch_company(args.ticker, use_cache=not args.no_cache)
    except ValueError as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        return 1
    except Exception as e:  # network etc.
        console.print(f"[bold red]Data pull failed:[/bold red] {e}")
        return 1

    want = {"dcf", "lbo", "comps"} if args.model == "all" else {args.model}
    report.print_header(snap)

    fa = ForecastAssumptions(years=args.years,
                             terminal_growth=args.terminal_growth,
                             start_growth=args.growth,
                             ebitda_margin=args.margin)

    dcf_res = lbo_res = comps_res = None
    errors = []

    if "dcf" in want or "lbo" in want:   # LBO reuses the DCF forecast
        try:
            dcf_res = run_dcf(snap, fa)
        except ValueError as e:
            errors.append(f"DCF: {e}")

    if "lbo" in want:
        hold = args.hold or args.years
        senior = args.senior_leverage if args.senior_leverage is not None \
            else max(args.leverage - 1.0, 0.0)
        la = LBOAssumptions(
            hold_years=hold, senior_leverage=senior,
            mezz_leverage=max(args.leverage - senior, 0.0), sofr=args.sofr,
            senior_spread=args.senior_spread, mezz_rate=args.mezz_rate,
            fee_pct=args.fees, exit_multiple=args.exit_multiple)
        try:
            reuse = dcf_res is not None and hold <= len(dcf_res.forecast)
            lbo_fa = fa if reuse else ForecastAssumptions(
                years=hold, terminal_growth=args.terminal_growth,
                start_growth=args.growth, ebitda_margin=args.margin)
            lbo_res = run_lbo(snap, la, lbo_fa,
                              forecast=dcf_res.forecast if reuse else None)
        except ValueError as e:
            errors.append(f"LBO: {e}")

    if "comps" in want:
        peers = [t.strip() for t in args.peers.split(",")] if args.peers else None
        try:
            with console.status("[cyan]Pulling peer data..."):
                comps_res = run_comps(snap, peers)
        except Exception as e:
            errors.append(f"Comps: {e}")

    mc_res = None
    if dcf_res and "dcf" in want and args.mc > 0:
        with console.status(f"[cyan]Running {args.mc:,} Monte Carlo draws..."):
            mc_res = run_monte_carlo(snap, dcf_res, draws=args.mc)

    if dcf_res and "dcf" in want:
        report.print_forecast(dcf_res, snap)
        report.print_dcf(dcf_res, snap)
        if mc_res:
            report.print_monte_carlo(mc_res, snap)
    if lbo_res:
        report.print_lbo(lbo_res, snap)
    if comps_res:
        report.print_comps(comps_res, snap)

    for e in errors:
        console.print(f"[bold red]Skipped —[/bold red] {e}")

    report.print_football_field(snap, dcf_res if "dcf" in want else None,
                                comps_res, mc_res)
    tri = report.triangulate(snap, dcf_res if "dcf" in want else None,
                             comps_res, lbo_res)
    if args.model == "all" or len(want) > 1:
        report.print_verdict(snap, tri)
    if args.assumptions:
        report.print_assumptions(dcf_res, lbo_res, snap)
    report.print_estimated_footnote(snap)

    if args.export:
        from excel import export_workbook
        out = f"{snap.ticker}_valuation.xlsx"
        export_workbook(out, snap, dcf_res if "dcf" in want else None,
                        lbo_res, comps_res, tri)
        console.print(f"[green]Exported[/green] {out}")

    return 0 if not errors or any([dcf_res, lbo_res, comps_res]) else 1


if __name__ == "__main__":
    sys.exit(main())

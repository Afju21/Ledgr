"""Terminal report rendering with rich: tables, sensitivities, verdict."""
from __future__ import annotations

from typing import Dict, List, Optional

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from comps import MULTIPLE_LABELS, CompsResult
from data import TTM, CompanySnapshot
from dcf import DCFResult, MonteCarloResult
from lbo import LBOResult

console = Console()

UNDER, OVER, FAIR = "UNDERVALUED", "OVERVALUED", "FAIRLY VALUED"
VERDICT_THRESHOLD = 0.15


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------

def money(v: Optional[float], currency: str = "$") -> str:
    if v is None:
        return "—"
    a = abs(v)
    for cut, suffix in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if a >= cut:
            return f"{currency}{v / cut:,.2f}{suffix}"
    return f"{currency}{v:,.2f}"


def px(v: Optional[float]) -> str:
    return "—" if v is None else f"${v:,.2f}"


def pct(v: Optional[float], signed: bool = False) -> str:
    if v is None:
        return "—"
    return f"{v:+.1%}" if signed else f"{v:.1%}"


def _updown(v: Optional[float]) -> Text:
    if v is None:
        return Text("—")
    return Text(pct(v, signed=True), style="bold green" if v >= 0 else "bold red")


def star(snap: CompanySnapshot, period: str, item: str) -> str:
    return "*" if snap.is_estimated(period, item) else ""


# ---------------------------------------------------------------------------
# Sections
# ---------------------------------------------------------------------------

def print_header(snap: CompanySnapshot) -> None:
    f = snap.financials.get(TTM, {})
    sub = (f"{snap.sector} · {snap.industry}   |   "
           f"Price {px(snap.price)}   Mkt Cap {money(snap.market_cap)}   "
           f"EV {money(snap.enterprise_value)}   Beta {snap.beta:.2f}   "
           f"TTM Rev {money(f.get('revenue'))}   "
           f"TTM EBITDA {money(f.get('ebitda'))}{star(snap, TTM, 'ebitda')}")
    console.print(Panel(sub, title=f"[bold]{snap.name} ({snap.ticker})[/bold]",
                        border_style="cyan"))


def print_forecast(dcf: DCFResult, snap: CompanySnapshot) -> None:
    t = Table(title="Operating Forecast (shared by DCF & LBO)",
              title_justify="left", header_style="bold")
    t.add_column("")
    for y in dcf.forecast:
        t.add_column(f"Year {y.year}", justify="right")
    rows = [
        ("Revenue", [money(y.revenue) for y in dcf.forecast]),
        ("  growth", [pct(y.growth, signed=True) for y in dcf.forecast]),
        ("EBITDA", [money(y.ebitda) for y in dcf.forecast]),
        ("  margin", [pct(y.ebitda_margin) for y in dcf.forecast]),
        ("EBIT", [money(y.ebit) for y in dcf.forecast]),
        ("NOPAT", [money(y.nopat) for y in dcf.forecast]),
        ("D&A", [money(y.da) for y in dcf.forecast]),
        ("CapEx", [money(-y.capex) for y in dcf.forecast]),
        ("ΔNWC", [money(-y.nwc_change) for y in dcf.forecast]),
        ("Unlevered FCF", [money(y.ufcf) for y in dcf.forecast]),
    ]
    for name, vals in rows:
        style = "bold" if name in ("Revenue", "Unlevered FCF") else None
        t.add_row(name, *vals, style=style)
    console.print(t)


def _sensitivity_table(title: str, row_label: str, col_label: str,
                       row_axis: List[float], col_axis: List[float],
                       grid: List[List[Optional[float]]],
                       fmt, center_style: str = "bold yellow") -> Table:
    t = Table(title=title, title_justify="left", header_style="bold")
    t.add_column(f"{row_label} \\ {col_label}", justify="right")
    for c in col_axis:
        t.add_column(pct(c) if abs(c) < 1 else f"{c:.2f}x", justify="right")
    mid = len(row_axis) // 2
    for i, r in enumerate(row_axis):
        cells = []
        for j, v in enumerate(grid[i]):
            txt = fmt(v)
            if i == mid and j == len(col_axis) // 2:
                cells.append(Text(txt, style=center_style))
            else:
                cells.append(Text(txt))
        t.add_row(pct(r) if abs(r) < 1 else f"{r:.2f}x", *cells)
    return t


def print_dcf(dcf: DCFResult, snap: CompanySnapshot) -> None:
    console.rule("[bold cyan]Model 1 — DCF (Unlevered FCF)")
    w = dcf.wacc_inputs
    t = Table(show_header=False, box=None, padding=(0, 2))
    t.add_column(style="dim")
    t.add_column(justify="right")
    t.add_column(style="dim")
    t.add_column(justify="right")
    cod_note = "*" if w.cost_of_debt_estimated else ""
    t.add_row("WACC", f"[bold]{pct(w.wacc)}[/bold]",
              "PV of forecast FCF", money(dcf.pv_fcf))
    t.add_row("  Cost of equity (CAPM)", pct(w.cost_of_equity),
              "TV (Gordon @ " + pct(min(dcf.assumptions.terminal_growth,
                                        w.wacc - 0.005)) + ")",
              money(dcf.tv_gordon))
    t.add_row("  Cost of debt (pre-tax)", pct(w.cost_of_debt) + cod_note,
              f"TV (Exit @ {dcf.exit_multiple:.1f}x EBITDA)", money(dcf.tv_exit))
    t.add_row("  Risk-free (10Y UST)", pct(w.risk_free),
              "EV (Gordon / Exit)",
              f"{money(dcf.ev_gordon)} / {money(dcf.ev_exit)}")
    t.add_row("  Beta / ERP", f"{w.beta:.2f} / {pct(w.equity_risk_premium)}",
              "Enterprise value (avg)", f"[bold]{money(dcf.enterprise_value)}[/bold]")
    t.add_row("", "", "Less: net debt", money(dcf.net_debt))
    t.add_row("", "", "Equity value", money(dcf.equity_value))
    console.print(t)
    if w.cost_of_debt_estimated:
        console.print("[dim]* estimated (no reported interest expense): "
                      "risk-free + 150bps[/dim]")

    line = Table(show_header=False, box=None, padding=(0, 2))
    line.add_row(
        "Implied share price:", Text(px(dcf.implied_price), style="bold"),
        "vs current", px(dcf.current_price), "→", _updown(dcf.upside))
    console.print(line)

    s = dcf.sensitivity
    console.print(_sensitivity_table(
        "Sensitivity — implied price: WACC (rows) x terminal growth (cols)",
        "WACC", "g", s["wacc_axis"], s["growth_axis"], s["grid"],
        lambda v: px(v) if v is not None else "n/m"))


def print_lbo(lbo: LBOResult, snap: CompanySnapshot) -> None:
    console.rule("[bold cyan]Model 2 — LBO")
    a = lbo.assumptions

    su = Table(title="Sources & Uses", title_justify="left", header_style="bold")
    su.add_column("Sources")
    su.add_column("", justify="right")
    su.add_column("Uses")
    su.add_column("", justify="right")
    su.add_row(f"Senior debt ({a.senior_leverage:.1f}x @ {pct(a.senior_rate)})",
               money(lbo.senior_debt), "Enterprise value", money(lbo.entry_ev))
    su.add_row(f"Mezzanine ({a.mezz_leverage:.1f}x @ {pct(a.mezz_rate)})",
               money(lbo.mezz_debt), f"Transaction fees ({pct(a.fee_pct)})",
               money(lbo.fees))
    su.add_row("Sponsor equity", money(lbo.sponsor_equity), "", "")
    su.add_row(Text("Total", style="bold"),
               Text(money(lbo.senior_debt + lbo.mezz_debt + lbo.sponsor_equity),
                    style="bold"),
               Text("Total", style="bold"),
               Text(money(lbo.entry_ev + lbo.fees), style="bold"))
    console.print(su)

    unit, div = ("$B", 1e9) if lbo.entry_ev >= 1e10 else ("$M", 1e6)

    def sc(v: float) -> str:
        s = v / div
        return f"{s:,.0f}" if abs(s) >= 100 else f"{s:,.1f}"

    ds = Table(title=f"Debt Schedule ({unit})", title_justify="left",
               header_style="bold", box=box.SIMPLE)
    for col in ("Yr", "Sr BoY", "Mz BoY", "Int", "Tax", "FCF", "Amort",
                "Swp", "Sr EoY", "Mz EoY", "Cash"):
        ds.add_column(col, justify="right")
    for d in lbo.schedule:
        ds.add_row(str(d.year), sc(d.senior_begin), sc(d.mezz_begin),
                   sc(d.interest_senior + d.interest_mezz), sc(d.taxes),
                   sc(d.fcf_available), sc(d.mandatory_amort),
                   sc(d.sweep_senior + d.sweep_mezz), sc(d.senior_end),
                   sc(d.mezz_end), sc(d.cash_end))
    console.print(ds)

    res = Table(show_header=False, box=None, padding=(0, 2))
    res.add_row("Entry", f"{money(lbo.entry_ev)} @ {lbo.entry_multiple:.1f}x "
                f"TTM EBITDA ({money(lbo.entry_ebitda)})")
    res.add_row("Exit (Yr " + str(a.hold_years) + ")",
                f"{money(lbo.exit_ev)} @ {lbo.exit_multiple:.1f}x EBITDA "
                f"({money(lbo.exit_ebitda)})  less net debt "
                f"{money(lbo.exit_net_debt)} = equity {money(lbo.exit_equity)}")
    irr_style = ("bold green" if lbo.irr > 0.20
                 else "bold yellow" if lbo.irr >= 0.15 else "bold red")
    res.add_row("Returns", Text(f"IRR {pct(lbo.irr)}   MOIC {lbo.moic:.2f}x   "
                                f"→ {lbo.verdict}", style=irr_style))
    console.print(res)

    s = lbo.sensitivity
    console.print(_sensitivity_table(
        "Sensitivity — IRR: leverage (rows) x exit multiple (cols)",
        "Lev", "Exit", s["leverage_axis"], s["exit_axis"], s["grid"],
        lambda v: pct(v) if v is not None else "n/m"))


def print_comps(comps: CompsResult, snap: CompanySnapshot) -> None:
    console.rule("[bold cyan]Model 3 — Trading Comps")
    t = Table(title=f"Peer Multiples ({comps.peer_source})",
              title_justify="left", header_style="bold")
    t.add_column("Company")
    for m in MULTIPLE_LABELS.values():
        t.add_column(m, justify="right")

    def mrow(p, style=None):
        def f(kind):
            v = p.multiple(kind)
            if v is None:
                return "—"
            return pct(v) if kind == "fcf_yield" else f"{v:.1f}x"
        t.add_row(f"{p.ticker}", f("ev_ebitda"), f("ev_revenue"), f("pe"),
                  f("fcf_yield"), style=style)

    for p in comps.peers:
        mrow(p)
    med = comps.medians
    t.add_row("Peer median",
              f"{med['ev_ebitda']:.1f}x" if med.get("ev_ebitda") else "—",
              f"{med['ev_revenue']:.1f}x" if med.get("ev_revenue") else "—",
              f"{med['pe']:.1f}x" if med.get("pe") else "—",
              pct(med.get("fcf_yield")), style="bold")
    mrow(comps.target, style="bold reverse")
    console.print(t)
    if comps.failed_peers:
        console.print(f"[dim]No data for peers: {', '.join(comps.failed_peers)}[/dim]")

    iv = Table(title="Implied Valuation at Peer Medians", title_justify="left",
               header_style="bold")
    for col in ("Multiple", "Median", "Implied EV", "Implied equity",
                "Implied price", "vs current"):
        iv.add_column(col, justify="right")
    for v in comps.implied:
        med_s = pct(v.median) if v.multiple == "fcf_yield" else f"{v.median:.1f}x"
        up = (v.implied_price / comps.current_price - 1) \
            if v.implied_price and comps.current_price else None
        iv.add_row(MULTIPLE_LABELS[v.multiple], med_s, money(v.implied_ev),
                   money(v.implied_equity), px(v.implied_price), _updown(up))
    if comps.implied_price:
        iv.add_row(Text("Blended (median)", style="bold"), "", "", "",
                   Text(px(comps.implied_price), style="bold"),
                   _updown(comps.upside))
    console.print(iv)


def print_monte_carlo(mc: MonteCarloResult, snap: CompanySnapshot) -> None:
    console.rule("[bold cyan]Monte Carlo — DCF under uncertainty")
    console.print(f"[dim]{mc.draws:,} draws (seed {mc.seed}); resampling "
                  "growth ±3pts, margin ±2pts, WACC ±1pt, exit multiple ±15%, "
                  "terminal g ±50bps (1σ each)[/dim]")

    peak = max(mc.histogram) or 1
    blocks = " ▁▂▃▄▅▆▇█"
    bar = "".join(blocks[round(h / peak * 8)] for h in mc.histogram)
    # Mark where the current price falls inside the P5–P95 band.
    marker_line = " " * len(bar)
    if mc.hist_hi > mc.hist_lo and mc.hist_lo <= snap.price <= mc.hist_hi:
        pos = int((snap.price - mc.hist_lo) / (mc.hist_hi - mc.hist_lo)
                  * (len(bar) - 1))
        marker_line = " " * pos + "▲"
    console.print(Text(bar, style="cyan"))
    if marker_line.strip():
        console.print(Text(marker_line, style="bold red") +
                      Text(" current price", style="dim"))
    console.print(f"[dim]{px(mc.hist_lo)}" +
                  " " * max(1, len(bar) - len(px(mc.hist_lo))
                            - len(px(mc.hist_hi))) + f"{px(mc.hist_hi)}[/dim]")

    t = Table(show_header=True, header_style="bold", box=box.SIMPLE)
    for col in ("P5", "P25", "Median", "P75", "P95", "Mean",
                "P(undervalued)"):
        t.add_column(col, justify="right")
    prob_style = ("bold green" if mc.prob_undervalued > 0.6
                  else "bold red" if mc.prob_undervalued < 0.4
                  else "bold yellow")
    t.add_row(px(mc.p5), px(mc.p25), px(mc.p50), px(mc.p75), px(mc.p95),
              px(mc.mean), Text(pct(mc.prob_undervalued), style=prob_style))
    console.print(t)


def print_football_field(snap: CompanySnapshot, dcf: Optional[DCFResult],
                         comps: Optional[CompsResult],
                         mc: Optional[MonteCarloResult]) -> None:
    """Banker-style football field: one price range bar per method."""
    ranges: List[tuple] = []   # (label, lo, hi, mid)
    if dcf is not None:
        sens = [v for row in dcf.sensitivity["grid"] for v in row
                if v is not None and v > 0]
        if sens:
            ranges.append(("DCF (sensitivity)", min(sens), max(sens),
                           dcf.implied_price))
    if comps is not None:
        ps = [v.implied_price for v in comps.implied
              if v.implied_price and v.implied_price > 0]
        if ps:
            ranges.append(("Comps (multiples)", min(ps), max(ps),
                           comps.implied_price))
    if mc is not None and mc.p95 > mc.p5:
        ranges.append(("Monte Carlo (P5–P95)", mc.p5, mc.p95, mc.p50))
    if not ranges:
        return

    console.rule("[bold cyan]Football Field — implied share price by method")
    lo = min(min(r[1] for r in ranges), snap.price) * 0.92
    hi = max(max(r[2] for r in ranges), snap.price) * 1.05
    width = 36

    def col(v: float) -> int:
        return max(0, min(width - 1, int((v - lo) / (hi - lo) * (width - 1))))

    price_col = col(snap.price)
    for label, rlo, rhi, rmid in ranges:
        c0, c1 = col(rlo), max(col(rhi), col(rlo) + 1)
        cells = [" "] * width
        for i in range(c0, c1 + 1):
            cells[i] = "█"
        if rmid:
            cells[col(rmid)] = "┃"
        bar = Text()
        for i, ch in enumerate(cells):
            if i == price_col:
                bar.append("│", style="bold red")
            elif ch == "█":
                bar.append(ch, style="green" if i > price_col else "red")
            elif ch == "┃":
                bar.append(ch, style="bold white")
            else:
                bar.append(" ")
        line = Text(f"{label:<22}", style="bold")
        line.append_text(bar)
        line.append(f"  {px(rlo)} – {px(rhi)}", style="dim")
        console.print(line)
    ruler = Text(" " * 22)
    ruler.append(" " * price_col + "│", style="bold red")
    ruler.append(f" current {px(snap.price)}", style="bold red")
    console.print(ruler)


# ---------------------------------------------------------------------------
# Verdict
# ---------------------------------------------------------------------------

def triangulate(snap: CompanySnapshot, dcf: Optional[DCFResult],
                comps: Optional[CompsResult],
                lbo: Optional[LBOResult]) -> Dict[str, object]:
    prices: Dict[str, float] = {}
    if dcf is not None and dcf.implied_price and dcf.implied_price > 0:
        prices["DCF"] = dcf.implied_price
    if comps is not None and comps.implied_price and comps.implied_price > 0:
        prices["Comps"] = comps.implied_price
    if not prices:
        return {"verdict": "INSUFFICIENT DATA", "prices": {}, "low": None,
                "high": None, "mid": None, "margin": None,
                "lbo_verdict": lbo.verdict if lbo else None}
    vals = list(prices.values())
    low, high = min(vals), max(vals)
    mid = sum(vals) / len(vals)
    margin = mid / snap.price - 1 if snap.price else None
    if margin is None:
        verdict = "INSUFFICIENT DATA"
    elif margin > VERDICT_THRESHOLD:
        verdict = UNDER
    elif margin < -VERDICT_THRESHOLD:
        verdict = OVER
    else:
        verdict = FAIR
    return {"verdict": verdict, "prices": prices, "low": low, "high": high,
            "mid": mid, "margin": margin,
            "lbo_verdict": lbo.verdict if lbo else None}


def print_verdict(snap: CompanySnapshot, tri: Dict[str, object]) -> None:
    verdict = tri["verdict"]
    color = {UNDER: "green", OVER: "red", FAIR: "yellow"}.get(str(verdict), "white")
    lines = []
    for name, p in tri["prices"].items():  # type: ignore[union-attr]
        lines.append(f"{name}: {px(p)} ({pct(p / snap.price - 1, signed=True)})")
    body = Text()
    body.append(f"  {verdict}  \n\n", style=f"bold white on {color}")
    if tri["low"] is not None:
        body.append(f"Implied price range: {px(tri['low'])} – {px(tri['high'])}"
                    f"   (mid {px(tri['mid'])})\n")
        body.append(f"Current price: {px(snap.price)}   ")
        body.append(f"Margin of safety: {pct(tri['margin'], signed=True)}\n",
                    style=f"bold {color}")
    body.append("   ·   ".join(lines) + "\n", style="dim")
    if tri.get("lbo_verdict"):
        body.append(f"LBO screen: {tri['lbo_verdict']}", style="dim")
    console.print(Panel(body, title="[bold]VERDICT[/bold]", border_style=color))


def print_estimated_footnote(snap: CompanySnapshot) -> None:
    flagged = sorted({i for items in snap.estimated.values() for i in items})
    if flagged:
        console.print(f"[dim]* Estimated from related line items where the "
                      f"filing lacked data: {', '.join(flagged)}[/dim]")
    console.print("[dim]Educational tool — not investment advice. "
                  "Data: Yahoo Finance (may be delayed/incomplete).[/dim]")


def print_assumptions(dcf: Optional[DCFResult], lbo: Optional[LBOResult],
                      snap: CompanySnapshot) -> None:
    console.rule("[bold cyan]Assumptions (audit)")
    t = Table(header_style="bold")
    t.add_column("Assumption")
    t.add_column("Value", justify="right")
    t.add_column("Source / note")
    if dcf:
        a, w = dcf.assumptions, dcf.wacc_inputs
        t.add_row("Forecast years", str(a.years), "--years")
        t.add_row("Year-1 revenue growth", pct(a.start_growth),
                  f"3yr CAGR capped at {pct(a.start_growth_cap)}")
        t.add_row("Terminal growth", pct(a.terminal_growth),
                  "fade target; Gordon g")
        t.add_row("EBITDA margin (start)", pct(a.ebitda_margin), "3yr average")
        t.add_row("Sector median margin", pct(a.sector_margin),
                  f"{snap.sector}; drifting: {'yes' if a.margin_drifting else 'no'}"
                  f" ({a.margin_drift_per_year * 1e4:.0f}bps/yr when >"
                  f"{a.extreme_margin_gap:.0%} gap)")
        t.add_row("D&A / CapEx (% revenue)",
                  f"{pct(a.da_pct_revenue)} / {pct(a.capex_pct_revenue)}",
                  "3yr averages")
        t.add_row("ΔNWC (% Δrevenue)", pct(a.nwc_pct_delta_revenue),
                  "3yr average, clamped 0–25%")
        t.add_row("Tax rate", pct(a.tax_rate), "TTM effective, clamped 10–35%")
        t.add_row("Risk-free rate", pct(w.risk_free), "10Y UST (^TNX)")
        t.add_row("Beta", f"{w.beta:.2f}", "Yahoo Finance")
        t.add_row("Equity risk premium", pct(w.equity_risk_premium), "hardcoded")
        t.add_row("Cost of debt (pre-tax)", pct(w.cost_of_debt),
                  "estimated: rf + 150bps" if w.cost_of_debt_estimated
                  else "interest expense / total debt")
        t.add_row("WACC", pct(w.wacc), "clamped 6–15%")
        t.add_row("Exit EV/EBITDA (DCF TV)", f"{dcf.exit_multiple:.1f}x",
                  f"sector median ({snap.sector})")
    if lbo:
        la = lbo.assumptions
        t.add_row("LBO hold period", f"{la.hold_years}y", "--hold")
        t.add_row("LBO leverage",
                  f"{la.senior_leverage:.1f}x + {la.mezz_leverage:.1f}x",
                  "senior + mezz, x TTM EBITDA")
        t.add_row("Senior rate", pct(la.senior_rate),
                  f"SOFR {pct(la.sofr)} + {la.senior_spread * 1e4:.0f}bps")
        t.add_row("Mezz rate", pct(la.mezz_rate), "--mezz-rate")
        t.add_row("Transaction fees", pct(la.fee_pct), "% of EV")
        t.add_row("Senior amortization", pct(la.senior_amort_pct),
                  "mandatory, per year")
        t.add_row("Exit multiple", f"{lbo.exit_multiple:.1f}x",
                  "entry multiple unless --exit-multiple")
    console.print(t)

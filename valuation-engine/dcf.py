"""DCF model: shared operating forecast, WACC, terminal value, sensitivity.

The operating forecast built here is reused by the LBO model so both models
price the same underlying business plan.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field, replace
from typing import Dict, List, Optional, Tuple

from data import TTM, CompanySnapshot
from sectors import sector_stats

EQUITY_RISK_PREMIUM = 0.05


@dataclass
class ForecastAssumptions:
    years: int = 5
    terminal_growth: float = 0.025
    start_growth_cap: float = 0.25          # cap on year-1 revenue growth
    margin_drift_per_year: float = 0.005    # 50bps/yr toward sector median
    extreme_margin_gap: float = 0.10        # >10pts from sector median = extreme
    tax_rate_floor: float = 0.10
    tax_rate_cap: float = 0.35
    # Derived at build time (auditable):
    start_growth: Optional[float] = None
    ebitda_margin: Optional[float] = None
    sector_margin: Optional[float] = None
    margin_drifting: bool = False
    da_pct_revenue: Optional[float] = None
    capex_pct_revenue: Optional[float] = None
    nwc_pct_delta_revenue: Optional[float] = None
    tax_rate: Optional[float] = None


@dataclass
class WACCInputs:
    risk_free: float
    beta: float
    equity_risk_premium: float
    cost_of_equity: float
    cost_of_debt: float          # pre-tax
    cost_of_debt_estimated: bool
    tax_rate: float
    market_cap: float
    total_debt: float
    wacc: float
    floor: float = 0.06
    cap: float = 0.15


@dataclass
class ForecastYear:
    year: int
    revenue: float
    growth: float
    ebitda: float
    ebitda_margin: float
    da: float
    ebit: float
    nopat: float
    capex: float
    nwc_change: float
    ufcf: float


@dataclass
class DCFResult:
    forecast: List[ForecastYear]
    assumptions: ForecastAssumptions
    wacc_inputs: WACCInputs
    pv_fcf: float
    tv_gordon: float
    tv_exit: float
    exit_multiple: float
    pv_tv_gordon: float
    pv_tv_exit: float
    ev_gordon: float
    ev_exit: float
    enterprise_value: float      # headline: average of the two TV methods
    net_debt: float
    equity_value: float
    implied_price: float
    current_price: float
    upside: float                # (implied / current) - 1
    sensitivity: Dict[str, object] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Building blocks (unit-tested)
# ---------------------------------------------------------------------------

def compute_cagr(first: float, last: float, years: int) -> Optional[float]:
    if first is None or last is None or first <= 0 or last <= 0 or years <= 0:
        return None
    return (last / first) ** (1.0 / years) - 1.0


def compute_wacc(risk_free: float, beta: float, market_cap: float,
                 total_debt: float, cost_of_debt: float, tax_rate: float,
                 erp: float = EQUITY_RISK_PREMIUM,
                 floor: float = 0.06, cap: float = 0.15) -> Tuple[float, float]:
    """Returns (wacc, cost_of_equity). CAPM equity + after-tax debt, clamped."""
    coe = risk_free + beta * erp
    total = market_cap + max(total_debt, 0.0)
    if total <= 0:
        return max(floor, min(cap, coe)), coe
    we, wd = market_cap / total, max(total_debt, 0.0) / total
    wacc = we * coe + wd * cost_of_debt * (1 - tax_rate)
    return max(floor, min(cap, wacc)), coe


def gordon_terminal_value(final_fcf: float, wacc: float, growth: float) -> float:
    if wacc <= growth:
        raise ValueError("WACC must exceed terminal growth for Gordon Growth.")
    return final_fcf * (1 + growth) / (wacc - growth)


def _hist_avg_ratio(snap: CompanySnapshot, num: str, den: str,
                    n: int = 3, absolute: bool = False) -> Optional[float]:
    """Average of num/den over the last n fiscal years."""
    ratios = []
    for p in snap.fiscal_periods[-n:]:
        a, b = snap.get(p, num), snap.get(p, den)
        if a is not None and b:
            r = a / b
            ratios.append(abs(r) if absolute else r)
    return sum(ratios) / len(ratios) if ratios else None


# ---------------------------------------------------------------------------
# Operating forecast (shared with the LBO)
# ---------------------------------------------------------------------------

def build_forecast(snap: CompanySnapshot,
                   a: ForecastAssumptions) -> List[ForecastYear]:
    fy = snap.fiscal_periods
    base_rev = snap.get(TTM, "revenue")
    if not base_rev:
        raise ValueError(f"No revenue data for {snap.ticker}; cannot forecast.")

    # Starting growth: 3-year historical CAGR, capped.
    revs = [snap.get(p, "revenue") for p in fy]
    revs = [r for r in revs if r]
    cagr = compute_cagr(revs[0], revs[-1], len(revs) - 1) if len(revs) >= 2 else None
    if a.start_growth is None:
        start = cagr if cagr is not None else a.terminal_growth
        a.start_growth = min(start, a.start_growth_cap)

    # EBITDA margin: 3yr historical average, drifting toward sector median
    # by 50bps/yr only when the gap is extreme.
    stats = sector_stats(snap.sector)
    hist_margin = _hist_avg_ratio(snap, "ebitda", "revenue")
    ttm_rev, ttm_ebitda = snap.get(TTM, "revenue"), snap.get(TTM, "ebitda")
    if hist_margin is None and ttm_rev and ttm_ebitda is not None:
        hist_margin = ttm_ebitda / ttm_rev
    if hist_margin is None:
        hist_margin = stats["ebitda_margin"]
    if a.ebitda_margin is None:
        a.ebitda_margin = hist_margin
    a.sector_margin = stats["ebitda_margin"]
    a.margin_drifting = abs(a.ebitda_margin - a.sector_margin) > a.extreme_margin_gap

    if a.da_pct_revenue is None:
        a.da_pct_revenue = _hist_avg_ratio(snap, "da", "revenue", absolute=True) or 0.04
    if a.capex_pct_revenue is None:
        a.capex_pct_revenue = _hist_avg_ratio(snap, "capex", "revenue",
                                              absolute=True) or 0.04

    # NWC investment as a share of incremental revenue (clamped: this line is
    # noisy in filings and only needs to be directionally right).
    if a.nwc_pct_delta_revenue is None:
        ratios = []
        for prev, cur in zip(fy, fy[1:]):
            drev = (snap.get(cur, "revenue") or 0) - (snap.get(prev, "revenue") or 0)
            nwc = snap.get(cur, "nwc_change")
            if nwc is not None and abs(drev) > 1e-9:
                ratios.append(-nwc / drev)   # CF sign: negative = cash used
        r = sum(ratios) / len(ratios) if ratios else 0.02
        a.nwc_pct_delta_revenue = max(0.0, min(0.25, r))

    if a.tax_rate is None:
        tax, pretax = snap.get(TTM, "tax_provision"), snap.get(TTM, "pretax_income")
        rate = tax / pretax if tax is not None and pretax and pretax > 0 else 0.21
        a.tax_rate = max(a.tax_rate_floor, min(a.tax_rate_cap, rate))

    years: List[ForecastYear] = []
    rev_prev = base_rev
    n = max(a.years, 1)
    for t in range(1, n + 1):
        frac = (t - 1) / (n - 1) if n > 1 else 1.0
        growth = a.start_growth + (a.terminal_growth - a.start_growth) * frac
        revenue = rev_prev * (1 + growth)

        margin = a.ebitda_margin
        if a.margin_drifting:
            step = a.margin_drift_per_year * t
            if margin > a.sector_margin:
                margin = max(a.sector_margin, margin - step)
            else:
                margin = min(a.sector_margin, margin + step)

        ebitda = revenue * margin
        da = revenue * a.da_pct_revenue
        ebit = ebitda - da
        nopat = ebit * (1 - a.tax_rate)
        capex = revenue * a.capex_pct_revenue
        nwc_change = (revenue - rev_prev) * a.nwc_pct_delta_revenue
        ufcf = nopat + da - capex - nwc_change
        years.append(ForecastYear(t, revenue, growth, ebitda, margin, da, ebit,
                                  nopat, capex, nwc_change, ufcf))
        rev_prev = revenue
    return years


# ---------------------------------------------------------------------------
# DCF valuation
# ---------------------------------------------------------------------------

def build_wacc(snap: CompanySnapshot, tax_rate: float,
               erp: float = EQUITY_RISK_PREMIUM) -> WACCInputs:
    rf, beta = snap.risk_free_rate, snap.beta
    debt = snap.get(TTM, "total_debt") or 0.0

    cod, cod_est = None, False
    for p in reversed(snap.periods):
        ie, d = snap.get(p, "interest_expense"), snap.get(p, "total_debt")
        if ie and d and d > 0:
            cod = abs(ie) / d
            break
    if cod is None:
        cod, cod_est = rf + 0.015, True      # proxy: risk-free + 150bps spread
    cod = max(0.02, min(0.12, cod))

    wacc, coe = compute_wacc(rf, beta, snap.market_cap, debt, cod, tax_rate, erp)
    return WACCInputs(risk_free=rf, beta=beta, equity_risk_premium=erp,
                      cost_of_equity=coe, cost_of_debt=cod,
                      cost_of_debt_estimated=cod_est, tax_rate=tax_rate,
                      market_cap=snap.market_cap, total_debt=debt, wacc=wacc)


def _value_at(forecast: List[ForecastYear], wacc: float, growth: float,
              exit_multiple: float) -> Tuple[float, float, float, float, float]:
    """Returns (pv_fcf, tv_gordon, tv_exit, pv_tv_gordon, pv_tv_exit)."""
    n = len(forecast)
    pv_fcf = sum(y.ufcf / (1 + wacc) ** y.year for y in forecast)
    tv_g = gordon_terminal_value(forecast[-1].ufcf, wacc, growth)
    tv_x = forecast[-1].ebitda * exit_multiple
    disc = (1 + wacc) ** n
    return pv_fcf, tv_g, tv_x, tv_g / disc, tv_x / disc


def run_dcf(snap: CompanySnapshot,
            assumptions: Optional[ForecastAssumptions] = None) -> DCFResult:
    a = assumptions or ForecastAssumptions()
    forecast = build_forecast(snap, a)
    w = build_wacc(snap, a.tax_rate)

    # Keep Gordon Growth well-defined even at the WACC floor.
    growth = min(a.terminal_growth, w.wacc - 0.005)
    exit_mult = sector_stats(snap.sector)["ev_ebitda"]

    pv_fcf, tv_g, tv_x, pv_tv_g, pv_tv_x = _value_at(forecast, w.wacc, growth,
                                                     exit_mult)
    ev_g, ev_x = pv_fcf + pv_tv_g, pv_fcf + pv_tv_x
    ev = (ev_g + ev_x) / 2
    net_debt = snap.net_debt
    equity = ev - net_debt
    implied = equity / snap.shares if snap.shares else float("nan")
    upside = implied / snap.price - 1 if snap.price else float("nan")

    # Sensitivity: implied share price across WACC ±1.5% x growth ±1.0%.
    wacc_axis = [round(w.wacc + d, 6) for d in (-0.015, -0.0075, 0.0, 0.0075, 0.015)]
    g_axis = [round(growth + d, 6) for d in (-0.01, -0.005, 0.0, 0.005, 0.01)]
    grid: List[List[Optional[float]]] = []
    for gw in wacc_axis:
        row: List[Optional[float]] = []
        for gg in g_axis:
            if gw - gg < 0.005 or gw <= 0:
                row.append(None)
                continue
            p, _, _, ptg, ptx = _value_at(forecast, gw, gg, exit_mult)
            eq = p + (ptg + ptx) / 2 - net_debt
            row.append(eq / snap.shares if snap.shares else None)
        grid.append(row)

    return DCFResult(
        forecast=forecast, assumptions=a, wacc_inputs=w, pv_fcf=pv_fcf,
        tv_gordon=tv_g, tv_exit=tv_x, exit_multiple=exit_mult,
        pv_tv_gordon=pv_tv_g, pv_tv_exit=pv_tv_x, ev_gordon=ev_g, ev_exit=ev_x,
        enterprise_value=ev, net_debt=net_debt, equity_value=equity,
        implied_price=implied, current_price=snap.price, upside=upside,
        sensitivity={"wacc_axis": wacc_axis, "growth_axis": g_axis, "grid": grid},
    )


# ---------------------------------------------------------------------------
# Monte Carlo
# ---------------------------------------------------------------------------

@dataclass
class MonteCarloResult:
    draws: int
    p5: float
    p25: float
    p50: float
    p75: float
    p95: float
    mean: float
    prob_undervalued: float          # P(implied > current price)
    histogram: List[int]             # bucket counts across [p5, p95]
    hist_lo: float
    hist_hi: float
    seed: int


def _percentile(sorted_vals: List[float], q: float) -> float:
    """Linear-interpolated percentile on pre-sorted values, q in [0, 1]."""
    if not sorted_vals:
        return float("nan")
    idx = q * (len(sorted_vals) - 1)
    lo = int(math.floor(idx))
    hi = min(lo + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (idx - lo)


def run_monte_carlo(snap: CompanySnapshot, base: DCFResult,
                    draws: int = 4000, seed: int = 7,
                    buckets: int = 40) -> MonteCarloResult:
    """Resample the four drivers that matter — starting growth, EBITDA margin,
    WACC, and terminal assumptions — and reprice the DCF on each draw.

    Spreads are deliberately simple and stated: growth ±3pts, margin ±2pts,
    WACC ±1pt, exit multiple ±15%, terminal g ±50bps (all 1 std dev).
    """
    rng = random.Random(seed)
    a0, w = base.assumptions, base.wacc_inputs
    prices: List[float] = []
    for _ in range(draws):
        a = replace(
            a0,
            start_growth=rng.gauss(a0.start_growth or 0.0, 0.03),
            ebitda_margin=max(0.01, rng.gauss(a0.ebitda_margin or 0.10, 0.02)),
        )
        wacc = min(0.18, max(0.05, rng.gauss(w.wacc, 0.01)))
        g = min(wacc - 0.005,
                max(0.0, rng.gauss(a0.terminal_growth, 0.005)))
        xm = max(2.0, rng.gauss(base.exit_multiple, base.exit_multiple * 0.15))
        forecast = build_forecast(snap, a)
        pv, _, _, ptg, ptx = _value_at(forecast, wacc, g, xm)
        eq = pv + (ptg + ptx) / 2 - snap.net_debt
        if snap.shares:
            prices.append(eq / snap.shares)

    prices.sort()
    p5, p95 = _percentile(prices, 0.05), _percentile(prices, 0.95)
    hist = [0] * buckets
    if p95 > p5:
        for p in prices:
            if p5 <= p <= p95:
                hist[min(buckets - 1, int((p - p5) / (p95 - p5) * buckets))] += 1
    under = sum(1 for p in prices if p > snap.price) / len(prices) if prices else 0.0
    return MonteCarloResult(
        draws=len(prices), p5=p5, p25=_percentile(prices, 0.25),
        p50=_percentile(prices, 0.50), p75=_percentile(prices, 0.75),
        p95=p95, mean=sum(prices) / len(prices) if prices else float("nan"),
        prob_undervalued=under, histogram=hist, hist_lo=p5, hist_hi=p95,
        seed=seed)

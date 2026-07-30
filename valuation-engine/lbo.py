"""LBO model: sources & uses, year-by-year debt schedule, IRR/MOIC verdict.

Reuses the DCF operating forecast so both models share one business plan.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from data import TTM, CompanySnapshot
from dcf import ForecastAssumptions, ForecastYear, build_forecast

SOFR_DEFAULT = 0.043   # overridable via --sofr


@dataclass
class LBOAssumptions:
    hold_years: int = 5
    senior_leverage: float = 4.0        # x TTM EBITDA
    mezz_leverage: float = 1.0          # x TTM EBITDA
    sofr: float = SOFR_DEFAULT
    senior_spread: float = 0.035        # SOFR + 350
    mezz_rate: float = 0.11
    fee_pct: float = 0.03               # transaction fees, % of EV
    senior_amort_pct: float = 0.05      # mandatory amortization per year
    exit_multiple: Optional[float] = None   # default: entry EV/EBITDA
    tax_rate: float = 0.21              # synced with the DCF at run time

    @property
    def senior_rate(self) -> float:
        return self.sofr + self.senior_spread

    @property
    def total_leverage(self) -> float:
        return self.senior_leverage + self.mezz_leverage


@dataclass
class DebtYear:
    year: int
    senior_begin: float
    mezz_begin: float
    interest_senior: float
    interest_mezz: float
    taxes: float
    fcf_available: float       # cash generated before any debt paydown
    mandatory_amort: float
    sweep_senior: float
    sweep_mezz: float
    senior_end: float
    mezz_end: float
    cash_end: float


@dataclass
class LBOResult:
    assumptions: LBOAssumptions
    forecast: List[ForecastYear]
    entry_ev: float
    entry_ebitda: float
    entry_multiple: float
    fees: float
    senior_debt: float
    mezz_debt: float
    sponsor_equity: float
    schedule: List[DebtYear]
    exit_multiple: float
    exit_ebitda: float
    exit_ev: float
    exit_net_debt: float
    exit_equity: float
    irr: float
    moic: float
    verdict: str
    sensitivity: Dict[str, object] = field(default_factory=dict)


def compute_irr(cash_flows: List[float], lo: float = -0.99,
                hi: float = 10.0, tol: float = 1e-8) -> Optional[float]:
    """IRR by bisection. cash_flows[0] is the (negative) initial outlay."""
    def npv(rate: float) -> float:
        return sum(cf / (1 + rate) ** t for t, cf in enumerate(cash_flows))

    f_lo, f_hi = npv(lo), npv(hi)
    if f_lo * f_hi > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        f_mid = npv(mid)
        if abs(f_mid) < tol:
            return mid
        if f_lo * f_mid < 0:
            hi = mid
        else:
            lo, f_lo = mid, f_mid
    return (lo + hi) / 2


def build_debt_schedule(forecast: List[ForecastYear], senior0: float,
                        mezz0: float, a: LBOAssumptions) -> List[DebtYear]:
    """Interest on beginning balances; 5%/yr mandatory senior amortization,
    then a 100% cash sweep (senior first, then mezz). Excess cash accrues."""
    schedule: List[DebtYear] = []
    senior, mezz, cash = senior0, mezz0, 0.0
    for y in forecast[:a.hold_years]:
        int_sr = senior * a.senior_rate
        int_mz = mezz * a.mezz_rate
        taxable = y.ebit - int_sr - int_mz
        taxes = max(0.0, taxable * a.tax_rate)
        fcf = y.ebitda - y.capex - y.nwc_change - int_sr - int_mz - taxes

        # Pool prior cash with this year's FCF; a shortfall below zero is
        # simply carried as zero cash (no revolver modeled).
        available = max(0.0, cash + fcf)

        mand = min(senior, senior0 * a.senior_amort_pct, available)
        senior -= mand
        available -= mand

        sweep_sr = min(senior, available)
        senior -= sweep_sr
        available -= sweep_sr

        sweep_mz = min(mezz, available)
        mezz -= sweep_mz
        available -= sweep_mz

        cash = available
        schedule.append(DebtYear(
            year=y.year, senior_begin=senior + sweep_sr + mand,
            mezz_begin=mezz + sweep_mz, interest_senior=int_sr,
            interest_mezz=int_mz, taxes=taxes, fcf_available=fcf,
            mandatory_amort=mand, sweep_senior=sweep_sr, sweep_mezz=sweep_mz,
            senior_end=senior, mezz_end=mezz, cash_end=cash))
    return schedule


def _verdict(irr: float) -> str:
    if irr > 0.20:
        return "Strong LBO candidate"
    if irr >= 0.15:
        return "Viable"
    return "Pass"


def _run_once(forecast: List[ForecastYear], entry_ev: float,
              entry_ebitda: float, a: LBOAssumptions):
    senior0 = a.senior_leverage * entry_ebitda
    mezz0 = a.mezz_leverage * entry_ebitda
    fees = a.fee_pct * entry_ev
    equity0 = max(entry_ev + fees - senior0 - mezz0, 1e-9)

    schedule = build_debt_schedule(forecast, senior0, mezz0, a)
    last = schedule[-1]
    exit_mult = a.exit_multiple if a.exit_multiple is not None \
        else entry_ev / entry_ebitda
    exit_ebitda = forecast[min(a.hold_years, len(forecast)) - 1].ebitda
    exit_ev = exit_mult * exit_ebitda
    exit_net_debt = last.senior_end + last.mezz_end - last.cash_end
    exit_equity = max(0.0, exit_ev - exit_net_debt)

    flows = [-equity0] + [0.0] * (len(schedule) - 1) + [exit_equity]
    irr = compute_irr(flows)
    irr = irr if irr is not None else -1.0
    moic = exit_equity / equity0
    return (fees, senior0, mezz0, equity0, schedule, exit_mult, exit_ebitda,
            exit_ev, exit_net_debt, exit_equity, irr, moic)


def run_lbo(snap: CompanySnapshot,
            assumptions: Optional[LBOAssumptions] = None,
            forecast_assumptions: Optional[ForecastAssumptions] = None,
            forecast: Optional[List[ForecastYear]] = None) -> LBOResult:
    a = assumptions or LBOAssumptions()
    fa = forecast_assumptions or ForecastAssumptions(years=a.hold_years)
    if forecast is None:
        forecast = build_forecast(snap, fa)
    if fa.tax_rate is not None:
        a.tax_rate = fa.tax_rate

    entry_ev = snap.enterprise_value
    entry_ebitda = snap.get(TTM, "ebitda")
    if not entry_ebitda or entry_ebitda <= 0:
        raise ValueError(f"{snap.ticker}: TTM EBITDA unavailable or negative; "
                         "cannot run an LBO.")

    (fees, senior0, mezz0, equity0, schedule, exit_mult, exit_ebitda, exit_ev,
     exit_net_debt, exit_equity, irr, moic) = _run_once(forecast, entry_ev,
                                                        entry_ebitda, a)

    # Sensitivity: IRR across exit multiple (±2.0x) x total leverage (±1.0x),
    # holding the senior/mezz mix ratio constant.
    exit_axis = [round(exit_mult + d, 2) for d in (-2.0, -1.0, 0.0, 1.0, 2.0)]
    lev_axis = [round(a.total_leverage + d, 2) for d in (-1.0, -0.5, 0.0, 0.5, 1.0)]
    mix = a.senior_leverage / a.total_leverage if a.total_leverage else 1.0
    grid: List[List[Optional[float]]] = []
    for lev in lev_axis:
        row: List[Optional[float]] = []
        for xm in exit_axis:
            if xm <= 0 or lev < 0:
                row.append(None)
                continue
            trial = LBOAssumptions(
                hold_years=a.hold_years, senior_leverage=lev * mix,
                mezz_leverage=lev * (1 - mix), sofr=a.sofr,
                senior_spread=a.senior_spread, mezz_rate=a.mezz_rate,
                fee_pct=a.fee_pct, senior_amort_pct=a.senior_amort_pct,
                exit_multiple=xm, tax_rate=a.tax_rate)
            try:
                row.append(_run_once(forecast, entry_ev, entry_ebitda, trial)[10])
            except (ValueError, ZeroDivisionError):
                row.append(None)
        grid.append(row)

    return LBOResult(
        assumptions=a, forecast=forecast[:a.hold_years], entry_ev=entry_ev,
        entry_ebitda=entry_ebitda, entry_multiple=entry_ev / entry_ebitda,
        fees=fees, senior_debt=senior0, mezz_debt=mezz0, sponsor_equity=equity0,
        schedule=schedule, exit_multiple=exit_mult, exit_ebitda=exit_ebitda,
        exit_ev=exit_ev, exit_net_debt=exit_net_debt, exit_equity=exit_equity,
        irr=irr, moic=moic, verdict=_verdict(irr),
        sensitivity={"exit_axis": exit_axis, "leverage_axis": lev_axis,
                     "grid": grid},
    )

"""Core math tests with hand-calculated fixtures. No network access needed."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dcf import (ForecastYear, compute_cagr, compute_wacc,
                 gordon_terminal_value)
from lbo import LBOAssumptions, build_debt_schedule, compute_irr


# ---------------------------------------------------------------------------
# WACC
# ---------------------------------------------------------------------------

class TestWACC:
    def test_hand_calculated(self):
        # CoE = 4% + 1.2*5% = 10%; weights E=800/1000, D=200/1000
        # after-tax CoD = 6% * (1-25%) = 4.5%
        # WACC = 0.8*10% + 0.2*4.5% = 8.9%
        wacc, coe = compute_wacc(risk_free=0.04, beta=1.2, market_cap=800.0,
                                 total_debt=200.0, cost_of_debt=0.06,
                                 tax_rate=0.25)
        assert coe == pytest.approx(0.10)
        assert wacc == pytest.approx(0.089)

    def test_all_equity_firm(self):
        wacc, coe = compute_wacc(0.04, 1.0, 1000.0, 0.0, 0.06, 0.21)
        assert wacc == pytest.approx(coe) == pytest.approx(0.09)

    def test_floor_applied(self):
        # CoE = 3% + 0.2*5% = 4% -> below the 6% floor
        wacc, _ = compute_wacc(0.03, 0.2, 1000.0, 0.0, 0.03, 0.21)
        assert wacc == 0.06

    def test_cap_applied(self):
        # CoE = 5% + 3.0*5% = 20% -> above the 15% cap
        wacc, _ = compute_wacc(0.05, 3.0, 1000.0, 0.0, 0.06, 0.21)
        assert wacc == 0.15


# ---------------------------------------------------------------------------
# IRR
# ---------------------------------------------------------------------------

class TestIRR:
    def test_simple_double_in_five_years(self):
        # 2.0x over 5 years -> IRR = 2^(1/5) - 1 = 14.87%
        irr = compute_irr([-100, 0, 0, 0, 0, 200])
        assert irr == pytest.approx(2 ** 0.2 - 1, abs=1e-6)

    def test_annuity(self):
        # -1000 then 5x300: NPV=0 at r where 300*annuity(5,r)=1000 -> 15.2382%
        irr = compute_irr([-1000, 300, 300, 300, 300, 300])
        assert irr == pytest.approx(0.152382, abs=1e-4)

    def test_severe_loss(self):
        # Recover 10 on 100 after 5 years: IRR = 0.1^(1/5) - 1 = -36.90%
        irr = compute_irr([-100, 0, 0, 0, 0, 10])
        assert irr == pytest.approx(0.1 ** 0.2 - 1, abs=1e-6)

    def test_no_sign_change_returns_none(self):
        assert compute_irr([100, 100]) is None

    def test_npv_zero_at_solution(self):
        flows = [-250.0, 40.0, 55.0, 70.0, 85.0, 300.0]
        irr = compute_irr(flows)
        npv = sum(cf / (1 + irr) ** t for t, cf in enumerate(flows))
        assert npv == pytest.approx(0.0, abs=1e-5)


# ---------------------------------------------------------------------------
# Terminal value
# ---------------------------------------------------------------------------

class TestTerminalValue:
    def test_hand_calculated(self):
        # 100 * 1.025 / (0.09 - 0.025) = 102.5 / 0.065 = 1576.923...
        tv = gordon_terminal_value(100.0, 0.09, 0.025)
        assert tv == pytest.approx(102.5 / 0.065)

    def test_growth_must_be_below_wacc(self):
        with pytest.raises(ValueError):
            gordon_terminal_value(100.0, 0.05, 0.05)

    def test_zero_growth(self):
        assert gordon_terminal_value(80.0, 0.10, 0.0) == pytest.approx(800.0)


class TestCAGR:
    def test_hand_calculated(self):
        # 100 -> 133.1 over 3 years = 10%
        assert compute_cagr(100.0, 133.1, 3) == pytest.approx(0.10, abs=1e-9)

    def test_invalid_inputs(self):
        assert compute_cagr(0.0, 100.0, 3) is None
        assert compute_cagr(100.0, -5.0, 3) is None


# ---------------------------------------------------------------------------
# Debt schedule
# ---------------------------------------------------------------------------

def _flat_year(year: int, ebitda: float, capex: float, ebit: float) -> ForecastYear:
    return ForecastYear(year=year, revenue=1000.0, growth=0.0, ebitda=ebitda,
                        ebitda_margin=ebitda / 1000.0, da=ebitda - ebit,
                        ebit=ebit, nopat=ebit * 0.75, capex=capex,
                        nwc_change=0.0, ufcf=0.0)


class TestDebtSchedule:
    def make_assumptions(self) -> LBOAssumptions:
        # senior rate = 4% SOFR + 4% spread = 8%; mezz 12%; tax 25%
        return LBOAssumptions(hold_years=2, senior_leverage=4.0,
                              mezz_leverage=1.0, sofr=0.04, senior_spread=0.04,
                              mezz_rate=0.12, senior_amort_pct=0.05,
                              tax_rate=0.25)

    def test_year_one_hand_calculated(self):
        # EBITDA 200, capex 40, EBIT 180 (D&A 20). Senior 400 @8%, mezz 100 @12%.
        # Interest = 32 + 12 = 44. Taxable = 180 - 44 = 136 -> taxes 34.
        # FCF = 200 - 40 - 44 - 34 = 82.
        # Mandatory amort = 5% * 400 = 20; sweep to senior = 62.
        # Senior end = 400 - 20 - 62 = 318; mezz untouched = 100.
        a = self.make_assumptions()
        forecast = [_flat_year(1, 200.0, 40.0, 180.0),
                    _flat_year(2, 200.0, 40.0, 180.0)]
        sched = build_debt_schedule(forecast, 400.0, 100.0, a)
        y1 = sched[0]
        assert y1.interest_senior == pytest.approx(32.0)
        assert y1.interest_mezz == pytest.approx(12.0)
        assert y1.taxes == pytest.approx(34.0)
        assert y1.fcf_available == pytest.approx(82.0)
        assert y1.mandatory_amort == pytest.approx(20.0)
        assert y1.sweep_senior == pytest.approx(62.0)
        assert y1.sweep_mezz == 0.0
        assert y1.senior_end == pytest.approx(318.0)
        assert y1.mezz_end == pytest.approx(100.0)
        assert y1.cash_end == 0.0

    def test_year_two_interest_on_lower_balance(self):
        a = self.make_assumptions()
        forecast = [_flat_year(1, 200.0, 40.0, 180.0),
                    _flat_year(2, 200.0, 40.0, 180.0)]
        sched = build_debt_schedule(forecast, 400.0, 100.0, a)
        y2 = sched[1]
        # Senior begins at 318 -> interest 25.44; mezz still 12.
        assert y2.senior_begin == pytest.approx(318.0)
        assert y2.interest_senior == pytest.approx(318.0 * 0.08)

    def test_full_payoff_accumulates_cash(self):
        # Tiny debt, huge FCF: everything is repaid and cash builds up.
        a = self.make_assumptions()
        forecast = [_flat_year(1, 500.0, 10.0, 480.0)]
        sched = build_debt_schedule(forecast, 50.0, 20.0, a)
        y1 = sched[0]
        assert y1.senior_end == 0.0
        assert y1.mezz_end == 0.0
        assert y1.cash_end > 0.0
        # Conservation: FCF = paydowns + ending cash
        paid = y1.mandatory_amort + y1.sweep_senior + y1.sweep_mezz
        assert y1.fcf_available == pytest.approx(paid + y1.cash_end)

    def test_negative_fcf_pays_nothing(self):
        # Interest exceeds EBITDA: no paydown, balances unchanged, no cash.
        a = self.make_assumptions()
        forecast = [_flat_year(1, 20.0, 10.0, 15.0)]
        sched = build_debt_schedule(forecast, 400.0, 100.0, a)
        y1 = sched[0]
        assert y1.fcf_available < 0
        assert y1.mandatory_amort == 0.0
        assert y1.senior_end == 400.0
        assert y1.mezz_end == 100.0
        assert y1.cash_end == 0.0

    def test_balances_never_negative(self):
        a = self.make_assumptions()
        forecast = [_flat_year(t, 300.0, 20.0, 280.0) for t in range(1, 3)]
        sched = build_debt_schedule(forecast, 100.0, 30.0, a)
        for d in sched:
            assert d.senior_end >= 0
            assert d.mezz_end >= 0
            assert d.cash_end >= 0


# ---------------------------------------------------------------------------
# Monte Carlo percentiles
# ---------------------------------------------------------------------------

from dcf import _percentile  # noqa: E402


class TestPercentile:
    def test_median_odd(self):
        assert _percentile([1.0, 2.0, 3.0], 0.5) == pytest.approx(2.0)

    def test_interpolation(self):
        # P25 of [10, 20, 30, 40]: idx = 0.25*3 = 0.75 -> 10 + 0.75*10 = 17.5
        assert _percentile([10.0, 20.0, 30.0, 40.0], 0.25) == pytest.approx(17.5)

    def test_extremes(self):
        vals = [5.0, 7.0, 11.0]
        assert _percentile(vals, 0.0) == 5.0
        assert _percentile(vals, 1.0) == 11.0

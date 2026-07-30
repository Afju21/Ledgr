"""Data layer: pulls, normalizes, and caches company fundamentals from yfinance.

All numbers are stored in a plain-JSON snapshot per ticker (24h TTL) so repeat
runs are instant. Any value that had to be estimated from related line items
is recorded in ``estimated`` and flagged with an asterisk in the report.
"""
from __future__ import annotations

import json
import math
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional

import yfinance as yf

CACHE_DIR = Path(__file__).parent / ".cache"
CACHE_TTL_SECONDS = 24 * 3600

TTM = "TTM"

# Canonical line items we extract per period. Flow items are summed over the
# trailing 4 quarters for TTM; stock items use the latest quarterly balance.
FLOW_ITEMS = {
    "revenue": ["Total Revenue", "Operating Revenue"],
    "ebitda": ["EBITDA", "Normalized EBITDA"],
    "ebit": ["Operating Income", "Total Operating Income As Reported", "EBIT"],
    "da": ["Depreciation And Amortization", "Depreciation Amortization Depletion",
           "Reconciled Depreciation"],
    "capex": ["Capital Expenditure"],
    "nwc_change": ["Change In Working Capital"],
    "net_income": ["Net Income", "Net Income Common Stockholders"],
    "ocf": ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"],
    "fcf": ["Free Cash Flow"],
    "interest_expense": ["Interest Expense", "Interest Expense Non Operating"],
    "tax_provision": ["Tax Provision"],
    "pretax_income": ["Pretax Income"],
}
STOCK_ITEMS = {
    "total_debt": ["Total Debt"],
    "cash": ["Cash Cash Equivalents And Short Term Investments",
             "Cash And Cash Equivalents"],
}

# Which yfinance statement each canonical item lives in.
_INCOME = {"revenue", "ebitda", "ebit", "net_income", "interest_expense",
           "tax_provision", "pretax_income"}
_CASHFLOW = {"da", "capex", "nwc_change", "ocf", "fcf"}
_BALANCE = {"total_debt", "cash"}


@dataclass
class CompanySnapshot:
    """Normalized fundamentals for one company, JSON-serializable."""
    ticker: str
    name: str
    sector: str
    industry: str
    currency: str
    price: float
    market_cap: float
    shares: float
    beta: float
    risk_free_rate: float          # decimal, e.g. 0.046
    periods: List[str] = field(default_factory=list)   # oldest -> newest, then TTM
    financials: Dict[str, Dict[str, Optional[float]]] = field(default_factory=dict)
    estimated: Dict[str, List[str]] = field(default_factory=dict)  # period -> [items]
    fetched_at: float = 0.0

    def get(self, period: str, item: str) -> Optional[float]:
        return self.financials.get(period, {}).get(item)

    def is_estimated(self, period: str, item: str) -> bool:
        return item in self.estimated.get(period, [])

    @property
    def fiscal_periods(self) -> List[str]:
        return [p for p in self.periods if p != TTM]

    @property
    def net_debt(self) -> float:
        f = self.financials.get(TTM, {})
        return (f.get("total_debt") or 0.0) - (f.get("cash") or 0.0)

    @property
    def enterprise_value(self) -> float:
        return self.market_cap + self.net_debt


@dataclass
class PeerSnapshot:
    """Lightweight multiples snapshot for a comps peer."""
    ticker: str
    name: str
    market_cap: Optional[float]
    ev: Optional[float]
    revenue: Optional[float]
    ebitda: Optional[float]
    net_income: Optional[float]
    fcf: Optional[float]
    fetched_at: float = 0.0

    def multiple(self, kind: str) -> Optional[float]:
        try:
            if kind == "ev_ebitda" and self.ev and self.ebitda and self.ebitda > 0:
                return self.ev / self.ebitda
            if kind == "ev_revenue" and self.ev and self.revenue and self.revenue > 0:
                return self.ev / self.revenue
            if kind == "pe" and self.market_cap and self.net_income and self.net_income > 0:
                return self.market_cap / self.net_income
            if kind == "fcf_yield" and self.market_cap and self.fcf and self.market_cap > 0:
                return self.fcf / self.market_cap
        except ZeroDivisionError:
            pass
        return None


# ---------------------------------------------------------------------------
# Cache helpers
# ---------------------------------------------------------------------------

def _cache_path(key: str) -> Path:
    CACHE_DIR.mkdir(exist_ok=True)
    return CACHE_DIR / f"{key.upper().replace('^', '_IDX_')}.json"


def _cache_load(key: str) -> Optional[dict]:
    p = _cache_path(key)
    if not p.exists():
        return None
    try:
        raw = json.loads(p.read_text())
    except (json.JSONDecodeError, OSError):
        return None
    if time.time() - raw.get("fetched_at", 0) > CACHE_TTL_SECONDS:
        return None
    return raw


def _cache_save(key: str, payload: dict) -> None:
    _cache_path(key).write_text(json.dumps(payload, indent=1))


# ---------------------------------------------------------------------------
# Extraction helpers
# ---------------------------------------------------------------------------

def _row(df, names: List[str], col) -> Optional[float]:
    """First non-NaN value among candidate row names for a given column."""
    if df is None or getattr(df, "empty", True):
        return None
    for n in names:
        if n in df.index:
            v = df.loc[n, col]
            try:
                v = float(v)
            except (TypeError, ValueError):
                continue
            if not math.isnan(v):
                return v
    return None


def _sum_quarters(df, names: List[str], cols) -> Optional[float]:
    vals = [_row(df, names, c) for c in cols]
    vals = [v for v in vals if v is not None]
    if len(vals) < 4:      # need a full trailing year
        return None
    return float(sum(vals[:4]))


def _apply_estimates(fin: Dict[str, Optional[float]], flagged: List[str]) -> None:
    """Fill missing items from related ones; record what was estimated."""
    def est(item: str, value: Optional[float]) -> None:
        if fin.get(item) is None and value is not None and not math.isnan(value):
            fin[item] = float(value)
            flagged.append(item)

    ebit, da = fin.get("ebit"), fin.get("da")
    if ebit is not None and da is not None:
        est("ebitda", ebit + da)
    if fin.get("ebitda") is not None and da is not None:
        est("ebit", fin["ebitda"] - da)
    if fin.get("ebitda") is not None and ebit is not None:
        est("da", fin["ebitda"] - ebit)
    ocf, capex = fin.get("ocf"), fin.get("capex")
    if ocf is not None and capex is not None:
        # yfinance reports capex as a negative outflow
        est("fcf", ocf + min(capex, -abs(capex)))
    if fin.get("pretax_income") is None and fin.get("net_income") is not None \
            and fin.get("tax_provision") is not None:
        est("pretax_income", fin["net_income"] + fin["tax_provision"])
    est("nwc_change", 0.0)


# ---------------------------------------------------------------------------
# Public fetchers
# ---------------------------------------------------------------------------

def fetch_risk_free_rate() -> float:
    """10-year Treasury yield via ^TNX (quoted in percent, e.g. 4.62)."""
    cached = _cache_load("^TNX")
    if cached:
        return cached["rate"]
    try:
        px = float(yf.Ticker("^TNX").fast_info["lastPrice"])
        rate = px / 100.0
    except Exception:
        rate = 0.042  # fallback long-run assumption
    _cache_save("^TNX", {"rate": rate, "fetched_at": time.time()})
    return rate


def fetch_company(ticker: str, use_cache: bool = True) -> CompanySnapshot:
    ticker = ticker.upper()
    if use_cache:
        cached = _cache_load(ticker)
        if cached and cached.get("kind") == "company":
            cached.pop("kind")
            return CompanySnapshot(**cached)

    t = yf.Ticker(ticker)
    info = t.info or {}
    if not info.get("regularMarketPrice") and not info.get("currentPrice"):
        raise ValueError(
            f"No market data found for '{ticker}'. Check the ticker symbol.")

    inc, bs, cf = t.income_stmt, t.balance_sheet, t.cashflow
    qinc, qbs, qcf = t.quarterly_income_stmt, t.quarterly_balance_sheet, t.quarterly_cashflow

    if inc is None or inc.empty:
        raise ValueError(f"No financial statements available for '{ticker}'.")

    # Fiscal-year columns, newest first in yfinance; keep up to 4, order oldest->newest
    fy_cols = sorted(inc.columns)[-4:]
    periods = [f"FY{c.year}" for c in fy_cols]

    financials: Dict[str, Dict[str, Optional[float]]] = {}
    estimated: Dict[str, List[str]] = {}

    def stmt_for(item: str, quarterly: bool):
        if item in _INCOME:
            return qinc if quarterly else inc
        if item in _CASHFLOW:
            return qcf if quarterly else cf
        return qbs if quarterly else bs

    for col, label in zip(fy_cols, periods):
        fin: Dict[str, Optional[float]] = {}
        for item, names in {**FLOW_ITEMS, **STOCK_ITEMS}.items():
            df = stmt_for(item, quarterly=False)
            fin[item] = _row(df, names, col) if (df is not None and not df.empty
                                                 and col in df.columns) else None
        flagged: List[str] = []
        _apply_estimates(fin, flagged)
        financials[label] = fin
        estimated[label] = flagged

    # TTM: sum trailing 4 quarters for flows; latest quarter for stocks.
    ttm: Dict[str, Optional[float]] = {}
    for item, names in FLOW_ITEMS.items():
        df = stmt_for(item, quarterly=True)
        cols = sorted(df.columns, reverse=True) if df is not None and not df.empty else []
        ttm[item] = _sum_quarters(df, names, cols)
    for item, names in STOCK_ITEMS.items():
        df = stmt_for(item, quarterly=True)
        if df is not None and not df.empty:
            latest = sorted(df.columns)[-1]
            ttm[item] = _row(df, names, latest)
        else:
            ttm[item] = None
    ttm_flagged: List[str] = []
    # Fall back to the latest fiscal year for anything the quarters didn't cover.
    latest_fy = financials[periods[-1]]
    for item, v in ttm.items():
        if v is None and latest_fy.get(item) is not None:
            ttm[item] = latest_fy[item]
            ttm_flagged.append(item)
    _apply_estimates(ttm, ttm_flagged)
    financials[TTM] = ttm
    estimated[TTM] = ttm_flagged

    fi = t.fast_info
    price = info.get("currentPrice") or info.get("regularMarketPrice") or fi["lastPrice"]
    shares = info.get("sharesOutstanding") or fi.get("shares") or 0.0
    mcap = info.get("marketCap") or fi.get("marketCap") or (price * shares)

    snap = CompanySnapshot(
        ticker=ticker,
        name=info.get("longName") or info.get("shortName") or ticker,
        sector=info.get("sector") or "Unknown",
        industry=info.get("industry") or "Unknown",
        currency=info.get("currency") or "USD",
        price=float(price),
        market_cap=float(mcap),
        shares=float(shares),
        beta=float(info.get("beta") or 1.0),
        risk_free_rate=fetch_risk_free_rate(),
        periods=periods + [TTM],
        financials=financials,
        estimated=estimated,
        fetched_at=time.time(),
    )
    payload = asdict(snap)
    payload["kind"] = "company"
    _cache_save(ticker, payload)
    return snap


def fetch_peer(ticker: str, use_cache: bool = True) -> Optional[PeerSnapshot]:
    """Light pull of just what's needed for trading comps."""
    ticker = ticker.upper()
    key = f"PEER_{ticker}"
    if use_cache:
        cached = _cache_load(key)
        if cached and cached.get("kind") == "peer":
            cached.pop("kind")
            return PeerSnapshot(**cached)
    try:
        info = yf.Ticker(ticker).info or {}
        mcap = info.get("marketCap")
        if not mcap:
            return None
        total_debt = info.get("totalDebt") or 0.0
        cash = info.get("totalCash") or 0.0
        ev = info.get("enterpriseValue") or (mcap + total_debt - cash)
        snap = PeerSnapshot(
            ticker=ticker,
            name=info.get("shortName") or ticker,
            market_cap=float(mcap),
            ev=float(ev),
            revenue=info.get("totalRevenue"),
            ebitda=info.get("ebitda"),
            net_income=info.get("netIncomeToCommon"),
            fcf=info.get("freeCashflow"),
            fetched_at=time.time(),
        )
    except Exception:
        return None
    payload = asdict(snap)
    payload["kind"] = "peer"
    _cache_save(key, payload)
    return snap

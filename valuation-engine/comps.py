"""Trading comps: peer multiples -> median -> implied valuations for the target."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from data import TTM, CompanySnapshot, PeerSnapshot, fetch_peer
from sectors import sector_peers

MULTIPLES = ["ev_ebitda", "ev_revenue", "pe", "fcf_yield"]
MULTIPLE_LABELS = {
    "ev_ebitda": "EV/EBITDA",
    "ev_revenue": "EV/Revenue",
    "pe": "P/E",
    "fcf_yield": "FCF Yield",
}


@dataclass
class ImpliedValuation:
    multiple: str
    median: float
    implied_ev: Optional[float]
    implied_equity: Optional[float]
    implied_price: Optional[float]


@dataclass
class CompsResult:
    target: PeerSnapshot                 # target expressed in the same terms
    peers: List[PeerSnapshot]
    medians: Dict[str, Optional[float]]
    implied: List[ImpliedValuation]
    implied_price: Optional[float]       # median of the per-multiple prices
    current_price: float
    upside: Optional[float]
    peer_source: str = "sector map"      # or "user (--peers)"
    failed_peers: List[str] = field(default_factory=list)


def _median(vals: List[float]) -> Optional[float]:
    vals = sorted(v for v in vals if v is not None)
    if not vals:
        return None
    n = len(vals)
    mid = n // 2
    return vals[mid] if n % 2 else (vals[mid - 1] + vals[mid]) / 2


def target_as_peer(snap: CompanySnapshot) -> PeerSnapshot:
    f = snap.financials.get(TTM, {})
    return PeerSnapshot(
        ticker=snap.ticker, name=snap.name, market_cap=snap.market_cap,
        ev=snap.enterprise_value, revenue=f.get("revenue"),
        ebitda=f.get("ebitda"), net_income=f.get("net_income"),
        fcf=f.get("fcf"))


def run_comps(snap: CompanySnapshot,
              peers: Optional[List[str]] = None) -> CompsResult:
    peer_source = "user (--peers)" if peers else "sector map"
    tickers = [p.upper() for p in (peers or sector_peers(snap.sector))
               if p.upper() != snap.ticker]

    peer_snaps: List[PeerSnapshot] = []
    failed: List[str] = []
    for tk in tickers:
        ps = fetch_peer(tk)
        (peer_snaps if ps else failed).append(ps or tk)  # type: ignore[arg-type]

    medians = {m: _median([p.multiple(m) for p in peer_snaps])
               for m in MULTIPLES}

    target = target_as_peer(snap)
    net_debt = snap.net_debt
    implied: List[ImpliedValuation] = []
    prices: List[float] = []

    def add(mult: str, ev: Optional[float] = None,
            equity: Optional[float] = None) -> None:
        med = medians.get(mult)
        if med is None:
            return
        if ev is not None and equity is None:
            equity = ev - net_debt
        price = (equity / snap.shares) if equity is not None and snap.shares else None
        implied.append(ImpliedValuation(mult, med, ev, equity, price))
        if price is not None and price > 0:
            prices.append(price)

    if medians["ev_ebitda"] and target.ebitda and target.ebitda > 0:
        add("ev_ebitda", ev=medians["ev_ebitda"] * target.ebitda)
    if medians["ev_revenue"] and target.revenue:
        add("ev_revenue", ev=medians["ev_revenue"] * target.revenue)
    if medians["pe"] and target.net_income and target.net_income > 0:
        add("pe", equity=medians["pe"] * target.net_income)
    if medians["fcf_yield"] and medians["fcf_yield"] > 0 \
            and target.fcf and target.fcf > 0:
        add("fcf_yield", equity=target.fcf / medians["fcf_yield"])

    blended = _median(prices)
    upside = (blended / snap.price - 1) if blended and snap.price else None
    return CompsResult(target=target, peers=peer_snaps, medians=medians,
                       implied=implied, implied_price=blended,
                       current_price=snap.price, upside=upside,
                       peer_source=peer_source,
                       failed_peers=[f for f in failed if isinstance(f, str)])

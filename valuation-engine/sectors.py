"""Hardcoded sector reference data: median stats and comps peer maps.

Rough, deliberately simple medians — used to anchor exit multiples and to
sanity-drift extreme margins. Override peers with --peers on the CLI.
"""
from __future__ import annotations

from typing import Dict, List

# sector -> {ev_ebitda multiple, ebitda margin}
SECTOR_STATS: Dict[str, Dict[str, float]] = {
    "Technology":             {"ev_ebitda": 18.0, "ebitda_margin": 0.30},
    "Communication Services": {"ev_ebitda": 10.0, "ebitda_margin": 0.32},
    "Consumer Cyclical":      {"ev_ebitda": 12.0, "ebitda_margin": 0.15},
    "Consumer Defensive":     {"ev_ebitda": 13.0, "ebitda_margin": 0.12},
    "Healthcare":             {"ev_ebitda": 13.0, "ebitda_margin": 0.20},
    "Financial Services":     {"ev_ebitda": 11.0, "ebitda_margin": 0.35},
    "Energy":                 {"ev_ebitda": 6.0,  "ebitda_margin": 0.25},
    "Industrials":            {"ev_ebitda": 12.0, "ebitda_margin": 0.18},
    "Utilities":              {"ev_ebitda": 11.0, "ebitda_margin": 0.35},
    "Basic Materials":        {"ev_ebitda": 8.0,  "ebitda_margin": 0.20},
    "Real Estate":            {"ev_ebitda": 16.0, "ebitda_margin": 0.55},
}
DEFAULT_SECTOR_STATS: Dict[str, float] = {"ev_ebitda": 11.0, "ebitda_margin": 0.20}

PEER_MAP: Dict[str, List[str]] = {
    "Technology":             ["MSFT", "GOOGL", "META", "NVDA", "ORCL", "CRM"],
    "Communication Services": ["GOOGL", "META", "DIS", "NFLX", "T", "VZ"],
    "Consumer Cyclical":      ["AMZN", "HD", "NKE", "MCD", "SBUX", "TJX"],
    "Consumer Defensive":     ["PG", "KO", "PEP", "WMT", "COST", "CL"],
    "Healthcare":             ["JNJ", "PFE", "MRK", "ABBV", "UNH", "TMO"],
    "Financial Services":     ["JPM", "BAC", "WFC", "GS", "MS", "SCHW"],
    "Energy":                 ["XOM", "CVX", "COP", "SLB", "EOG"],
    "Industrials":            ["CAT", "DE", "HON", "GE", "UNP", "RTX"],
    "Utilities":              ["NEE", "DUK", "SO", "D", "AEP"],
    "Basic Materials":        ["LIN", "APD", "SHW", "FCX", "NUE"],
    "Real Estate":            ["PLD", "AMT", "EQIX", "SPG", "O"],
}
DEFAULT_PEERS: List[str] = ["SPY"]  # last-resort placeholder, rarely used


def sector_stats(sector: str) -> Dict[str, float]:
    return SECTOR_STATS.get(sector, DEFAULT_SECTOR_STATS)


def sector_peers(sector: str) -> List[str]:
    return PEER_MAP.get(sector, DEFAULT_PEERS)

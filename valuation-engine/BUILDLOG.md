# Build log

This tool was built in a single Claude Code session (Claude Fable 5),
from empty directory to pushed repo. The rough arc:

1. **Scaffold + data layer first.** Probed the yfinance 1.x API empirically
   before writing code, then built `data.py` with a normalized snapshot
   (4 fiscal years + TTM), estimation fallbacks with flags, and a 24h JSON
   cache. Verified on AAPL (mega-cap) and CAKE (small-cap) before writing
   any model code.
2. **Models.** `dcf.py` (shared operating forecast, CAPM WACC, dual terminal
   value, 5x5 sensitivity), `lbo.py` (sources & uses, mandatory amort + cash
   sweep debt schedule, IRR by bisection, sensitivity grid), `comps.py`
   (sector peer maps, median multiples). One bug caught mid-build: the debt
   schedule double-counted pooled cash when FCF went negative — rewritten to
   a single `available = max(0, cash + fcf)` pool.
3. **Report + export.** `rich` terminal report with color-coded verdict
   triangulation; `--export` Excel workbook where the DCF tab carries live
   formulas (discounting, terminal values, implied price).
4. **Tests.** 22 pytest cases with hand-calculated fixtures for WACC, IRR,
   Gordon terminal value, CAGR, percentiles, and the full debt schedule
   (including conservation of cash). One fixture was corrected after the IRR
   bisection bracket legitimately refused a 99.999% loss.
5. **Round two ("make it cooler").** Monte Carlo on the DCF (4,000 draws over
   growth/margin/WACC/exit multiple, terminal-g, with a terminal histogram
   and P(undervalued)), a banker-style football field chart, GitHub Actions
   CI on Python 3.9 + 3.12, and an SVG demo rendered straight from a live
   run via rich's recording console.

Total: ~2,600 lines of Python across 9 modules, all core math unit-tested,
educational use only — not investment advice.

# ValuationEngine

[![tests](https://github.com/Afju21/Ledgr/actions/workflows/ci.yml/badge.svg)](https://github.com/Afju21/Ledgr/actions/workflows/ci.yml)

One-command financial valuation: type a ticker, get a DCF (with Monte Carlo
uncertainty bands), an LBO screen, trading comps, a banker-style football
field, and a triangulated verdict — printed as a rich terminal report.

```bash
python valuate.py AAPL
```

![Demo: python valuate.py AAPL](docs/demo.svg)

## Install

```bash
cd valuation-engine
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Requires Python 3.9+ and an internet connection for the first pull per ticker
(raw pulls are cached as JSON for 24 hours in `.cache/`, so repeat runs are
instant).

## Usage

```bash
python valuate.py AAPL                          # all three models + verdict
python valuate.py AAPL --model dcf --years 7    # DCF only, 7-year forecast
python valuate.py CAKE --model lbo --leverage 6 --exit-multiple 10
python valuate.py MSFT --peers AAPL,GOOGL,ORCL  # custom comps set
python valuate.py AAPL --assumptions            # audit every assumption used
python valuate.py AAPL --export                 # writes AAPL_valuation.xlsx
python valuate.py AAPL --no-cache               # force a fresh data pull
```

Key flags (see `--help` for all): `--growth`, `--margin`, `--terminal-growth`
override the DCF drivers; `--hold`, `--leverage`, `--senior-leverage`,
`--sofr`, `--senior-spread`, `--mezz-rate`, `--fees`, `--exit-multiple`
override the LBO structure.

## What it does

**Data layer** (`data.py`) — pulls the last 4 fiscal years + TTM of the income
statement, balance sheet, and cash flow via yfinance, plus market cap, share
count, beta, sector, and the 10-year Treasury yield (`^TNX`) as the risk-free
rate. Missing line items are estimated from related ones (e.g. EBITDA = EBIT
\+ D&A) and flagged with `*` and a footnote in the report.

**DCF** (`dcf.py`) — 5-year unlevered FCF forecast. Revenue growth starts at
the 3-year historical CAGR (capped at 25%) and fades linearly to 2.5% terminal
growth. EBITDA margin holds at the 3-year average, drifting 50bps/yr toward
the sector median when it is more than 10 points away. WACC is CAPM (10Y UST
\+ beta x 5% ERP) blended with after-tax cost of debt, floored at 6% and capped
at 15%. Terminal value is shown both ways — Gordon Growth and sector-median
exit EV/EBITDA — with the average used for the headline. Output includes a
5x5 implied-price sensitivity across WACC (±1.5%) x terminal growth (±1.0%).

**LBO** (`lbo.py`) — entry at current EV, 5-year hold, 5.0x EBITDA leverage
(4.0x senior @ SOFR+350, 1.0x mezz @ 11%), 3% fees, exit at the entry
multiple. Reuses the DCF operating forecast, models mandatory 5%/yr senior
amortization plus a 100% cash sweep, and reports sources & uses, the debt
paydown schedule, IRR, MOIC, and a verdict (IRR > 20% = Strong LBO candidate,
15–20% = Viable, < 15% = Pass), with an IRR sensitivity across exit multiple
(±2.0x) x leverage (±1.0x).

**Comps** (`comps.py`) — sector peer map (or `--peers`), pulling EV/EBITDA,
EV/Revenue, P/E, and FCF yield for each peer; the peer medians are applied to
the target's TTM metrics for implied valuations, with the target highlighted
in the table.

**Monte Carlo** — 4,000 draws (configurable via `--mc`, `--mc 0` to disable)
resampling the drivers that matter: starting growth ±3pts, EBITDA margin
±2pts, WACC ±1pt, exit multiple ±15%, terminal growth ±50bps (1σ each). The
report shows the implied-price distribution as a terminal histogram with
P5/P25/median/P75/P95 and a headline **P(undervalued)** — the fraction of
draws where the implied price beats the market.

**Football field** — every method's implied-price range on one chart (DCF
sensitivity span, comps multiple span, Monte Carlo P5–P95) with the current
price overlaid, so you can see at a glance where the market sits relative to
every model.

**Verdict** — the DCF and comps implied prices are triangulated into a range
and a call: UNDERVALUED / FAIRLY VALUED / OVERVALUED (±15% margin-of-safety
threshold), with the LBO verdict shown as a separate screen.

## Example output

See the demo above (regenerate it any time with
`python scripts/render_demo.py AAPL`). The report prints, in order: a header
panel with price, market cap, EV, beta and TTM metrics; the shared operating
forecast table; the DCF block with WACC build-up, both terminal values,
implied share price vs. current and the 5x5 sensitivity grid; the Monte Carlo
histogram with percentile bands and P(undervalued); the LBO sources & uses,
year-by-year debt schedule and IRR/MOIC verdict; the comps table with the
target row highlighted; the football field; and a color-coded VERDICT panel
with the implied price range and margin of safety.

## Tests

Core math (WACC, IRR, Gordon terminal value, CAGR, the LBO debt schedule) is
covered by pytest with hand-calculated fixtures — no network needed:

```bash
python -m pytest tests/ -q
```

## Architecture

```
valuate.py   CLI entry point and orchestration
data.py      yfinance pulls, normalization, estimation flags, 24h JSON cache
sectors.py   hardcoded sector medians (EV/EBITDA, margins) and peer maps
dcf.py       shared operating forecast, WACC, DCF + sensitivity + Monte Carlo
lbo.py       sources & uses, debt schedule, IRR/MOIC + sensitivity
comps.py     peer multiples, medians, implied valuations
report.py    rich terminal rendering and verdict triangulation
excel.py     --export workbook (openpyxl, live formulas where practical)
scripts/     render_demo.py — regenerates docs/demo.svg from a live run
```

All model inputs live in dataclasses (`ForecastAssumptions`, `LBOAssumptions`)
so every assumption is inspectable (`--assumptions`) and overridable.

## Disclaimer

This is an educational tool, not investment advice. Yahoo Finance data can be
delayed, incomplete, or wrong; estimated line items are flagged but still
estimates. Do not make investment decisions based on this output.

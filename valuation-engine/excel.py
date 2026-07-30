"""--export: formatted Excel workbook via openpyxl, one tab per model.

Where practical, cells carry live formulas (forecast roll-forward, DCF
discounting, sources & uses) so the workbook is auditable and tweakable.
"""
from __future__ import annotations

from typing import Dict, Optional

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from comps import MULTIPLE_LABELS, CompsResult
from data import CompanySnapshot
from dcf import DCFResult
from lbo import LBOResult

HDR = Font(bold=True, color="FFFFFF")
HDR_FILL = PatternFill("solid", fgColor="1F4E78")
BOLD = Font(bold=True)
MONEY_FMT = '#,##0.0,,;[Red](#,##0.0,,);"—"'   # millions
PCT_FMT = "0.0%"
PX_FMT = '"$"#,##0.00'
THIN = Border(bottom=Side(style="thin", color="B0B0B0"))


def _title(ws, text: str, width: int = 8) -> None:
    ws.cell(row=1, column=1, value=text).font = Font(bold=True, size=13)
    ws.freeze_panes = "B3"
    for c in range(1, width + 1):
        ws.column_dimensions[get_column_letter(c)].width = 15
    ws.column_dimensions["A"].width = 26


def _hdr_row(ws, row: int, labels) -> None:
    for j, label in enumerate(labels, start=1):
        cell = ws.cell(row=row, column=j, value=label)
        cell.font = HDR
        cell.fill = HDR_FILL
        cell.alignment = Alignment(horizontal="center")


def export_workbook(path: str, snap: CompanySnapshot,
                    dcf: Optional[DCFResult], lbo: Optional[LBOResult],
                    comps: Optional[CompsResult],
                    tri: Optional[Dict[str, object]]) -> None:
    wb = Workbook()
    _summary_tab(wb.active, snap, dcf, lbo, comps, tri)
    if dcf:
        _dcf_tab(wb.create_sheet("DCF"), snap, dcf)
    if lbo:
        _lbo_tab(wb.create_sheet("LBO"), snap, lbo)
    if comps:
        _comps_tab(wb.create_sheet("Comps"), snap, comps)
    wb.save(path)


def _summary_tab(ws, snap, dcf, lbo, comps, tri) -> None:
    ws.title = "Summary"
    _title(ws, f"{snap.name} ({snap.ticker}) — Valuation Summary")
    rows = [
        ("Sector / industry", f"{snap.sector} / {snap.industry}", None),
        ("Current price", snap.price, PX_FMT),
        ("Market cap", snap.market_cap, MONEY_FMT),
        ("Net debt", snap.net_debt, MONEY_FMT),
        ("Enterprise value", snap.enterprise_value, MONEY_FMT),
    ]
    if dcf:
        rows += [("DCF implied price", dcf.implied_price, PX_FMT),
                 ("DCF upside", dcf.upside, PCT_FMT),
                 ("WACC", dcf.wacc_inputs.wacc, PCT_FMT)]
    if comps and comps.implied_price:
        rows += [("Comps implied price", comps.implied_price, PX_FMT),
                 ("Comps upside", comps.upside, PCT_FMT)]
    if lbo:
        rows += [("LBO IRR", lbo.irr, PCT_FMT),
                 ("LBO MOIC", lbo.moic, "0.00\"x\""),
                 ("LBO verdict", lbo.verdict, None)]
    if tri and tri.get("mid") is not None:
        rows += [("Implied range low", tri["low"], PX_FMT),
                 ("Implied range high", tri["high"], PX_FMT),
                 ("Implied mid", tri["mid"], PX_FMT),
                 ("Margin of safety", tri["margin"], PCT_FMT),
                 ("Verdict", tri["verdict"], None)]
    r = 3
    for label, value, fmt in rows:
        ws.cell(row=r, column=1, value=label).font = BOLD
        c = ws.cell(row=r, column=2, value=value)
        if fmt:
            c.number_format = fmt
        r += 1
    ws.cell(row=r + 1, column=1,
            value="Educational tool — not investment advice.").font = \
        Font(italic=True, color="808080")


def _dcf_tab(ws, snap, dcf) -> None:
    _title(ws, f"{snap.ticker} — DCF (values in $mm)")
    n = len(dcf.forecast)
    _hdr_row(ws, 3, [""] + [f"Year {y.year}" for y in dcf.forecast])

    # Raw inputs, then formula-driven derived lines (visible & editable).
    items = [("Revenue", [y.revenue for y in dcf.forecast], MONEY_FMT),
             ("Revenue growth", [y.growth for y in dcf.forecast], PCT_FMT),
             ("EBITDA margin", [y.ebitda_margin for y in dcf.forecast], PCT_FMT),
             ("D&A", [y.da for y in dcf.forecast], MONEY_FMT),
             ("CapEx", [y.capex for y in dcf.forecast], MONEY_FMT),
             ("Change in NWC", [y.nwc_change for y in dcf.forecast], MONEY_FMT)]
    row = 4
    pos: Dict[str, int] = {}
    for name, vals, fmt in items:
        pos[name] = row
        ws.cell(row=row, column=1, value=name).font = BOLD
        for j, v in enumerate(vals, start=2):
            c = ws.cell(row=row, column=j, value=v)
            c.number_format = fmt
        row += 1

    def formula_line(name: str, template: str, fmt: str) -> None:
        nonlocal row
        pos[name] = row
        ws.cell(row=row, column=1, value=name).font = BOLD
        for j in range(2, n + 2):
            col = get_column_letter(j)
            c = ws.cell(row=row, column=j, value=template.format(c=col))
            c.number_format = fmt
        row += 1

    tax = dcf.assumptions.tax_rate or 0.21
    formula_line("EBITDA", "={c}%s*{c}%s" % (pos["Revenue"], pos["EBITDA margin"]),
                 MONEY_FMT)
    formula_line("EBIT", "={c}%s-{c}%s" % (pos["EBITDA"], pos["D&A"]), MONEY_FMT)
    formula_line("NOPAT", "={c}%s*(1-%s)" % (pos["EBIT"], tax), MONEY_FMT)
    formula_line("Unlevered FCF", "={c}%s+{c}%s-{c}%s-{c}%s" % (
        pos["NOPAT"], pos["D&A"], pos["CapEx"], pos["Change in NWC"]), MONEY_FMT)
    # CapEx stored positive in forecast; formula subtracts it.

    w = dcf.wacc_inputs
    row += 1
    wacc_row = row
    meta = [("WACC", w.wacc, PCT_FMT),
            ("Terminal growth", min(dcf.assumptions.terminal_growth,
                                    w.wacc - 0.005), PCT_FMT),
            ("Exit multiple (x EBITDA)", dcf.exit_multiple, "0.0\"x\""),
            ("Net debt", dcf.net_debt, MONEY_FMT),
            ("Shares outstanding", snap.shares, "#,##0,,")]
    for label, v, fmt in meta:
        ws.cell(row=row, column=1, value=label).font = BOLD
        c = ws.cell(row=row, column=2, value=v)
        c.number_format = fmt
        row += 1

    fcf_row, g_row = pos["Unlevered FCF"], wacc_row + 1
    row += 1
    ws.cell(row=row, column=1, value="PV of FCF").font = BOLD
    pv_terms = "+".join(
        f"{get_column_letter(j)}{fcf_row}/(1+$B${wacc_row})^{j - 1}"
        for j in range(2, n + 2))
    ws.cell(row=row, column=2, value=f"={pv_terms}").number_format = MONEY_FMT
    pv_row = row
    row += 1
    last_col = get_column_letter(n + 1)
    ws.cell(row=row, column=1, value="TV (Gordon)").font = BOLD
    ws.cell(row=row, column=2,
            value=f"={last_col}{fcf_row}*(1+$B${g_row})/($B${wacc_row}-$B${g_row})"
            ).number_format = MONEY_FMT
    tvg_row = row
    row += 1
    ws.cell(row=row, column=1, value="TV (Exit multiple)").font = BOLD
    ws.cell(row=row, column=2,
            value=f"={last_col}{pos['EBITDA']}*$B${wacc_row + 2}"
            ).number_format = MONEY_FMT
    tvx_row = row
    row += 1
    ws.cell(row=row, column=1, value="Enterprise value (avg TV)").font = BOLD
    ws.cell(row=row, column=2,
            value=f"=B{pv_row}+((B{tvg_row}+B{tvx_row})/2)/(1+$B${wacc_row})^{n}"
            ).number_format = MONEY_FMT
    ev_row = row
    row += 1
    ws.cell(row=row, column=1, value="Implied share price").font = BOLD
    ws.cell(row=row, column=2,
            value=f"=(B{ev_row}-$B${wacc_row + 3})/$B${wacc_row + 4}"
            ).number_format = PX_FMT


def _lbo_tab(ws, snap, lbo) -> None:
    _title(ws, f"{snap.ticker} — LBO (values in $mm)", width=12)
    a = lbo.assumptions
    ws.cell(row=3, column=1, value="Sources & Uses").font = BOLD
    _hdr_row(ws, 4, ["Sources", "", "Uses", ""])
    su = [(f"Senior ({a.senior_leverage:.1f}x)", lbo.senior_debt,
           "Enterprise value", lbo.entry_ev),
          (f"Mezz ({a.mezz_leverage:.1f}x)", lbo.mezz_debt,
           f"Fees ({a.fee_pct:.0%})", lbo.fees),
          ("Sponsor equity", lbo.sponsor_equity, "", None)]
    r = 5
    for s_label, s_v, u_label, u_v in su:
        ws.cell(row=r, column=1, value=s_label)
        ws.cell(row=r, column=2, value=s_v).number_format = MONEY_FMT
        ws.cell(row=r, column=3, value=u_label)
        if u_v is not None:
            ws.cell(row=r, column=4, value=u_v).number_format = MONEY_FMT
        r += 1
    ws.cell(row=r, column=1, value="Total").font = BOLD
    ws.cell(row=r, column=2, value=f"=SUM(B5:B{r - 1})").number_format = MONEY_FMT
    ws.cell(row=r, column=3, value="Total").font = BOLD
    ws.cell(row=r, column=4, value=f"=SUM(D5:D{r - 1})").number_format = MONEY_FMT

    r += 2
    ws.cell(row=r, column=1, value="Debt schedule").font = BOLD
    r += 1
    _hdr_row(ws, r, ["Year", "Senior BoY", "Mezz BoY", "Interest", "Taxes",
                     "FCF", "Amort", "Sweep", "Senior EoY", "Mezz EoY", "Cash"])
    r += 1
    for d in lbo.schedule:
        vals = [d.year, d.senior_begin, d.mezz_begin,
                d.interest_senior + d.interest_mezz, d.taxes, d.fcf_available,
                d.mandatory_amort, d.sweep_senior + d.sweep_mezz,
                d.senior_end, d.mezz_end, d.cash_end]
        for j, v in enumerate(vals, start=1):
            c = ws.cell(row=r, column=j, value=v)
            if j > 1:
                c.number_format = MONEY_FMT
        r += 1

    r += 1
    res = [("Entry EV / multiple", lbo.entry_ev, MONEY_FMT),
           ("Entry multiple", lbo.entry_multiple, "0.0\"x\""),
           ("Exit EBITDA", lbo.exit_ebitda, MONEY_FMT),
           ("Exit multiple", lbo.exit_multiple, "0.0\"x\""),
           ("Exit EV", lbo.exit_ev, MONEY_FMT),
           ("Exit net debt", lbo.exit_net_debt, MONEY_FMT),
           ("Exit equity", lbo.exit_equity, MONEY_FMT),
           ("Sponsor equity (entry)", lbo.sponsor_equity, MONEY_FMT),
           ("MOIC", lbo.moic, "0.00\"x\""),
           ("IRR", lbo.irr, PCT_FMT),
           ("Verdict", lbo.verdict, None)]
    for label, v, fmt in res:
        ws.cell(row=r, column=1, value=label).font = BOLD
        c = ws.cell(row=r, column=2, value=v)
        if fmt:
            c.number_format = fmt
        r += 1


def _comps_tab(ws, snap, comps) -> None:
    _title(ws, f"{snap.ticker} — Trading Comps", width=6)
    _hdr_row(ws, 3, ["Company"] + list(MULTIPLE_LABELS.values()))
    r = 4
    for p in comps.peers + [comps.target]:
        ws.cell(row=r, column=1,
                value=p.ticker + (" (target)" if p.ticker == snap.ticker else ""))
        if p.ticker == snap.ticker:
            for j in range(1, 6):
                ws.cell(row=r, column=j).font = BOLD
        for j, kind in enumerate(MULTIPLE_LABELS, start=2):
            v = p.multiple(kind)
            c = ws.cell(row=r, column=j, value=v)
            c.number_format = PCT_FMT if kind == "fcf_yield" else "0.0\"x\""
        r += 1
    ws.cell(row=r, column=1, value="Peer median").font = BOLD
    for j, kind in enumerate(MULTIPLE_LABELS, start=2):
        col = get_column_letter(j)
        c = ws.cell(row=r, column=j, value=f"=MEDIAN({col}4:{col}{r - 2})")
        c.number_format = PCT_FMT if kind == "fcf_yield" else "0.0\"x\""

    r += 2
    _hdr_row(ws, r, ["Multiple", "Median", "Implied EV", "Implied equity",
                     "Implied price"])
    r += 1
    for v in comps.implied:
        ws.cell(row=r, column=1, value=MULTIPLE_LABELS[v.multiple])
        c = ws.cell(row=r, column=2, value=v.median)
        c.number_format = PCT_FMT if v.multiple == "fcf_yield" else "0.0\"x\""
        ws.cell(row=r, column=3, value=v.implied_ev).number_format = MONEY_FMT
        ws.cell(row=r, column=4, value=v.implied_equity).number_format = MONEY_FMT
        ws.cell(row=r, column=5, value=v.implied_price).number_format = PX_FMT
        r += 1
    if comps.implied_price:
        ws.cell(row=r, column=1, value="Blended (median)").font = BOLD
        ws.cell(row=r, column=5, value=comps.implied_price).number_format = PX_FMT

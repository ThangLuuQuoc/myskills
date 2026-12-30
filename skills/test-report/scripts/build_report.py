"""Write report.html, test-cases.xlsx and report.pdf from REPORT_DIR/report.json. Evidence files are only read.

    python build_report.py REPORT_DIR [--no-pdf] [--browser PATH]
"""
import argparse
import collections
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import date
from pathlib import Path
from urllib.parse import quote

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from labels import labels_for
from report_data import STATUSES, ReportError, load, utf8_output

XLSX, HTML, PDF = "test-cases.xlsx", "report.html", "report.pdf"
CSS = """
:root{--ink:#1d2433;--soft:#5b6578;--line:#dde2ea;--back:#f6f8fb;--link:#1f5fbf}
*{box-sizing:border-box}body{font:15px/1.55 "Segoe UI",system-ui,Arial,sans-serif;color:var(--ink);margin:0;background:#fff}
main{max-width:1080px;margin:0 auto;padding:36px 28px 80px}h1{font-size:27px;line-height:1.25;margin:0 0 6px}
h2{font-size:20px;margin:44px 0 12px;padding-top:14px;border-top:2px solid var(--ink)}h3{font-size:17px;margin:32px 0 10px}
.soft{color:var(--soft);margin:0 0 22px}a{color:var(--link)}p,li{max-width:80ch}code{font-size:.92em;overflow-wrap:anywhere}
table{border-collapse:collapse;width:100%;font-size:14px;margin:12px 0}th,td{border:1px solid var(--line);padding:7px 9px;text-align:left;vertical-align:top;overflow-wrap:anywhere}
th{background:var(--back);font-weight:600;overflow-wrap:break-word}.groups td:nth-child(1){white-space:nowrap}.groups td:nth-child(2){min-width:150px}.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:18px 0}.tiles div{border:1px solid var(--line);border-radius:6px;padding:12px 14px}
.tiles b{display:block;font-size:25px;line-height:1.2;font-variant-numeric:tabular-nums}.tiles span{color:var(--soft);font-size:13px}
.chip{display:inline-block;font-size:12px;font-weight:600;padding:2px 8px;border-radius:4px;vertical-align:2px;white-space:nowrap}
.pass,.fixed{background:#e2f3e7;color:#17633a}.partial{background:#fdf0d3;color:#7a5200}.fail,.open{background:#fbe0de;color:#94211a}.not_run{background:#eceff4;color:#4a5365}
article{border:1px solid var(--line);border-radius:6px;padding:12px 16px 14px;margin:12px 0}
h4{font-size:15.5px;margin:0 0 8px}.id{color:var(--soft);font-weight:600;margin-right:4px}.ref{float:right;font-weight:400;font-size:12.5px;color:var(--soft)}
dl{display:grid;grid-template-columns:96px 1fr;gap:3px 12px;margin:0;font-size:14px}dt{color:var(--soft)}dd{margin:0;overflow-wrap:anywhere}
.shots{display:grid;grid-template-columns:repeat(2,1fr);gap:14px;margin-top:12px}figure{margin:0}
.shots img{width:100%;max-height:420px;object-fit:contain;object-position:top;background:var(--back);border:1px solid var(--line);border-radius:4px;display:block}
figcaption{font-size:12.5px;line-height:1.35;margin-top:4px}figcaption span{color:var(--soft);margin-left:6px;white-space:nowrap}
@media screen and (max-width:760px){.shots{grid-template-columns:1fr}.ref{float:none;display:block}table{display:block;overflow-x:auto}}
@media print{@page{size:A4;margin:13mm 11mm}body{font-size:10.5pt}main{padding:0;max-width:none}table{font-size:9pt}dl{font-size:9.5pt}.shots img{max-height:78mm}
figure,tr,.tiles,.text{break-inside:avoid}h2,h3,h4{break-after:avoid}h2{margin-top:22px}a{color:inherit;text-decoration:none}*{print-color-adjust:exact;-webkit-print-color-adjust:exact}}
"""


def day(value, words):
    """2030-01-31 or 2030-01-31 14:05, in the date style of the language."""
    text = str(value)
    return date.fromisoformat(text[:10]).strftime(words["date_format"]) + text[10:] if text else ""


def rich(text):
    """Escaped text with `code`, **bold**, [link](file) and line breaks."""
    text = html.escape(str(text))
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{m[2]}">{m[1]}</a>' if not re.match(r"(?i)\s*(javascript|data):", m[2]) else m[1], text)
    return text.replace("\n", "<br>")


def link(path, text):
    return f'<a href="{quote(path)}">{html.escape(text)}</a>'


def table(head, rows, numbers=(), name=""):
    cls = lambda n: ' class="n"' if n in numbers else ""
    top = "".join(f"<th{cls(n)}>{html.escape(str(h))}</th>" for n, h in enumerate(head))
    body = "".join("<tr>" + "".join(f"<td{cls(n)}>{v}</td>" for n, v in enumerate(row)) + "</tr>" for row in rows)
    return f"<table class=\"{name}\"><thead><tr>{top}</tr></thead><tbody>{body}</tbody></table>"


def test_text(case, words):
    """'12 automated tests pass (1 skipped)' for one case, or ''."""
    if not case["tests"]:
        return ""
    count = {k: case["count"][k] for k in ("passed", "failed", "skipped")}
    more = f" ({words['case_tests_more'].format(**count)})" if count["failed"] or count["skipped"] else ""
    return words["case_tests"].format(**count) + more


# ---------------------------------------------------------------- HTML
def case_html(case, words):
    rows = [(words[k], rich(case[k])) for k in ("steps", "expected") if case.get(k)]
    actual = case.get("actual") or test_text(case, words)
    if actual:
        rows.append((words["actual"], rich(actual)))
    evidence = []
    if case["tests"]:
        sources = sorted({t["source"] for t in case["tests"]})
        shown = ", ".join(sources[:4]) + (f" +{len(sources) - 4}" if len(sources) > 4 else "")
        evidence.append(f"<b>{html.escape(test_text(case, words))}</b>: {html.escape(shown)}")
    evidence += [link(f["file"], f["caption"]) for f in case["files"]]
    if evidence:
        rows.append((words["evidence"], "<br>".join(evidence)))
    if case.get("note"):
        rows.append((words["note"], rich(case["note"])))
    shots = "".join(
        f'<figure><a href="{quote(s["file"])}"><img loading="lazy" src="{quote(s["file"])}" alt="{html.escape(s["caption"])}"></a>'
        f'<figcaption>{html.escape(s["caption"])}<span>{s["when"]}</span></figcaption></figure>' for s in case["screenshots"])
    ref = f'<span class="ref">{html.escape(words["ref"])}: {html.escape(str(case["ref"]))}</span>' if case.get("ref") else ""
    return (f'<article id="{case["id"]}"><div class="text"><h4>{ref}<span class="id">{case["id"]}</span> {html.escape(case["name"])} '
            f'<span class="chip {case["status"]}">{words[case["status"]]}</span></h4>'
            f'<dl>{"".join(f"<dt>{html.escape(a)}</dt><dd>{b}</dd>" for a, b in rows)}</dl></div>'
            f'{f"<div class=shots>{shots}</div>" if shots else ""}</article>')


def group_rows(report, words):
    rows = []
    for number, group in enumerate(report.data["groups"], 1):
        cases = [c for c in report.data["cases"] if c["group"] == group["id"]]
        count = collections.Counter(c["status"] for c in cases)
        left = "; ".join(f"{html.escape(c['name'])} ({words[c['status']].lower()})" for c in cases if c["status"] != "pass")
        rows.append([f'<a href="#group:{number}">{html.escape(str(group["id"]))}</a>', html.escape(group["name"]), len(cases)]
                    + [count[s] or "–" for s in STATUSES] + [left])
    rows.append(["", f"<b>{words['total']}</b>", len(report.data["cases"])] + [report.counts[s] for s in STATUSES] + [""])
    return rows


def automated_html(report, words):
    auto, parts = report.data["automated"], []
    if auto.get("text"):
        parts.append(f"<p>{rich(auto['text'])}</p>")
    suites = collections.defaultdict(collections.Counter)
    for test in report.tests:
        suites[test["suite"]][test["status"]] += 1
    rows = [[html.escape(n), c["passed"], c["failed"], c["skipped"], sum(c.values())] for n, c in suites.items()]
    if len(rows) > 1:
        rows.append([f"<b>{words['total']}</b>"] + [report.totals[k] for k in ("passed", "failed", "skipped")] + [len(report.tests)])
    parts.append(table([words[k] for k in ("suite", "passed", "failed", "skipped", "total")], rows, (1, 2, 3, 4)))
    if report.reruns:
        parts.append(f"<p>{words['reruns'].format(reruns=report.reruns, recovered=report.recovered)}</p>")
    reasons = [[len(tests), rich(reason)] for reason, tests in report.failures]
    if report.unexplained:
        reasons.append([len(report.unexplained), words["unexplained"]])
    if reasons:
        parts.append(table([words["count"], words["why_failed"]], reasons, (0,)))
    return "".join(parts)


def defects_html(report, words):
    rows = []
    for d in report.data["defects"]:
        proof = [link(f, words[k]) for k in ("before", "after") for f in d.get(k) or []]
        if d.get("case"):
            proof.append(f'<a href="#{d["case"]}">{d["case"]}</a>')
        rows.append([day(d["date"], words), rich(d["summary"]), rich(d.get("fix") or "–"), f'<span class="chip {d["status"]}">{words[d["status"]]}</span>', " · ".join(proof) or "–"])
    return table([words[k] for k in ("date", "defect", "fix", "status", "evidence")], rows)


def write_html(report, words):
    d, counts = report.data, report.counts
    total = len(d["cases"])
    tiles = [(f"{counts['pass']}/{total}", words["cases_passed"])]
    if report.tests:
        tiles.append((report.totals["passed"], words["tests_passed"].format(failed=report.totals["failed"], skipped=report.totals["skipped"])))
    tiles += [(h["value"], h["label"]) for h in d["highlights"]]
    if report.shots:
        tiles.append((len(report.shots), words["screenshots_count"]))
    limits = [rich(x) for x in d["limits"]]
    if report.old_shots:
        limits.insert(0, words["old_screenshots"].format(old=report.old_shots, total=len(report.shots), since=day(d["version"]["since"], words)))
    head = [words["id"], words["group"], words["cases"]] + [words[s] for s in STATUSES] + [words["missing"]]
    parts = [(words["by_group"], table(head, group_rows(report, words), (2, 3, 4, 5, 6), "groups") + f"<p>{html.escape(words['full_table']).format(file=link(XLSX, XLSX))}</p>"),
             (words["limits"], "<ul>" + "".join(f"<li>{x}</li>" for x in limits) + "</ul>")]
    for s in d["sections"]:
        body = f"<p>{rich(s['text'])}</p>" if s.get("text") else ""
        if s.get("rows"):
            body += table(s.get("columns") or [], [[rich(v) for v in row] for row in s["rows"]])
        parts.append((s["title"], body))
    if report.tests:
        parts.append((words["automated"], automated_html(report, words)))
    if d["defects"]:
        parts.append((words["defects"], defects_html(report, words)))
    details = "".join(f'<h3 id="group:{n}">{html.escape(str(g["id"]))}. {html.escape(g["name"])}</h3>' + "".join(case_html(c, words) for c in d["cases"] if c["group"] == g["id"])
                      for n, g in enumerate(d["groups"], 1))
    parts.append((words["details"], details))
    if d["environment"]:
        parts.append((words["environment"], "<table><tbody>" + "".join(f"<tr><th>{html.escape(e['name'])}</th><td>{rich(e['text'])}</td></tr>" for e in d["environment"]) + "</tbody></table>"))
    made = f"{words['made_on']}: {day(d['date'], words)}" + (f". {words['version']}: {rich(d['version']['text'])}" if d["version"].get("text") else "")
    headline = words["headline"].format(passed=counts["pass"], total=total, partial=counts["partial"], failed=counts["fail"], not_run=counts["not_run"])
    page = (f'<!DOCTYPE html>\n<html lang="{html.escape(d["lang"])}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta name="report-source" content="{report.digest.hexdigest()}"><title>{html.escape(d["title"])}</title><style>{CSS}</style></head><body><main>'
            f'<h1>{html.escape(d["title"])}</h1><p class="soft">{made}</p><p><b>{headline}</b> {rich(d.get("summary") or "")}</p>'
            f'<div class="tiles">{"".join(f"<div><b>{html.escape(str(v))}</b><span>{html.escape(t)}</span></div>" for v, t in tiles)}</div>'
            + "".join(f"\n<h2>{n}. {html.escape(t)}</h2>{b}" for n, (t, b) in enumerate(parts, 1)) + "\n</main></body></html>\n")
    (report.root / HTML).write_text(page, encoding="utf-8", newline="\n")
    return page


# ---------------------------------------------------------------- workbook
class Book:
    FONT = "Arial"

    def __init__(self):
        self.wb, self.cached = Workbook(), {}
        self.wb.remove(self.wb.active)
        self.border = Border(*[Side(style="thin", color="D5DAE3")] * 4)

    def sheet(self, title):
        ws = self.wb.create_sheet(re.sub(r"[\[\]:*?/\\]", " ", title)[:31])
        ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 0
        ws.sheet_properties.pageSetUpPr.fitToPage, ws.sheet_view.showGridLines = True, False
        return ws

    def put(self, ws, row, column, value, bold=False, head=False):
        """A value, a (text, link) pair, or a {'formula', 'value'} whose value is stored too."""
        cell = ws.cell(row, column)
        cell.font = Font(name=self.FONT, size=10, bold=bold or head, color="FFFFFF" if head else "1D2433")
        cell.alignment = Alignment(wrap_text=True, vertical="center" if head else "top")
        cell.border = self.border
        if head:
            cell.fill = PatternFill("solid", fgColor="2B3A55")
        if isinstance(value, dict):
            cell.value = value["formula"]
            self.cached[(ws.title, cell.coordinate)] = value["value"]
        elif isinstance(value, tuple):
            cell.value, cell.hyperlink = value[0], quote(value[1])
            cell.font = Font(name=self.FONT, size=10, color="1F5FBF", underline="single")
        elif isinstance(value, str):
            cell.value = ILLEGAL_CHARACTERS_RE.sub("", value)[:32000]
            cell.data_type = "s"      # text that starts with = stays text
        else:
            cell.value = value
        return cell

    def table(self, ws, row, head, rows, widths, bold_last=False):
        for n, text in enumerate(head, 1):
            self.put(ws, row, n, text, head=True)
            ws.column_dimensions[get_column_letter(n)].width = widths[n - 1]
        for r, values in enumerate(rows, row + 1):
            for n, value in enumerate(values, 1):
                self.put(ws, r, n, value, bold=bold_last and r == row + len(rows))
        ws.freeze_panes = ws.cell(row + 1, 1)

    def colours(self, ws, area, words):
        for status, colour in zip(STATUSES, ("DDF1E3", "FCEBC4", "F8D3D0", "E7EAF0")):
            ws.conditional_formatting.add(area, CellIsRule(operator="equal", formula=[f'"{words[status]}"'], fill=PatternFill("solid", bgColor=colour)))

    def save(self, path):
        """openpyxl stores no results for formulas; previews and scripts need them, so write them into the sheets."""
        plain = path.with_suffix(".tmp")
        self.wb.save(plain)
        left = dict(self.cached)
        with zipfile.ZipFile(plain) as source, zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as target:
            for item in source.infolist():
                data = source.read(item.filename)
                match = re.fullmatch(r"xl/worksheets/sheet(\d+)\.xml", item.filename)
                if match:
                    title = self.wb.sheetnames[int(match[1]) - 1]
                    fill = lambda m: f"{m[1]}<v>{left.pop((title, m[2]))}</v>"
                    data = re.sub(r'(<c r="([A-Z]+\d+)"[^>]*><f>[^<]*</f>)<v\s*(?:/>|></v>)', fill, data.decode("utf-8")).encode("utf-8")
                target.writestr(item, data)
        plain.unlink()
        if left:
            raise RuntimeError(f"{len(left)} formula results were not stored")


def quoted(title):
    return "'" + title.replace("'", "''") + "'"


def write_xlsx(report, words):
    d, book, n = report.data, Book(), len(report.data["cases"])
    names = {g["id"]: f"{g['id']}. {g['name']}" for g in d["groups"]}
    summary, cases = book.sheet(words["sheet_summary"]), book.sheet(words["sheet_cases"])

    rows = []
    for c in d["cases"]:
        folder = (f"{len(c['screenshots'])}", c["screenshots"][0]["file"]) if c["screenshots"] else ""
        rows.append([str(c["id"]), names[c["group"]], c["name"], c.get("steps") or "", c.get("expected") or "", c.get("actual") or test_text(c, words), words[c["status"]],
                     folder, ", ".join(dict.fromkeys(s["when"][:10] for s in c["screenshots"] if s["when"])), test_text(c, words),
                     (c["files"][0]["caption"], c["files"][0]["file"]) if c["files"] else "", str(c.get("ref") or ""), c.get("note") or ""])
    book.table(cases, 1, [words[k] for k in ("id", "group", "sheet_cases", "steps", "expected", "actual", "status", "screenshots", "taken", "automated", "evidence", "ref", "note")],
               rows, [10, 24, 34, 44, 38, 44, 13, 10, 12, 18, 24, 15, 44])
    cases.freeze_panes, cases.auto_filter.ref = "D2", f"A1:M{n + 1}"
    book.colours(cases, f"G2:G{n + 1}", words)

    summary["A1"], summary["A2"] = d["title"], f"{words['made_on']}: {day(d['date'], words)}"
    summary["A1"].font, summary["A2"].font = Font(name=book.FONT, bold=True, size=14), Font(name=book.FONT, size=10, color="5B6578")
    top, last, ref = 4, 4 + len(names), quoted(cases.title)
    group_area, status_area = f"{ref}!$B$2:$B${n + 1}", f"{ref}!$G$2:$G${n + 1}"
    rows = []
    for r, (gid, name) in enumerate(names.items(), top + 1):
        own = collections.Counter(c["status"] for c in d["cases"] if c["group"] == gid)
        size = sum(own.values())
        row = [name, {"formula": f"=SUMPRODUCT(--({group_area}=$A{r}))", "value": size}]
        row += [{"formula": f"=SUMPRODUCT(({group_area}=$A{r})*({status_area}={col}${top}))", "value": own[s]} for col, s in zip("CDEF", STATUSES)]
        rows.append(row + [{"formula": f"=IF(B{r}=0,0,C{r}/B{r})", "value": own["pass"] / size if size else 0}])
    sums = [n] + [report.counts[s] for s in STATUSES]
    rows.append([words["total"]] + [{"formula": f"=SUM({col}{top + 1}:{col}{last})", "value": v} for col, v in zip("BCDEF", sums)]
                + [{"formula": f"=IF(B{last + 1}=0,0,C{last + 1}/B{last + 1})", "value": report.counts["pass"] / n}])
    book.table(summary, top, [words["group"], words["cases"]] + [words[s] for s in STATUSES] + [words["rate"]], rows, [46, 11, 11, 14, 12, 12, 12], bold_last=True)
    for r in range(top + 1, last + 2):
        summary.cell(r, 7).number_format = "0%"

    if report.tests:
        ws, by_source = book.sheet(words["sheet_tests"]), collections.defaultdict(collections.Counter)
        for t in report.tests:
            by_source[(t["suite"], t["source"])][t["status"]] += 1
        kinds, end = ("passed", "failed", "skipped"), len(by_source) + 1
        rows = [[suite, source] + [c[k] for k in kinds] + [{"formula": f"=SUM(C{r}:E{r})", "value": sum(c.values())}] for r, ((suite, source), c) in enumerate(sorted(by_source.items()), 2)]
        rows.append([words["total"], ""] + [{"formula": f"=SUM({col}2:{col}{end})", "value": v} for col, v in zip("CDEF", [report.totals[k] for k in kinds] + [len(report.tests)])])
        book.table(ws, 1, [words[k] for k in ("suite", "test_file", "passed", "failed", "skipped", "total")], rows, [20, 72, 10, 11, 10, 10], bold_last=True)
        ws.auto_filter.ref = f"A1:F{end}"
    failed = [(t, reason) for reason, tests in report.failures for t in tests] + [(t, words["unexplained"]) for t in report.unexplained]
    if failed:
        book.table(book.sheet(words["sheet_failed"]), 1, [words["suite"], words["test"], words["why_failed"]],
                   [[t["suite"], f"{t['source']}::{t['name']}", reason] for t, reason in failed], [20, 100, 80])
    if d["defects"]:
        first = lambda x, k: (words[k], x[k][0]) if x.get(k) else ""
        book.table(book.sheet(words["sheet_defects"]), 1, [words[k] for k in ("date", "defect", "fix", "status")] + [f"{words['evidence']}: {words[k]}" for k in ("before", "after")] + [words["sheet_cases"]],
                   [[day(x["date"], words), x["summary"], x.get("fix") or "", words[x["status"]], first(x, "before"), first(x, "after"), x.get("case") or ""] for x in d["defects"]], [12, 80, 44, 12, 18, 18, 11])

    ws = book.sheet(words["sheet_tester"])
    book.table(ws, 1, [words[k] for k in ("id", "sheet_cases", "steps", "expected", "internal", "tester", "tested_on", "tester_result", "note")],
               [[str(c["id"]), c["name"], c.get("steps") or "", c.get("expected") or "", words[c["status"]], None, None, None, None] for c in d["cases"]], [10, 36, 46, 40, 16, 20, 13, 18, 40])
    choice = DataValidation(type="list", formula1='"' + ",".join(words[s] for s in STATUSES) + '"', allow_blank=True)
    ws.add_data_validation(choice)
    choice.add(f"H2:H{n + 1}")
    book.colours(ws, f"E2:E{n + 1}", words)
    book.colours(ws, f"H2:H{n + 1}", words)
    ws.cell(n + 3, 1, words["tester_help"]).font = Font(name=book.FONT, size=10, italic=True)
    book.save(report.root / XLSX)


# ---------------------------------------------------------------- PDF
def find_browser():
    names = ("google-chrome", "chromium", "chromium-browser", "microsoft-edge", "msedge", "chrome")
    places = [f"{os.environ.get(v, '')}/{p}" for v in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA") for p in ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe")]
    places += ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"]
    return next(filter(None, map(shutil.which, names)), None) or next((p for p in places if Path(p).is_file()), None)


def write_pdf(report, page, browser):
    """Print a copy without file links: in a PDF they would show the folders of this computer and open nowhere else."""
    page = re.sub(r'<a href="(?!#|https?:|mailto:)[^"]*">', "<a>", page).replace(' loading="lazy"', "")
    copy = report.root / ".print.html"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        made = Path(temp) / "report.pdf"
        try:
            copy.write_text(page, encoding="utf-8")
            command = [browser, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={temp}/profile", "--no-pdf-header-footer", f"--print-to-pdf={made}", copy.as_uri()]
            run = subprocess.run(command, capture_output=True, timeout=180)
        finally:
            copy.unlink(missing_ok=True)
        if not made.is_file() or not made.stat().st_size:
            raise ReportError("the browser wrote no PDF: " + run.stderr.decode("utf-8", "replace")[-400:])
        shutil.copyfile(made, report.root / PDF)


def main():
    utf8_output()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("report")
    parser.add_argument("--no-pdf", action="store_true")
    parser.add_argument("--browser", help="Chrome, Chromium or Edge, when it is not found by itself")
    args = parser.parse_args()
    report = load(args.report)
    words = labels_for(report.data)
    for case in report.data["cases"]:
        for shot in case["screenshots"]:
            shot["when"] = day(report.taken(shot), words)
    page = write_html(report, words)
    write_xlsx(report, words)
    done = [HTML, XLSX]
    if args.no_pdf:
        print("NOTE: report.pdf was not written" + (" and the one in the folder is now out of date" if (report.root / PDF).exists() else ""))
    else:
        browser = args.browser or find_browser()
        if not browser:
            raise ReportError("report.html and test-cases.xlsx are written, but no Chrome, Chromium or Edge was found for the PDF. Give --browser PATH or use --no-pdf")
        write_pdf(report, page, browser)
        done.append(PDF)
    print("cases", {s: report.counts[s] for s in STATUSES}, "| automated", dict(report.totals), "| screenshots", len(report.shots))
    print("written:", ", ".join(f"{f} ({(report.root / f).stat().st_size // 1024} KB)" for f in done))


if __name__ == "__main__":
    try:
        main()
    except ReportError as error:
        sys.exit(f"ERROR: {error}")

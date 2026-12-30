"""Check a finished report folder before it is handed over.

    python check_report.py REPORT_DIR [--env FILE ...] [--preview DIR]     # links, totals, freshness, secrets
    python check_report.py REPORT_DIR --snapshot before.json               # before an update: remember every file
    python check_report.py REPORT_DIR --compare before.json                # after it: list what changed
"""
import argparse
import hashlib
import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

from openpyxl import load_workbook

from report_data import STATUSES, ReportError, load, utf8_output

TEXT = {".txt", ".log", ".xml", ".json", ".html", ".csv", ".md", ".yml", ".yaml", ".har"}
SECRETS = {
    "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "access key": r"\b(?:AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{30,}|glpat-[\w-]{20,}|sk-[\w-]{20,}|xox[abprs]-[\w-]{10,}|AIza[\w-]{35})",
    "signed token": r"\beyJ[\w-]{10,}\.eyJ[\w-]{10,}\.[\w-]{10,}",
    "password in an address": r"\b[a-z][a-z0-9+.-]*://[^\s:/@'\"]+:[^\s@/'\"]{3,}@",
    "password or secret": r"(?i)\b[\w-]*(?:password|passwd|secret|api[_-]?key|access[_-]?token)[\w-]*[\"']?\s*[:=]\s*[\"']?(?!\*|<|\$|\{|null|none|true|false|undefined)[^\s\"',;&<>]{6,}",
}
FOLDERS = r"(?i)\b[A-Z]:[\\/]+Users[\\/]+[^\\/\s\"'<>]+|(?<![\w.])/(?:home|Users)/[^/\s\"'<>]+"


def fingerprint(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.rglob("*")) if p.is_file()}


def compare(root, saved):
    old, new = json.loads(Path(saved).read_text(encoding="utf-8")), fingerprint(root)
    for title, names in (("changed", [n for n in new if n in old and new[n] != old[n]]), ("added", [n for n in new if n not in old]), ("removed", [n for n in old if n not in new])):
        print(f"{title}: {len(names)}")
        for name in names:
            print("   ", name)
    print("same as before:", sum(1 for n in new if old.get(n) == new[n]))


def env_values(paths):
    """Values that look secret, from .env files. Only compared, never printed."""
    values = {}
    for path in paths:
        for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
            match = re.match(r"\s*(?:export\s+)?(\w*(?:KEY|SECRET|TOKEN|PASS|PWD|URI|URL|DSN)\w*)\s*=\s*[\"']?(.+?)[\"']?\s*$", line, re.I)
            if match and len(match[2]) >= 8 and not re.fullmatch(r"https?://[^@]*", match[2]):
                values[match[1]] = match[2]
    return values


def scan(root, env):
    """(place, kind) for text that should not leave the team. The text itself is not returned."""
    secrets, folders = [], []
    for path in sorted(root.rglob("*")):
        if path.suffix.lower() not in TEXT or not path.is_file():
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            place = f"{path.relative_to(root).as_posix()}:{number}"
            secrets += [(place, kind) for kind, pattern in SECRETS.items() if re.search(pattern, line)]
            secrets += [(place, f"value of {name}") for name, value in env.items() if value in line]
            if re.search(FOLDERS, line):
                folders.append(place)
    return secrets, folders


def main():
    utf8_output()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("report")
    parser.add_argument("--env", nargs="*", default=[], help=".env files whose values must not appear in the folder")
    parser.add_argument("--preview", help="write pictures of the PDF pages here")
    parser.add_argument("--snapshot")
    parser.add_argument("--compare")
    args = parser.parse_args()
    root = Path(args.report).resolve()
    if args.snapshot:
        files = fingerprint(root)
        Path(args.snapshot).write_text(json.dumps(files, indent=1), encoding="utf-8")
        return print(f"{len(files)} files remembered in {args.snapshot}")
    if args.compare:
        return compare(root, args.compare)

    report, problems = load(root), []
    page_path, book_path, pdf_path = (root / n for n in ("report.html", "test-cases.xlsx", "report.pdf"))
    for path in (page_path, book_path):
        if not path.is_file():
            raise ReportError(f"{path.name} is missing: run build_report.py first")

    page = page_path.read_text(encoding="utf-8")
    if f'content="{report.digest.hexdigest()}"' not in page:
        problems.append("report.json or a test result is newer than the report: run build_report.py again")
    links = {html.unescape(x) for x in re.findall(r'(?:href|src)="([^"]+)"', page)}
    ids = set(re.findall(r'\bid="([^"]+)"', page))
    for name in sorted(links):
        if name.startswith("#"):
            ok = name[1:] in ids
        else:
            ok = bool(re.match(r"(?i)https?:|mailto:", name)) or (root / unquote(name)).exists()
        if not ok:
            problems.append(f"report.html: broken link {name}")

    values = load_workbook(book_path, data_only=True)
    for sheet in values:
        for row in sheet.iter_rows():
            for cell in row:
                if cell.hyperlink and cell.hyperlink.target and not (root / unquote(cell.hyperlink.target)).exists():
                    problems.append(f"test-cases.xlsx: broken link in {sheet.title}!{cell.coordinate}")
    summary = values.worksheets[0]
    totals = [c.value for c in summary[5 + len(report.data["groups"])]][1:6]
    expected = [len(report.data["cases"])] + [report.counts[s] for s in STATUSES]
    if totals != expected:
        problems.append(f"test-cases.xlsx: totals {totals}, report.json says {expected}")

    if pdf_path.is_file():
        if pdf_path.stat().st_mtime < page_path.stat().st_mtime:
            problems.append("report.pdf is older than report.html")
        try:
            import pypdfium2
        except ImportError:
            print("NOTE: pypdfium2 is not installed, so the PDF was not opened")
        else:
            pdf = pypdfium2.PdfDocument(pdf_path)
            text = "".join(p.get_textpage().get_text_range() for p in pdf)
            lost = [c["id"] for c in report.data["cases"] if str(c["id"]) not in text]
            if lost:
                problems.append(f"report.pdf: missing cases {', '.join(lost)}")
            print(f"PDF: {len(pdf)} pages")
            if args.preview:
                folder = Path(args.preview)
                folder.mkdir(parents=True, exist_ok=True)
                for n, sheet in enumerate(pdf, 1):
                    sheet.render(scale=900 / sheet.get_width()).to_pil().convert("RGB").save(folder / f"page-{n:03d}.jpg", quality=85)
            pdf.close()
    else:
        print("NOTE: there is no report.pdf")

    secrets, folders = scan(root, env_values(args.env))
    for place, kind in secrets[:40]:
        problems.append(f"{place}: looks like a {kind}")
    if len(secrets) > 40:
        problems.append(f"... and {len(secrets) - 40} more places that look like a secret")
    if folders:
        print(f"NOTE: {len(folders)} lines show a personal folder of a computer, first {folders[0]}")

    used = {unquote(x) for x in links}
    pictures = [p for p in (root / "evidence" / "screenshots").rglob("*") if p.is_file()]
    unused = [p for p in pictures if p.relative_to(root).as_posix() not in used]
    if unused:
        print(f"NOTE: {len(unused)} of {len(pictures)} pictures are not used by any case, first {unused[0].relative_to(root).as_posix()}")
    print(f"links {len(links)} | cases {expected[0]} | pictures are not scanned for secrets: look at them")
    if problems:
        sys.exit("PROBLEMS:\n  - " + "\n  - ".join(problems))
    print("OK")


if __name__ == "__main__":
    try:
        main()
    except ReportError as error:
        sys.exit(f"ERROR: {error}")

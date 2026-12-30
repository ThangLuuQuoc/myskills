"""Load report.json, check it, and read the JUnit files. Shared by build_report.py and check_report.py."""
import collections
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

STATUSES = ("pass", "partial", "fail", "not_run")
KEYS = {
    "report": {"lang", "labels", "title", "date", "version", "summary", "highlights", "limits", "groups", "cases",
               "automated", "defects", "sections", "environment"},
    "version": {"text", "since"},
    "highlight": {"value", "label"},
    "group": {"id", "name"},
    "case": {"id", "group", "name", "steps", "expected", "actual", "status", "note", "ref", "screenshots", "files", "automated"},
    "file": {"file", "caption", "taken"},
    "automated": {"text", "suites", "failure_reasons"},
    "suite": {"name", "junit"},
    "reason": {"reason", "tests"},
    "defect": {"date", "summary", "fix", "status", "case", "before", "after"},
    "section": {"title", "text", "columns", "rows"},
    "environment": {"name", "text"},
}
TAKEN = re.compile(r"(\d{4}-\d{2}-\d{2})/(\d{2})h(\d{2})")


class ReportError(Exception):
    pass


def utf8_output():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


def glob_regex(pattern):
    """Only * is special: test names often hold [ ] and ?."""
    return re.compile(".*".join(re.escape(part) for part in pattern.split("*")), re.S)


def read_junit(path):
    """Yield one dict per test. The same name twice in one file gives two tests."""
    seen = collections.Counter()
    root = ET.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else []
    suites += [s for s in root.iter("testsuite") if s is not root]
    for suite in suites:
        for case in suite.findall("testcase"):
            status, message = "passed", ""
            for child in case:
                if child.tag in ("failure", "error"):
                    status, message = "failed", child.get("message") or (child.text or "")
                elif child.tag == "skipped" and status == "passed":
                    status, message = "skipped", child.get("message") or ""
            name = case.get("name") or "?"
            source = (case.get("file") or suite.get("file") or case.get("classname") or suite.get("name") or "?").replace("\\", "/")
            ids = {f"{x}::{name}" for x in (source, case.get("classname")) if x}
            key = (source, case.get("classname"), name)
            seen[key] += 1
            yield {"key": key + (seen[key],), "source": source, "name": name, "ids": ids, "status": status, "message": message.strip()}


class Report:
    def __init__(self, folder):
        self.root = Path(folder).resolve()
        self.errors, self.warnings = [], []
        path = self.root / "report.json"
        if not path.is_file():
            raise ReportError(f"Not found: {path}")
        try:
            self.data = json.loads(path.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as error:
            raise ReportError(f"report.json is not valid JSON: {error}") from error
        self.digest = hashlib.sha256(path.read_bytes())
        self._check_shape()
        if self.errors:      # the rest needs the right shape
            return
        self._read_tests()
        self._check_cases()
        self._check_defects()
        self._explain_failures()

    # ------------------------------------------------------------ shape
    def _keys(self, item, kind, where, required=()):
        if not isinstance(item, dict):
            self.errors.append(f"{where}: must be an object")
            return False
        for key in sorted(set(item) - KEYS[kind]):
            self.errors.append(f"{where}: unknown key '{key}' (known: {', '.join(sorted(KEYS[kind]))})")
        for key in required:
            if item.get(key) in (None, "", []):
                self.errors.append(f"{where}: '{key}' is missing")
        return True

    def _items(self, holder, key, kind, where, required=()):
        items = holder.get(key) or []
        if not isinstance(items, list):
            self.errors.append(f"{where}.{key}: must be a list")
            return
        for n, item in enumerate(items, 1):
            self._keys(item, kind, f"{where}.{key}[{n}]", required)

    def _date(self, value, where):
        try:
            date.fromisoformat(str(value))
        except ValueError:
            self.errors.append(f"{where}: '{value}' is not a date like 2030-01-31")

    def _check_shape(self):
        d = self.data
        if not self._keys(d, "report", "report", ("title", "date", "limits", "groups", "cases")):
            return
        d.setdefault("lang", "en")
        for key in ("highlights", "defects", "sections", "environment"):
            d[key] = d.get(key) or []
        d["version"], d["automated"] = d.get("version") or {}, d.get("automated") or {}
        if d.get("date"):
            self._date(d["date"], "report.date")
        if self._keys(d["version"], "version", "version") and d["version"].get("since"):
            self._date(d["version"]["since"], "version.since")
        if self._keys(d["automated"], "automated", "automated"):
            self._items(d["automated"], "suites", "suite", "automated", ("name", "junit"))
            self._items(d["automated"], "failure_reasons", "reason", "automated", ("reason", "tests"))
        self._items(d, "highlights", "highlight", "report", ("value", "label"))
        self._items(d, "groups", "group", "report", ("id", "name"))
        self._items(d, "cases", "case", "report", ("id", "group", "name", "status"))
        self._items(d, "defects", "defect", "report", ("date", "summary", "status"))
        self._items(d, "sections", "section", "report", ("title",))
        self._items(d, "environment", "environment", "report", ("name", "text"))
        for case in d["cases"] if isinstance(d.get("cases"), list) else []:
            if isinstance(case, dict):
                for key in ("screenshots", "files"):
                    self._items(case, key, "file", str(case.get("id")), ("file", "caption"))

    # ------------------------------------------------------------ files
    def file(self, name, where):
        """A file of the report folder, or None with an error."""
        path = (self.root / name).resolve()
        if "\\" in name or Path(name).is_absolute() or self.root not in path.parents:
            self.errors.append(f"{where}: '{name}' must be a path inside the report folder, written with /")
        elif not path.exists():
            self.errors.append(f"{where}: '{name}' does not exist")
        else:
            return path
        return None

    @staticmethod
    def taken(item):
        """'2030-01-31 14:05' from the item, or from .../2030-01-31/14h05_name.png, or ''."""
        if item.get("taken"):
            return str(item["taken"])
        match = TAKEN.search(item["file"])
        return f"{match[1]} {match[2]}:{match[3]}" if match else ""

    # ------------------------------------------------------------ automated tests
    def _read_tests(self):
        self.tests, self.reruns, self.recovered = [], 0, 0
        for suite in self.data["automated"].get("suites") or []:
            found, patterns = {}, suite["junit"] if isinstance(suite["junit"], list) else [suite["junit"]]
            for pattern in patterns:
                paths = sorted(self.root.glob(pattern)) if "*" in pattern else [self.file(pattern, f"suite {suite['name']}")]
                if not paths:
                    self.errors.append(f"suite {suite['name']}: no file matches '{pattern}'")
                for path in filter(None, paths):
                    self.digest.update(path.read_bytes())
                    try:
                        tests = list(read_junit(path))
                    except ET.ParseError as error:
                        self.errors.append(f"{path.name}: not a readable XML file ({error})")
                        continue
                    if not tests:
                        self.errors.append(f"{path.name}: holds no test")
                    for test in tests:      # a later file replaces the same test of an earlier one
                        old = found.get(test["key"])
                        if old:
                            self.reruns += 1
                            self.recovered += old["status"] == "failed" and test["status"] == "passed"
                        found[test["key"]] = {**test, "suite": suite["name"]}
            self.tests += found.values()
        self.totals = collections.Counter(t["status"] for t in self.tests)

    def match(self, pattern, where, among=None):
        regex = glob_regex(pattern)
        found = [t for t in (self.tests if among is None else among) if any(regex.fullmatch(i) for i in t["ids"])]
        if not found:
            self.errors.append(f"{where}: no {'test' if among is None else 'failed test'} matches '{pattern}'")
        return found

    # ------------------------------------------------------------ test cases
    def _check_cases(self):
        d = self.data
        groups = [g["id"] for g in d["groups"]]
        for name, ids in (("group", groups), ("case", [c["id"] for c in d["cases"]])):
            for key, n in collections.Counter(ids).items():
                if n > 1:
                    self.errors.append(f"{name} id '{key}' is used {n} times")
        since, outdated = d["version"].get("since"), []
        for case in d["cases"]:
            cid = case["id"]
            if not re.fullmatch(r"[\w.-]+", str(cid)):
                self.errors.append(f"{cid}: an id may hold letters, digits, dot, dash and underscore only")
            if case["group"] not in groups:
                self.errors.append(f"{cid}: group '{case['group']}' is not in groups")
            if case["status"] not in STATUSES:
                self.errors.append(f"{cid}: status '{case['status']}' must be one of {', '.join(STATUSES)}")
            shots, files = case.setdefault("screenshots", []), case.setdefault("files", [])
            for item in shots + files:
                self.file(item["file"], cid)
            times = [self.taken(s) for s in shots]
            if "" in times:
                self.warnings.append(f"{cid}: a screenshot has no time; set 'taken' or use a yyyy-mm-dd/HHhMM_ name")
            tests = {t["suite"] + repr(t["key"]): t for p in case.get("automated") or [] for t in self.match(p, cid)}
            case["tests"] = list(tests.values())
            count = case["count"] = collections.Counter(t["status"] for t in case["tests"])
            if case["status"] == "pass":
                if count["failed"]:
                    self.errors.append(f"{cid}: marked pass, but {count['failed']} of its automated tests failed")
                if not (shots or files or count["passed"]):
                    self.errors.append(f"{cid}: marked pass without any evidence (screenshot, file or passed automated test)")
                if not case.get("actual") and not count["passed"]:
                    self.errors.append(f"{cid}: marked pass, but 'actual' does not say what was seen")
                if since and shots and not files and not count["passed"] and all(t and t[:10] < since for t in times):
                    outdated.append(cid)
            elif case["status"] in STATUSES and not case.get("note"):
                self.errors.append(f"{cid}: status {case['status']} needs a 'note' that says why")
        if outdated:
            self.warnings.append(f"{len(outdated)} cases marked pass have only screenshots older than the version under test ({since}): {', '.join(outdated)}")
        for gid in groups:
            if not any(c["group"] == gid for c in d["cases"]):
                self.warnings.append(f"group {gid} has no test case")
        self.counts = collections.Counter(c["status"] for c in d["cases"])
        self.shots = {s["file"]: self.taken(s) for c in d["cases"] for s in c["screenshots"]}
        self.old_shots = sum(1 for t in self.shots.values() if since and t and t[:10] < since)

    def _check_defects(self):
        ids = {c["id"] for c in self.data["cases"]}
        for n, defect in enumerate(self.data["defects"], 1):
            where = f"defects[{n}]"
            self._date(defect["date"], where)
            if defect["status"] not in ("fixed", "open"):
                self.errors.append(f"{where}: status must be fixed or open")
            if defect["status"] == "fixed" and not defect.get("fix"):
                self.errors.append(f"{where}: marked fixed, but 'fix' does not say how")
            if defect.get("case") and defect["case"] not in ids:
                self.errors.append(f"{where}: case '{defect['case']}' is not in cases")
            for name in (defect.get("before") or []) + (defect.get("after") or []):
                self.file(name, where)

    def _explain_failures(self):
        left = [t for t in self.tests if t["status"] == "failed"]
        self.failures = []
        for reason in self.data["automated"].get("failure_reasons") or []:
            tests = []
            for pattern in reason["tests"]:
                found = self.match(pattern, "failure_reasons", left)
                tests += found
                left = [t for t in left if t not in found]
            self.failures.append((reason["reason"], tests))
        self.unexplained = left
        if left:
            self.warnings.append(f"{len(left)} failed automated tests have no reason in automated.failure_reasons")


def load(folder):
    """The checked report. Prints the warnings; stops when something is wrong."""
    report = Report(folder)
    if report.errors:
        more = [f"... and {len(report.errors) - 20} more"] if len(report.errors) > 20 else []
        raise ReportError("report.json has to be corrected first:\n  - " + "\n  - ".join(report.errors[:20] + more))
    for warning in report.warnings:
        print("WARNING:", warning)
    return report

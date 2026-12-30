"""The words of the report. 'labels' in report.json replaces any of them, for another language or a house style."""
LABELS = {
    "vi": {
        "pass": "Đạt", "partial": "Đạt một phần", "fail": "Không đạt", "not_run": "Chưa chạy",
        "date_format": "%d/%m/%Y", "made_on": "Ngày lập", "version": "Phiên bản được thử",
        "headline": "{passed}/{total} testcase đạt, {partial} đạt một phần, {failed} không đạt, {not_run} chưa chạy.",
        "cases_passed": "testcase đạt", "tests_passed": "bài tự động đạt, {failed} không đạt, {skipped} bỏ qua",
        "screenshots_count": "ảnh màn hình", "by_group": "Kết quả theo yêu cầu", "id": "Mã", "group": "Yêu cầu", "cases": "Testcase",
        "missing": "Còn thiếu", "total": "Tổng", "full_table": "Bảng đầy đủ từng bước nằm trong {file}.",
        "limits": "Những gì báo cáo này chưa chứng minh",
        "old_screenshots": "{old} trong {total} ảnh màn hình chụp trước ngày {since}, trên các phiên bản trước phiên bản được thử. Mỗi ảnh có ghi ngày giờ.",
        "automated": "Test tự động", "suite": "Bộ test", "passed": "Đạt", "failed": "Không đạt", "skipped": "Bỏ qua",
        "reruns": "{reruns} bài được chạy lại và tính theo lần chạy sau, trong đó {recovered} bài lần đầu không đạt.",
        "why_failed": "Vì sao không đạt", "count": "Số bài", "unexplained": "Chưa rõ nguyên nhân",
        "defects": "Lỗi gặp khi thử", "defect": "Lỗi", "fix": "Bản sửa", "date": "Ngày", "evidence": "Bằng chứng", "status": "Trạng thái",
        "fixed": "Đã sửa", "open": "Chưa sửa", "before": "lúc lỗi", "after": "sau khi sửa",
        "details": "Chi tiết từng testcase", "steps": "Cách thử", "expected": "Mong đợi", "actual": "Kết quả", "note": "Ghi chú", "ref": "Tham chiếu",
        "case_tests": "{passed} bài tự động đạt", "case_tests_more": "{failed} không đạt, {skipped} bỏ qua",
        "environment": "Môi trường và cách chạy lại",
        "sheet_summary": "Tổng hợp", "sheet_cases": "Testcase", "sheet_tests": "Test tự động", "sheet_failed": "Bài không đạt",
        "sheet_defects": "Lỗi", "sheet_tester": "Người test điền", "rate": "Tỷ lệ đạt", "screenshots": "Ảnh", "taken": "Ngày chụp",
        "test_file": "Tệp hoặc nhóm test", "test": "Bài test", "internal": "Kết quả đã ghi", "tester": "Người test", "tested_on": "Ngày thử",
        "tester_result": "Kết quả của người test",
        "tester_help": "Người test điền bốn cột cuối. Ví dụ: Nguyễn Văn A, 31/01/2030, Đạt, ghi chú để trống nếu không có gì khác thường.",
    },
    "en": {
        "pass": "Pass", "partial": "Partial", "fail": "Fail", "not_run": "Not run",
        "date_format": "%Y-%m-%d", "made_on": "Date", "version": "Version under test",
        "headline": "{passed} of {total} test cases pass, {partial} partial, {failed} fail, {not_run} not run.",
        "cases_passed": "test cases pass", "tests_passed": "automated tests pass, {failed} fail, {skipped} skipped",
        "screenshots_count": "screenshots", "by_group": "Results by requirement", "id": "ID", "group": "Requirement", "cases": "Test cases",
        "missing": "Still open", "total": "Total", "full_table": "The full table with every step is in {file}.",
        "limits": "What this report does not prove",
        "old_screenshots": "{old} of {total} screenshots were taken before {since}, on versions older than the one under test. Each one shows its date and time.",
        "automated": "Automated tests", "suite": "Suite", "passed": "Pass", "failed": "Fail", "skipped": "Skipped",
        "reruns": "{reruns} tests were run again and count by the later run; {recovered} of them failed the first time.",
        "why_failed": "Why they fail", "count": "Tests", "unexplained": "Cause not known yet",
        "defects": "Defects found while testing", "defect": "Defect", "fix": "Fix", "date": "Date", "evidence": "Evidence", "status": "Status",
        "fixed": "Fixed", "open": "Open", "before": "with the defect", "after": "after the fix",
        "details": "Test case details", "steps": "Steps", "expected": "Expected", "actual": "Actual", "note": "Note", "ref": "Reference",
        "case_tests": "{passed} automated test(s) pass", "case_tests_more": "{failed} fail, {skipped} skipped",
        "environment": "Environment and how to run it again",
        "sheet_summary": "Summary", "sheet_cases": "Test cases", "sheet_tests": "Automated tests", "sheet_failed": "Failed tests",
        "sheet_defects": "Defects", "sheet_tester": "Tester sign-off", "rate": "Pass rate", "screenshots": "Screenshots", "taken": "Taken on",
        "test_file": "File or class", "test": "Test", "internal": "Recorded result", "tester": "Tester", "tested_on": "Tested on",
        "tester_result": "Tester's result",
        "tester_help": "The tester fills in the last four columns. Example: Alex Doe, 2030-01-31, Pass, comment left empty when nothing stands out.",
    },
}


def labels_for(data):
    lang = data["lang"]
    base, own = LABELS.get(lang), data.get("labels") or {}
    if base is None:
        missing = sorted(set(LABELS["en"]) - set(own))
        if missing:
            raise SystemExit(f"No built-in words for '{lang}'. Give them in 'labels': {', '.join(missing)}")
        base = LABELS["en"]
    unknown = sorted(set(own) - set(base))
    if unknown:
        raise SystemExit(f"Unknown keys in 'labels': {', '.join(unknown)}")
    return {**base, **own}

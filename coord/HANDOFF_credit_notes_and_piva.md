---
task_id: TASK_credit_notes_and_piva
status: NEEDS_REVIEW
timestamp: 2026-12-28T12:05:00+01:00
agent: Claude Code
---

## files_modified
- src/fatturapa_mcp/tools/report.py
- src/fatturapa_mcp/tools/check_piva.py
- tests/acceptance/test_audit.py (xfail marker of defect 2 only)
- README.md, CHANGELOG.md

## tests_added
- tests/test_report.py::TestGenerateInvoiceReportCreditNotes (3 cases)
- tests/test_check_piva.py::TestCheckPiva::test_all_zeros_is_rejected
- tests/test_check_piva.py::TestCheckPiva::test_non_ascii_digits_are_rejected (3 cases)

## quality_gates
- ruff: PASS
- mypy: PASS
- pytest: PASS (216 passed, 3 xfailed on 3.11, 3.12 and 3.13)
- bandit: PASS (0 findings)
- pip-audit: not re-run, dependencies unchanged

## notes
- A credit note reduces the totals even when its amounts are written negative.
- `test_all_zeros_passes_checksum` asserted the old behaviour and was replaced.
- After the next PyPI release, mark the matching checks in
  `verifica/verifica_pypi.py` as "ok".

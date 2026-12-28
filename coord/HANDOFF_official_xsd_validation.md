---
task_id: TASK_official_xsd_validation
status: NEEDS_REVIEW
timestamp: 2026-12-28T10:30:00+01:00
agent: Claude Code
---

## files_modified
- src/fatturapa_mcp/tools/validate.py
- src/fatturapa_mcp/schemas/README.md
- src/fatturapa_mcp/schemas/FatturaPA_v1.2.xsd (removed stub)
- src/fatturapa_mcp/schemas/FatturaPA_v1.3.xsd (removed stub)
- tests/test_validate.py
- tests/acceptance/test_audit.py (xfail markers only)
- tests/acceptance/test_validation_schemas.py (xfail markers only)
- pyproject.toml, docker-compose.yml
- README.md, SPEC.md, CHANGELOG.md

## tests_added
- tests/test_validate.py::TestValidateInvoice::test_v13_namespace_is_rejected
- tests/test_validate.py::TestValidateInvoice::test_declared_encoding_does_not_garble_accents
- tests/test_validate.py::TestValidateInvoice::test_signature_is_checked_with_the_bundled_schema
- tests/test_validate.py::TestValidateInvoice::test_entity_reference_is_reported
- tests/test_validate.py::TestValidateInvoice::test_error_list_is_capped

## quality_gates
- ruff: PASS
- mypy: PASS (3.11, 3.12, 3.13)
- pytest: PASS (209 passed, 4 xfailed on each version; coverage: 95%)
- bandit: PASS (0 findings)
- pip-audit: PASS

## notes
- 15 xfail markers removed: defect 1, the wave 5 validation contract, and
  defect 5. The remaining 4 are defects 2, 3, 4 and 6.
- Defect 5 (declared encoding) had to be fixed here: with the real schema, a
  garbled accent made a valid windows-1252 invoice fail. The parser is shared
  with extraction and anomalies, so they benefit too. Files read through
  `file_path` must still be UTF-8.
- The schema loader is adapted from bollette-sdi, by the same author.
- The default `reference_date` is the server's local date.
- mypy no longer pins `python_version = "3.11"`: rpds-py 2026.12.2 (2026-12-24)
  ships stubs with Python 3.12 syntax and made the gate fail on 3.12 and 3.13.
- After the next PyPI release, update `verifica/verifica_pypi.py`: the two
  validation checks marked "limite noto" are now solved.
- An independent review found that entity references crashed the schema
  validator and that the error list was unbounded; both are fixed and tested.

# Testing and verification

[Return to README](../README.md)

## Historical acceptance evidence

| Evidence | Result |
|---|---|
| Combined automated suite | 880 passed, one warning, 11.82 seconds |
| Final database verification | 44 checks passed |
| Manual dashboard regression | 13 checks passed (development acceptance record) |

The warning concerns deprecated hook configuration in Dash's pytest plugin, not a failed application assertion. These results are preserved from the submitted enhancement; they were not rerun during portfolio packaging.

## Coverage

Fourteen unit test modules cover field and query validation, writes, record identifiers, bulk operations, errors, pagination, sorting, filter composition and breed distribution. Seven integration test modules exercise live database infrastructure, CRUD, security, bulk operations, pagination, sorting/filtering and aggregation. The fixture uses `aac_cs499_test` with a unique `animals_test_` collection per test, checks the namespace, and removes its assigned collection during cleanup.

The final verification script checks dataset preservation, index fields, pagination and navigation, sorting, rescue filter counts, aggregation correctness, validation and test isolation. Historical manual checks exercised the dashboard's original and enhanced workflows, including filters, page navigation, sorting, chart and map behavior.

## Commands (optional)

From the configured environment at repository root:

```powershell
python -m pytest tests/ -q
python -m pytest tests/integration/ -m integration -q
python -m pytest tests/ -m "integration or not integration" -q
python verify_final_enhancement.py
```

The default pytest configuration excludes integration tests. The integration fixture uses localhost:27017 regardless of the application's `.env`; verify that this endpoint is a disposable local server before running it. Final verification expects `aac.animals`, the original dataset and the configured index. Do not use production data. The test namespace checks reduce accidental interference but are not server-level isolation.

## Evidence files

- [Automated test log](../final_test_results.txt)
- [Final verification log](../final_verification_results.txt)
- [Verification script](../verify_final_enhancement.py)
- [pytest configuration](../pytest.ini)
- [Test sources](../tests/)

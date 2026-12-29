# PUCSL API test report

Tested: 2026-11-16T23:13:49.333523+05:30

Read-only observed endpoints. Positive schemas generated from separate discovery responses; these verification responses are new live requests. Negative tests record behavior without assuming rejection. Not exhaustive testing of unknown routes/inputs or upstream data correctness.

OpenAPI 3.1 structural validation: PASS. Documented GET operations: 22.

Results: {'passed': 39, 'failed': 0, 'upstream_failure': 0, 'transport_failure': 0, 'observed': 6}

| Kind | Endpoint | HTTP | Result | Rows |
|---|---|---:|---|---:|
| primary | `/api/actual-system-dispatch` | 200 | passed | 3744 |
| large_window | `/api/actual-system-dispatch` | 200 | passed | 26208 |
| variant | `/api/actual-system-dispatch` | 200 | passed | 56160 |
| variant | `/api/actual-system-dispatch` | 200 | passed | 1872 |
| variant | `/api/actual-system-dispatch` | 200 | passed | 39 |
| variant | `/api/actual-system-dispatch` | 200 | passed | 39 |
| variant | `/api/actual-system-dispatch` | 200 | passed | 39 |
| variant | `/api/actual-system-dispatch` | 200 | passed | 3744 |
| primary | `/api/daily-generation-statistics` | 200 | passed | 41 |
| primary | `/api/day-ahead-dispatch` | 200 | passed | 3840 |
| variant | `/api/day-ahead-dispatch` | 200 | passed | 40 |
| primary | `/api/monthly-review-report/generation-data` | 200 | passed | 48 |
| variant | `/api/monthly-review-report/generation-data` | 200 | passed | 0 |
| variant | `/api/monthly-review-report/generation-data` | 200 | passed | 43 |
| primary | `/api/metadata/power-plants` | 200 | passed | 83 |
| primary | `/api/metadata/power-plant-complexes` | 200 | passed | 33 |
| primary | `/api/metadata/latest-year` | 200 | passed | None |
| primary | `/api/metadata/plant-capacities` | 200 | passed | 74 |
| primary | `/api/reservoir/storage-rainfall` | 200 | passed | 7 |
| primary | `/api/reservoir/inflow` | 200 | passed | 360 |
| variant | `/api/reservoir/inflow` | 200 | passed | 0 |
| primary | `/api/daily-inflow` | 200 | passed | 1 |
| primary | `/api/system-unserved-energy` | 200 | passed | 1 |
| primary | `/api/emission-monitoring-by-plant` | 200 | passed | 36 |
| variant | `/api/emission-monitoring-by-plant` | 200 | passed | 0 |
| primary | `/api/bulk-supply-tariff/capacity` | 200 | passed | 58 |
| primary | `/api/bulk-supply-tariff/energy` | 200 | passed | 40 |
| primary | `/api/station-data/locations` | 200 | passed | 114 |
| primary | `/api/station-data/lines` | 200 | passed | 159 |
| primary | `/api/monthly-rolling-12-months-forecast-by-zone` | 200 | passed | 12 |
| variant | `/api/monthly-rolling-12-months-forecast-by-zone` | 200 | passed | 12 |
| primary | `/api/total-energy-dispatch-forecast/average` | 200 | passed | None |
| variant | `/api/total-energy-dispatch-forecast/average` | 200 | passed | None |
| primary | `/api/total-energy-dispatch-forecast/dry` | 200 | passed | None |
| variant | `/api/total-energy-dispatch-forecast/dry` | 200 | passed | None |
| primary | `/api/fuel-consumption-monthly-rolling-12-months-forecast/average` | 200 | passed | 0 |
| variant | `/api/fuel-consumption-monthly-rolling-12-months-forecast/average` | 200 | passed | 0 |
| primary | `/api/fuel-consumption-monthly-rolling-12-months-forecast/dry` | 200 | passed | 0 |
| variant | `/api/fuel-consumption-monthly-rolling-12-months-forecast/dry` | 200 | passed | 0 |
| negative | `/api/actual-system-dispatch` | 400 | observed | â€” |
| negative | `/api/actual-system-dispatch` | 400 | observed | â€” |
| negative | `/api/actual-system-dispatch` | 200 | observed | â€” |
| negative | `/api/actual-system-dispatch` | 400 | observed | â€” |
| negative | `/api/actual-system-dispatch` | 400 | observed | â€” |
| negative | `/api/actual-system-dispatch` | 400 | observed | â€” |

## Interpretation

- Primary and variant passes mean HTTP 200, parseable JSON, and every returned record matched the frozen observed schema. They do not establish measurement accuracy or data completeness.
- Actual dispatch checks also cover duplicate timestamp/plant keys, UTC query bounds and requested minute-interval alignment. Higher aggregations can use reporting-period timestamps.
- Negative probes are observations, not assertions that the upstream server correctly validates input. Check test_results.json for exact queries and responses.
- Upstream errors, empty data, null-only fields, duplicate metadata IDs and absent CORS headers must not be confused with successful complete data collection.
- Browser rendering and real cross-origin requests are tested separately in ui_test_results.json.

## Observed limitations

- Duplicate plant metadata IDs: [38, 68]; deduplicate deliberately when joining.

## Final package verification

- YAML and JSON are equivalent and pass OpenAPI 3.1 validation.
- All 39 positive verification payloads also pass validation against the final shipped specification.
- The earlier Edge test confirmed the direct-upstream CORS block. The current browser/helper recheck is recorded below and in ui_test_results.json.
- Earlier and latest invalid-input outcomes are preserved in input_probe_history.json. A missing aggregation parameter produced HTTP 500 earlier and HTTP 200 later.
- Fuel-consumption forecast item schemas remain unverified because both tested year windows returned empty arrays. Null-only forecast/emission fields likewise have no verified non-null type.

## Browser execution fix ? 20 November 2026

The current local helper replaces direct cross-origin browser calls. Direct upstream access still lacks CORS headers; the exported upstream API specification retains its original URL.

- All 22 documented routes passed new live HTTP/JSON schema checks through the helper.
- Edge Execute clicks for latest-year metadata and actual dispatch both returned HTTP 200. Dispatch returned 3,744 rows. No browser console or CORS errors occurred.
- All six boundary/status checks passed, including rejecting unknown routes, cross-origin calls, foreign Host values and writes, and preserving upstream HTTP 400 responses.
- Run `python api_docs/serve_swagger.py` or double-click `api_docs/start_swagger.bat`. Open the printed HTTP URL; a plain static server or file URL cannot enable execution.
- Raw evidence: proxy_test_results.json and ui_test_results.json. Earlier direct upstream tests are historical coverage.

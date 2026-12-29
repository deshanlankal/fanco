# PUCSL API documentation

This package documents 22 observed public GET operations on `https://gendata.pucsl.gov.lk`. It is unofficial and is not an API server. No authentication was needed for the tested requests. Existing collector files and the electricity workbook are unchanged.

To use working **Try it out**, double-click `start_swagger.bat`, or run from the researchdata folder:

```powershell
python api_docs/serve_swagger.py
```

Open <http://127.0.0.1:8080/swagger.html> and keep the terminal open. The launcher opens this URL automatically. Stop with Ctrl+C. If port 8080 is occupied, use `python api_docs/serve_swagger.py --port 8081` and open the address it prints.

Use this helper instead of `python -m http.server` or opening the HTML directly. The page enables Execute only when its helper is available; otherwise it shows launch instructions. The exported YAML/JSON retains the original upstream server URL for Python, cURL and native API clients.

## What was tested

See `TEST_REPORT.md` and `test_results.json` for the exact final counts, query parameters, timestamps, statuses, nulls, and limitations. The live tests fetch new responses and validate them against the frozen specification generated from separate discovery snapshots. `verification_responses/` preserves the test responses. `discovery.json` preserves discovery responses, including unsuccessful requests.

The scope covers generation and scheduled dispatch, plant metadata and capacities, reservoirs, tariffs, forecasts, emissions, and public grid metadata. It includes all six actual-dispatch aggregation tokens, daily scheduled dispatch, monthly/yearly review generation, historical windows, a seven-day dispatch request, and six invalid-input probes. This is a finite tested scope, not proof that every undocumented route or possible input is supported.

`proxy_test_results.json` records new live checks of all 22 endpoints through the helper, JSON response schema checks, forwarding of upstream HTTP errors, and request boundary checks. `ui_test_results.json` records real Edge browser Execute clicks for metadata and actual dispatch, with HTTP 200 JSON responses and no CORS errors. `swagger_preview.png` is the current browser screenshot. The earlier direct-upstream tests are historical evidence, dated in `test_results.json`.

## How the browser fix works

The upstream website still omits `Access-Control-Allow-Origin`. The helper serves Swagger and forwards documented GET requests to the fixed public PUCSL host using Python requests. The browser talks to its own HTTP origin, so it can read the responses. This is a small local documentation helper, not a replacement electricity API or a hosted service.

The helper listens only on 127.0.0.1. It forwards no browser credentials/cookies, accepts only documented routes, blocks write methods and cross-origin requests, follows no upstream redirects, and preserves upstream HTTP statuses. JSON mislabeled as text/html is returned with the correct JSON Content-Type. Network failures produce visible HTTP 502 JSON errors instead of a browser fetch failure. No browser security settings need changing.

## Python example: actual plant dispatch

This tested date is 14 November 2026 in Sri Lanka. It starts at 18:30 UTC on the previous date.

```python
import requests

response = requests.get(
    'https://gendata.pucsl.gov.lk/api/actual-system-dispatch',
    params={
        'dateAggregation': '15min',
        'from': '2026-11-13T18:30:00.000Z',
        'to': '2026-11-14T18:29:59.999Z',
    },
    timeout=60,
)
response.raise_for_status()
records = response.json()['data']
print(records[0])
# Fields: reportTimestamp, powerPlantId, dispatchValueInMW
```

Join `powerPlantId` to `/api/metadata/power-plants` using `id`. Fuel categories are under `powerPlantComplex.energyType`, including `energyTypeSlug` on the complex. Metadata contains duplicate IDs, so review/deduplicate before joining to avoid multiplying observations. Preserve estimated categories and negative BESS readings. Missing/null dispatch is not zero.

## Interpretation and coverage limits

- Power in MW differs from energy in MWh or GWh. Source field spelling/capitalization is preserved, including `reportTimestamp` versus `reportTimeStamp` and `powerComplexId` versus `powerPlantComplexId`.
- `availableCapacityInMwh` is the source name; its capacity-unit semantics are ambiguous. Do not silently relabel it as a verified MW measure.
- Actual dispatch is plant generation. No separately measured total actual demand or peak-demand endpoint was established by this investigation. Forecast demand in GWh is a different quantity.
- Only the accepted aggregation tokens are established by tests; the statistical semantics of non-15min dispatch aggregation were not independently verified.
- Daily/monthly labels can fall before the requested UTC lower bound when the server returns a reporting-period label. Do not treat all timestamp fields as measurement instants.
- Some endpoints return historical data but no recent data. The monthly-review latest-year endpoint returned 2023 even though dispatch is available in 2026. The two fuel-consumption forecast endpoints returned only empty arrays in both tested year windows; their item schemas remain unknown. Some forecast/emission fields were only null, so their non-null types are explicitly unverified.
- A seven-day dispatch request returned HTTP 500 during discovery, then HTTP 200 during verification. This demonstrates inconsistent upstream behavior, not a proven hard seven-day limit. A missing `dateAggregation` returned HTTP 500 in the earlier run and HTTP 200 in the latest run; the other tested invalid inputs returned HTTP 400. Both runs are preserved in `input_probe_history.json`. Supply all parameters explicitly.
- No rate limit, retention policy, availability guarantee, pagination contract, or near-real-time service guarantee was established. Use modest requests and preserve source timestamps.
- No load tests, write requests, access-restriction bypasses, or authenticated endpoints were used.

## Run the tests again

```powershell
python -m pip install -r api_docs/requirements.txt
python api_docs/test_api.py
python api_docs/test_swagger_proxy.py
python api_docs/test_ui.py
```

The browser test uses the installed Windows Edge executable. On another platform, change its executable path in `test_ui.py`. The test creates a temporary loopback-only helper and shuts it down afterward.

The API test exits nonzero if any positive contract check fails, including the large-window check. Negative-input tests record upstream behavior rather than assuming the server correctly rejects all invalid inputs. A large-window regression is reported separately. Always inspect the report; exit status alone is not the coverage statement.

`inspect_api.py` collects new discovery snapshots; `build_spec.py` regenerates the spec and static HTML. Do not rebuild schemas merely to silence a failed regression test: review and explain actual upstream changes first. A normal test run does not regenerate or relax schemas.

## Files

- `openapi.yaml`, `openapi.json`: equivalent OpenAPI 3.1 specifications.
- `swagger.html`, `swagger.template.html`, `vendor/`: local Swagger UI 5.17.14, its template and distribution/license files.
- `serve_swagger.py`, `start_swagger.bat`: local browser request helper and Windows launcher.
- `test_swagger_proxy.py`, `proxy_test_results.json`: live helper and boundary checks.
- `TEST_REPORT.md`, `test_results.json`: live API test coverage and results.
- `ui_test_results.json`, `swagger_preview.png`: browser test evidence.
- `discovery.json`, `verification_responses/`: separate discovery and verification evidence.
- `inspect_api.py`, `build_spec.py`, `test_api.py`, `test_ui.py`: reproducible discovery, generation, and tests.

Sources: the public dashboard at <https://gendata.pucsl.gov.lk/generation-profile>, its public JavaScript service routes, and public requests observed in the user-supplied HAR. No HAR cookies or private headers were used or copied. Swagger UI distribution: <https://www.npmjs.com/package/swagger-ui-dist/v/5.17.14>.

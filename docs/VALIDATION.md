# Snapshot validation

Validation performed on 29 December 2026 while preparing the `data-collection` branch. The electricity collection itself remains the original 16 November 2026 snapshot. No new electricity observations were fetched for these exports or charts.

## Passed checks

- Canonical workbook: 43,537 rows and 28 observation columns.
- CSV export: identical row count, column order and numeric values to the workbook, including missing numeric values.
- Duplicate key: no duplicates of `(source_url, record_type, measurement_timestamp)`.
- Provenance: every observation has a source URL and measurement timestamp.
- Source inventory: all 469 downloaded files have a source URL, size, format, SHA-256 checksum and extraction status in the generated manifest.
- Dataset summary: 42,432 report-dispatch rows, 433 daily-report rows and 672 portal rows.
- No fabricated demand: `total_demand_mw` is blank throughout; missing measurements are not zero-filled in charts.
- Quality flags: the original four timestamps after collection remain flagged.
- Visualization coverage: seven core figures plus all 39 successful stored API verification responses across 22 endpoints, for 46 PNG figures total. Empty/null-only responses have explicit no-data annotations.
- All relative links in the main README and data documentation resolve to committed artifacts.
- No source file exceeds GitHub's 100 MB ordinary Git file limit; the largest raw source is about 3.08 MB.
- Cached files, HAR files, runtime service state and logs are excluded from the Git commit.

`python scripts/visualize_data.py` performs the primary export, provenance, numeric round-trip and figure-coverage checks. The source manifest hashes identify the local originals; they are not claims that remote files have remained unchanged.

## Limits retained in the documentation

Thirteen reports remain unparsed. Daily fuel fields can be partially unavailable. Fuel energy columns have different coverage and are not a complete additive national mix. The historical and portal periods are separate. The API's previous test results are timestamped historical evidence, not a claim that those endpoints were retested during repository publication.

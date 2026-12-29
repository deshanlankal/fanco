# Data guide

The electricity workbook is the canonical collected snapshot. The CSV is a reproducible export of its `electricity_data` sheet; figures and summary files are derived from that snapshot. API verification responses are a separate supporting dataset.

## What a row means

- `report_dispatch`: a 15-minute interval-end power observation from an Excel report. Date and fuel categories come from that report. The displayed historical overview computes the arithmetic mean of available interval observations for each source reporting day; it does not integrate them into MWh.
- `daily_report`: a PDF report's daily generation energy and available reported demand peaks. Its timestamp is a calendar date, not an invented measurement instant.
- `portal_dispatch`: a 15-minute timestamp from the stored website response. Plant dispatch is grouped by timestamp; fuel mapping comes from the stored plant metadata. A required null plant value can make the total null. Missing fuel groups are not assumed zero.

See [dataset_summary.json](../data/dataset_summary.json) for exact counts, availability, collection timestamps and date ranges. There are 43,537 rows, but only 42,913 have total generation in MW. This differs from the number of dispatch rows because some portal measurements are missing. Four timestamps are flagged as later than collection time.

## Read the charts

| Figure | Interpretation | Important limitation |
|---|---|---|
| [Coverage](../visualizations/01_coverage.png) | Record counts per reporting day, separately by source type | The panels have different date scales; missing days mean no record |
| [Historical power](../visualizations/02_historical_power.png) | Daily arithmetic mean of available 15-minute MW observations | Not a daily energy total or demand estimate |
| [Daily energy](../visualizations/03_daily_energy.png) | Reported daily totals and fuel subsets in MWh | CEB-only hydro and bulk-only solar do not form an exhaustive mix |
| [Peak demand](../visualizations/04_peak_demand.png) | Larger recorded night/day maximum in MW | Source excludes some non-telemetered contributions; peak time unknown |
| [Portal sample](../visualizations/05_portal_dispatch.png) | Total, fuel and plant-count traces for the stored week | Gaps are null values; flags warn of source timestamps later than collection |
| [Availability](../visualizations/06_measurement_availability.png) | Percent of rows with each measurement by record type | Zero percent may mean unavailable or inapplicable; never interpret it as zero generation |
| [Source inventory](../visualizations/07_source_inventory.png) | Download counts and byte sizes by format | Thirteen reports were downloaded but not extracted |
| [API figures](api_visualizations.md) | Separate distribution figures for every successful response and endpoint variant | Each figure uses its own query/window; no live updates, interpolation or pooled aggregation modes |

Values from different source types may overlap in time and differ in coverage. Do not concatenate them into a single national total or add daily rows to 15-minute rows. Preserve source/type keys during analysis. Measured demand, planned dispatch and forecast energy are different concepts.

## Missingness and duplicate rules

The deduplication key is `source_url`, `record_type`, `measurement_timestamp`. Missing numeric values are NaN in Python and blank in Excel/CSV. No imputation was performed. The collector and original workbook notes document field-specific coverage. Some daily fuel fields remain unavailable to the parser, even when the daily total is present; consult the linked PDF for further manual investigation.

`total_demand_mw` has no available values. `peak_demand_mw` exists for all 433 extracted daily reports. Portal metadata contains repeated plant IDs, so joining raw API responses to metadata without reviewing duplicates can multiply rows.

## Raw source audit

[source_manifest.csv](../data/source_manifest.csv) covers every file in `source_files/`, including metadata, and provides original URLs, sizes, SHA-256 checksums, extraction status and the number of canonical dataset rows attributed to each file. [collection_sources.csv](../data/collection_sources.csv) retains the workbook's original 468-request source audit. The single plant metadata download is represented in the manifest separately. These are different inventories; neither count is the number of electricity observations.

The 461 reports comprise 446 PDFs and 15 XLSX workbooks. Extraction produced rows from 433 daily PDFs and 15 dispatch workbooks. Thirteen monthly/other PDFs remain unparsed. Seven portal JSON responses plus metadata bring the raw file count to 469. The workbook retains source/collection notes and audit sheets; the CSV export retains all 28 observation columns.

## Reproducibility and tests

`python scripts/visualize_data.py` rebuilds the exported CSV, manifests, JSON summary, source catalogue, 46 PNG figures and API visualization index without network calls. It validates the CSV row count, column order and numeric round trip, duplicate keys, nonempty source URLs/timestamps, source hash formats and endpoint figure coverage.

Collection and API tests contact an external website and may change or fail over time. Existing API results are dated evidence. The local Swagger helper's tests are documented in [api_docs/README.md](../api_docs/README.md); they are not electricity-data accuracy tests.

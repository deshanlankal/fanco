# fanco

> **Zenodo-dataset branch:** The newly added household consumption and survey dataset is documented in [zenodo_dataset/README.md](zenodo_dataset/README.md), with [52 new figures](zenodo_dataset/VISUALIZATION_INDEX.md), verified Git LFS archive parts, original creator attribution and full-file summaries. The PUCSL material below remains a separate dataset.

Public electricity generation and demand data for Sri Lanka, collected from the Public Utilities Commission of Sri Lanka (PUCSL).

This repository contains the collection script, original downloaded reports, a combined Excel workbook, a readable CSV export, API documentation, and reproducible static visualizations. **This is a stored research snapshot collected on 16 November 2026. It is not a live feed.**

## Start with the data

| Resource | What it contains |
|---|---|
| [Dataset overview](docs/DATA_GUIDE.md) | Coverage, units, record types, limitations, and how to interpret the figures |
| [Combined Excel workbook](sri_lanka_electricity_data.xlsx) | 43,537 observations plus source audit and interpretation notes |
| [CSV export](data/electricity_data.csv) | The same 43,537 observations and all 28 columns, suitable for Python/R |
| [Data dictionary](docs/DATA_DICTIONARY.md) | Definitions and units for every dataset column |
| [Source catalogue](docs/source_catalogue.md) | Links to all 469 downloaded original files and their publisher URLs |
| [Source manifest](data/source_manifest.csv) | SHA-256 hashes, sizes, extraction status, and per-file record counts |
| [API visualization index](docs/api_visualizations.md) | Figures for all 39 successful response snapshots across 22 API endpoints |
| [Swagger/API instructions](api_docs/README.md) | Tested unofficial API reference and local Swagger launcher |

## What the snapshot covers

| Record type | Records | Source reporting dates | Interpretation |
|---|---:|---|---|
| Historical 15-minute dispatch | 42,432 | 1 January 2024–18 March 2025 | Power in MW from published Excel reports |
| Daily generation reports | 433 | 1 January 2024–18 March 2025 | Daily energy in MWh and reported peak demand in MW |
| Portal 15-minute sample | 672 | 10–16 November 2026 | Sum of available reported plant dispatch and fuel categories |

**These are separate observation types with different coverage.** The date range is not continuous through November 2026. Some fields are missing even when a timestamp exists. A daily energy value cannot be compared directly with an instantaneous MW observation.

## Understand the data visually

### Coverage and gaps

![Records by source reporting day, with separate historical and portal panels](visualizations/01_coverage.png)

Each panel uses its own date range. A missing day or interval is a coverage gap, not zero electricity generation.

### Historical power generation

![Historical daily means of 15-minute total and fuel dispatch](visualizations/02_historical_power.png)

These are daily means of available 15-minute observations in MW. Thermal means oil generation and excludes coal. The total and fuel series retain the source's coverage.

### Daily energy and reported peak demand

![Daily generation energy, including and excluding estimates, and available fuel categories](visualizations/03_daily_energy.png)

The energy series are separate measurements in MWh. Hydro energy is CEB hydro only, and solar energy is bulk solar only. These subsets do not form a complete additive fuel mix.

![Daily reported peak electricity demand](visualizations/04_peak_demand.png)

Peak demand is the larger of the reported night/day maxima. Exact peak times are unavailable. The source excludes some non-telemetered contributions.

### Portal sample and data quality

![Stored portal total dispatch, fuel dispatch and reporting plant count](visualizations/05_portal_dispatch.png)

The plot uses Sri Lanka local time. Gaps preserve null source values. Four source timestamps exceeded the original collection clock and remain flagged; their presence does not establish real-time accuracy.

![Availability of every core power and energy metric by record type](visualizations/06_measurement_availability.png)

**Separately reported total actual demand is missing throughout this dataset.** It is never filled from generation. The heatmap distinguishes recorded values from missing or inapplicable fields.

### Downloaded files and API snapshots

![Counts and sizes of downloaded PDF, Excel and JSON sources](visualizations/07_source_inventory.png)

All 461 linked report files were downloaded: 446 PDFs and 15 Excel workbooks. Eight JSON files contain seven daily portal responses and plant metadata. Thirteen monthly/other reports remain unparsed; they are preserved and identified in the source catalogue.

All **39 successful API response snapshots across 22 endpoints** also have a [dedicated visualization](docs/api_visualizations.md). Numeric measurements use field-specific distributions; empty or null-only responses are labeled explicitly. Metadata identifiers are not plotted as electricity measurements. These API test snapshots are supporting evidence, not additional rows in the electricity CSV.

## Reproduce the exports and visualizations

Python 3.14 was used for the committed artifacts. Install dependencies and regenerate from the workbook, without contacting the websites:

```powershell
python -m pip install -r requirements.txt
python scripts/visualize_data.py
```

The script exports CSV files, checks the numeric round trip against Excel, checks provenance and duplicate keys, computes source-file hashes, and generates all 46 figures. It does not change the original workbook. Charts use matplotlib; no dashboard or hosted application is required.

To collect a new public-data snapshot:

```powershell
python datacollection.py
```

This downloads all report files linked on the inspected page and requests the most recent seven portal days. It overwrites the workbook; the result can differ from this committed snapshot as source availability changes. Optional limits are `--days 7` and `--max-files 10`. After collection, rerun the visualization script and review the resulting Git changes before committing them.

For the API reference with working browser Execute calls:

```powershell
python -m pip install -r api_docs/requirements.txt
python api_docs/serve_swagger.py
```

Open the HTTP address it prints and keep the terminal open, or double-click `api_docs/start_swagger.bat` on Windows. A plain static server or file URL cannot enable Execute because the upstream site omits CORS headers. The helper forwards only documented public GET requests to the fixed publisher host. See [API instructions](api_docs/README.md) and the dated [test report](api_docs/TEST_REPORT.md).

## Collection and interpretation rules

- Original source URLs and timestamps accompany every extracted observation. Local time is `Asia/Colombo` (UTC+05:30); daily rows have date precision only.
- Missing values remain blank, never zero-filled. Charts insert NaN gaps for display and do not create dataset records.
- Duplicate observations use `(source_url, record_type, measurement_timestamp)` as the key. Different sources or measurement types are retained separately.
- Some Excel headers contained copied dates; daily sheet names and workbook date sequences resolve those conflicts. Notes identify affected records. Report intervals use end times, so a final 00:00 belongs to the next date; `reporting_date` retains its source day.
- PDF extraction handles spaces inside numbers and is bounded to the daily energy table to avoid taking cumulative figures from later tables.
- Portal totals sum reported plant dispatch, including any estimates. Full national coverage, update frequency and near-real-time accuracy are not guaranteed. Negative BESS dispatch is not silently removed.
- Collection uses public links and unauthenticated website requests. No credentials, browser cookies or access restrictions were bypassed. HAR files and runtime logs are excluded from Git.

## Repository layout

```text
source_files/                     Original PDF, XLSX and JSON sources
sri_lanka_electricity_data.xlsx    Combined source-preserving workbook
data/                             CSV exports, manifest and summary
visualizations/                   Seven overview figures and 39 API response figures
docs/                             Interpretation, dictionary and source/figure indexes
scripts/visualize_data.py          Offline export, checks and chart generation
datacollection.py                 Public-data collector
api_docs/                         Unofficial Swagger/OpenAPI reference and tests
```

The source files occupy about 366 MB. Keep this in mind when cloning. Files are stored directly in Git; Git LFS is not required. Cached Python files, local service state, logs, HAR files and the redundant generated ZIP package are ignored.

## Sources and attribution

- [PUCSL generation reports](https://www.pucsl.gov.lk/daily-generation-reports-2/)
- [PUCSL generation profile](https://gendata.pucsl.gov.lk/generation-profile)
- [PUCSL data portal](https://gendata.pucsl.gov.lk/home)

Data and source reports are attributed to PUCSL and the underlying reporting organizations. Public accessibility does not establish an open-data license; this repository does not grant rights beyond those provided by the original publisher. This is an unofficial research collection and is not endorsed by PUCSL. Bundled Swagger UI license and attribution files are retained under `api_docs/vendor/`.

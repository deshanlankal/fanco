# fanco: Zenodo residential electricity dataset

This branch includes the user-provided **Residential Electricity Consumption: Dataset Combining Multi-round Longitudinal Surveys and Energy Provider Data**, its verified original archive, full-file analysis summaries and **52 static figures**. Dataset files, analysis outputs, documentation and figures are organized under `zenodo_dataset/`.

**Source:** [Zenodo record 15023048](https://zenodo.org/records/15023048) · [DOI: 10.21227/n1dk-q860](https://doi.org/10.21227/n1dk-q860) · **License:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [creator attribution](zenodo_dataset/ATTRIBUTION.md) and [CITATION.cff](zenodo_dataset/CITATION.cff).

## What is included

| Component | Measured contents |
|---|---|
| Original archive | 1,184,468,558 bytes; 27 ordered Git LFS parts reconstruct the unchanged ZIP |
| Extracted source inventory | 87 files; 5,793,053,256 bytes; 46 CSVs plus original documentation/profilers |
| 15-minute smart meters | 45,613,280 rows across three CSVs; 2,938 distinct household IDs across those files |
| Six-hour smart meters | 4,441,793 rows across five CSVs; 2,950 distinct household IDs across those files |
| Monthly consumption | 101,575 rows; 4,063 households; 25 month labels, October 2022–October 2024 |
| Survey tables and dates | 601,536 rows across 36 CSVs; rows include household, member and appliance/room roster records |
| Household-information tables | Wave 1: 4,063 IDs; wave 2: 3,500 IDs; wave 3: 3,397 IDs |
| Visualizations | Six overview figures and a separate profile for each of the 46 CSVs |

Counts are from a complete scan of every CSV, not extrapolated samples. Different household counts and record granularities must not be added together as if they described independent people or national electricity demand. The publisher's consumption dictionary is also a CSV and is profiled separately (53 rows).

## Start here

- [All CSV visualization profiles](zenodo_dataset/VISUALIZATION_INDEX.md)
- [Analysis methods and limitations](zenodo_dataset/METHODS.md)
- [Analysis output dictionary](zenodo_dataset/ANALYSIS_DICTIONARY.md)
- [Machine-readable summary](zenodo_dataset/analysis/summary.json)
- [Per-file counts and coverage](zenodo_dataset/analysis/file_profiles.csv)
- [Every column's missingness](zenodo_dataset/analysis/column_profiles.csv)
- [Full-row numeric summaries](zenodo_dataset/analysis/numeric_profiles.csv)
- [Verified original-file manifest](zenodo_dataset/metadata/source_manifest.csv)
- [Archive verification](zenodo_dataset/metadata/archive_verification.json)
- [Original README](zenodo_dataset/documentation/original/readme.md), [consumption dictionary](zenodo_dataset/documentation/original/consumption_data/documentation/data_dictionary.csv), and [survey documentation](zenodo_dataset/documentation/original/survey_data/documentation/)

## Monthly consumption and coverage

![Monthly household consumption median, interquartile range and household coverage](zenodo_dataset/visualizations/01_monthly_consumption.png)

The curve shows the median of valid reported consumption values, with the middle 50% shaded. The source describes its units inconsistently as KW, so this analysis preserves **source units** and makes no unsupported conversion to kW, MW or kWh. The table has 590 blank consumption values and 57 valid numbers written with thousands separators, such as `1,159`. The analysis parses those 57 formatted numbers correctly and excludes only the 590 blanks from numeric calculations; the original CSV remains unchanged.

The publisher README describes 20 months, but the actual table has **25 distinct month labels** and 25 rows per household. This is an observed documentation discrepancy, not a silent correction of the source.

![Coverage of monthly, 15-minute and six-hour source observations](zenodo_dataset/visualizations/02_coverage.png)

Panels have different time ranges and different record units. Reading gaps do not mean zero consumption.

## Smart-meter power and cumulative registers

![Daily and hourly averages of source import/export power](zenodo_dataset/visualizations/03_smart_power.png)

The 15-minute charts average the reported `avgimportkw(kw)` and `avgexportkw(kw)` fields over all available non-null readings. They are not national load curves. Reporting households and coverage change over time; the record-count panel shows sparse days. Signed negative exports are retained without assuming a sign convention or reclassifying them as errors. The source timezone is not declared; plots use the supplied date/time clock without inventing an offset.

![Six-hour cumulative registers, voltage and frequency](zenodo_dataset/visualizations/04_six_hour_measurements.png)

The register curves are **mean cumulative counter levels**, not electricity consumed during the day or six-hour period. Cumulative readings are never summed into interval consumption or differenced across unknown resets. Voltage and frequency retain their source units.

## Surveys and missingness

![Survey-wave household counts and survey-table row counts](zenodo_dataset/visualizations/05_survey_coverage.png)

Household-information rows and distinct household IDs differ in waves 2 and 3. Survey-date coverage also differs from the household-information tables. These differences are reported in [survey_wave_summary.csv](zenodo_dataset/analysis/survey_wave_summary.csv); no forced one-to-one household join was performed. Reduced wave counts do not establish why participation changed.

![Every CSV's missing-cell percentage](zenodo_dataset/visualizations/06_missingness.png)

Blank survey answers may be structurally inapplicable, and phase-specific meter fields may not apply to a meter. Missingness is not automatically an error rate. Every CSV has its own [detailed figure](zenodo_dataset/VISUALIZATION_INDEX.md), including all-column missingness and selected field distributions.

## Retrieve the original data

The original ZIP is stored as **27 ordered Git LFS parts** (three 128 MiB parts followed by 24 parts of at most 32 MiB) to make large-file upload retries manageable. The [part manifest](zenodo_dataset/metadata/archive_parts.json) records every part's SHA-256 and the original ZIP's SHA-256. Parts are a byte split of the original archive, not a new data format or filtered dataset.

With Git LFS installed, from the repository root:

```powershell
git switch Zenodo-dataset
git lfs install
git lfs pull --include="zenodo_dataset/raw/archive_parts/*"
python zenodo_dataset/scripts/restore_archive.py --extract
```

The restore script verifies each part and the complete ZIP before extraction. Default extraction produces:

```text
zenodo_dataset/raw/extracted/data/consumption_data/
zenodo_dataset/raw/extracted/data/survey_data/
```

Allow roughly 10 GB of free disk space for the LFS objects, parts, reconstructed ZIP and extracted data. GitHub's ordinary source-code ZIP download may contain LFS pointers rather than the real parts. Use Git LFS or download the original `data.zip` directly from the [Zenodo record](https://zenodo.org/records/15023048).

The original archive MD5 is `dcdac5809b4da6b6362519d33112a5f9`; its SHA-256 is `166192727eb485b01d67f5ac93ba65f4a8c846e67c0b77df66526de3c385a64a`. No raw observations were rewritten.

## Reproduce the analysis

From the repository root:

```powershell
python -m pip install -r requirements.txt
python zenodo_dataset/scripts/analyze_dataset.py
```

That default expects the extraction layout above. To analyze the user's existing extracted folder instead:

```powershell
python zenodo_dataset/scripts/analyze_dataset.py --data-root "../dataset/data/data"
```

The implementation processes 250,000 rows at a time and scans all CSV columns. Overview curves, counts, missingness and numeric summaries use full data. Smart-meter profile histograms use every 997th source row; histogram display samples are capped at 5,000 values with fixed seed 15023048. Survey/monthly numeric displays use full values before that display cap. These samples are labeled and are not used to estimate total row counts or coverage.

A full scan takes several minutes. Outputs are aggregates and static PNGs; the raw ZIP and individual source observations remain intact. The separate London LCL datasets and `Tariffs.xlsx` found beside the user's download are not part of this Zenodo record and were not included in this analysis or commit.

## Validation

See [VALIDATION.md](zenodo_dataset/VALIDATION.md) for checks and observed discrepancies. The archive matches the publisher's size and MD5. All 87 extracted files match their ZIP member sizes and CRCs. The archive was also reconstructed from its LFS parts and matched its original SHA-256. Every CSV has a figure, and all eight smart-meter row counts match the publisher README's stated counts.

The smart-meter duplicate check is limited to keys within each 250,000-row chunk; it is not a global uniqueness guarantee. Small survey tables were scanned in one chunk, and repeated rows are reported without removal. No missing values, negative values or outliers were silently removed from the original data. Numeric statistics skip blanks and non-numeric entries, with those counts recorded explicitly.

# Analysis methods and limitations

## Scope and integrity

Only the Zenodo record 15023048 archive `data.zip` is analyzed here. The publisher metadata is preserved in metadata/zenodo_record_15023048.json. Its license is CC BY 4.0, with creators credited in ATTRIBUTION.md and CITATION.cff. Files from the other London LCL datasets and the adjacent tariff workbook are outside this scope.

The local archive matched the published byte size and MD5. All 87 extracted file sizes and CRCs matched the original ZIP catalogue. SHA-256 values identify the original archive, every original file, and every LFS archive part. Binary concatenation of the nine parts reproduced the exact archive SHA-256. No source values were edited, normalized or dropped in the archive.

## Full scan and descriptive calculations

`analyze_dataset.py` reads each of the 46 CSVs in chunks of 250,000 rows. It uses pandas default NA-token recognition and records every column's null count, source rows, distinct household IDs, and observed date ranges where applicable. Numeric summaries use all parseable non-null values. Counts, sums, minima, maxima, negative/zero counts and parse failures are accumulated across chunks. Mean equals numeric accumulator sum divided by valid count.

For smart-meter files, measurement columns are analyzed numerically; identifiers, date/time/epoch and categorical meter/provider fields are excluded from quantitative measurements. For other tables, a non-boolean field is treated as numeric when at least 95% of its non-null source values can be parsed numerically. A numeric-looking survey code is not automatically an ordered physical measurement; original dictionaries must be consulted. Identifier columns are excluded from measurement distributions.

Monthly summaries group the original table by its ISO month labels. The monthly consumption parser recognizes correctly grouped thousands separators (for example, `1,159` becomes 1159 in derived numeric calculations). It normalizes 57 such source values, leaves the original archive untouched, and does not blindly remove malformed commas. Mean, median and quartiles use valid numeric consumption values. Household coverage counts IDs represented in the table, including rows whose consumption is missing. The source calls consumption units KW despite energy-related field descriptions elsewhere; the monthly plot therefore uses source units and performs no physical-unit conversion.

Smart daily means are weighted by the count of non-null readings, including all rows across source files. Hour-of-day means likewise pool valid source readings; they are not household-normalized or adjusted for unequal reporting. `sum` fields in the aggregate CSVs are arithmetic accumulators used to calculate means, **not total daily consumed energy**. This distinction is especially important for cumulative counters, voltage and frequency.

Cumulative meter readings are shown only as mean register levels. No interval consumption, load integration, reset correction, interpolation, gap filling or national extrapolation is performed. Negative and extreme source values remain represented; no outlier trimming is used in full-data summaries.

## Clocks and coverage

Meter date fields are parsed explicitly as YYYY-MM-DD. Fifteen-minute time-of-day bins use the source time column's hour. The inspected numeric epoch column contains coarse values; it is not used to override the supplied date/time. The record does not establish a timezone for all meter observations, so charts are labeled in source-clock time and do not invent UTC conversions.

Survey date strings are parsed as month/day/year, supported by unambiguous examples such as 10/23/2024. Survey-date counts and household-information table counts are reported independently; they are not forced to match. Invalid or missing dates are not invented.

Daily numeric chart series reindex to a calendar grid using NaN to display absent dates as gaps. This is a plotting-only operation. Source rows are not created or filled. Counts indicate records received, not consumption when records are missing.

## Distribution displays and completeness

All row counts, missingness percentages, coverage and numeric statistics use all records. Histograms are a separate display operation: smart meters use rows whose zero-based file index is divisible by 997; survey/monthly files use their values directly. If a numeric display contains more than 5,000 values, the plot selects 5,000 without replacement using seed 15023048. Sampling does not change statistical exports or original files and does not establish representative population inference. Categorical top-six bars show counts from the full scanned table for that field.

Every CSV has a profile that displays every column's missingness and up to four selected field distributions. Full numeric statistics and all-column missingness are in analysis/ even for fields not selected as distribution panels. A profile is not a guarantee that every categorical interpretation has been validated against the questionnaire.

## Duplicates and relationship limits

The smart key check uses household ID plus source date/time, within each chunk only. No global deduplication is claimed. Separate meters in one household could also require a richer observation key. Monthly household/month keys have no duplicates. Small survey CSVs fit in one chunk, where duplicate whole rows are counted. Original repeated observations are retained.

Roster rows count appliances, rooms or members rather than independent households. Shared household IDs are summarized as overlap counts without publishing new joined household-level records. Differences between wave samples do not establish the causes of attrition, behavior change or consumption change. No causal conclusions or predictive model claims are made.

## Publication discrepancies and issues

- Monthly coverage is 25 labels from October 2022 to October 2024, whereas the publisher README says 20 months.
- Monthly consumption has 590 blank values and 57 thousands-formatted numeric values. All 57 formatted values are parsed for analysis, yielding 100,985 numeric readings. The original data is preserved.
- Household-information tables contain 3,501 rows / 3,500 IDs in wave 2 and 3,398 rows / 3,397 IDs in wave 3. A table row is not always a unique household.
- Survey-date counts are not identical to household-information table counts. Both are reported explicitly.
- Unit labels are inconsistent in the source documentation, and many field descriptions are blank. Original field names are retained; no missing definition is invented.
- Smart-meter date fields parsed successfully in the full scan, but this does not establish timestamp accuracy or a declared timezone.

## Sparse-day display cue

`analysis/daily_coverage_flags.csv` lists all source file-days and marks those with fewer than 100 source rows. That threshold is only a transparent display/inspection cue; it is not a validated quality rule, filter, or household-count estimate. Thirteen 15-minute file-days and seven six-hour file-days meet it in this snapshot. The power overview includes daily source-record counts on a logarithmic scale so sparse-day means can be interpreted alongside coverage. Negative reported export values are retained without imposing an unverified sign convention.

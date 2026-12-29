# Analysis output dictionary

All paths are relative to zenodo_dataset/. Original observations are preserved in the Git LFS archive parts; these files are new descriptive summaries.

| File | Meaning |
|---|---|
| `metadata/zenodo_record_15023048.json` | Publisher's public record metadata, file checksum, creators, DOI and license |
| `metadata/archive_verification.json` | Original ZIP MD5/SHA-256, byte size, extracted member count and CRC check result |
| `metadata/source_manifest.csv` | Every original ZIP member's relative name, size, SHA-256, CRC32 and format |
| `metadata/archive_parts.json` | Ordered LFS part paths, sizes and SHA-256 values, plus reconstructed ZIP checksum |
| `analysis/summary.json` | Observed counts, distinct household IDs, month coverage, missing/parse-failure counts, date ranges, sampling and chunk settings |
| `analysis/file_profiles.csv` | One row per CSV: kind, row/column count, distinct household IDs, date coverage, raw missing-cell percentage, scoped duplicate flags and profile image path |
| `analysis/column_profiles.csv` | Every source column: full row count, missing/nonmissing cells and missing percentage |
| `analysis/numeric_profiles.csv` | Per-file numeric field: valid count, accumulator sum, mean, minimum, maximum, negative/zero counts and non-numeric parse failures |
| `analysis/daily_meter_summary.csv` | Per-file/date/field numeric accumulator sum, valid count and mean; field `__rows__` stores source row counts |
| `analysis/daily_coverage_flags.csv` | Per-file/day source-record count and an explicit under-100-row inspection cue; no filtering is performed |
| `analysis/hourly_power_summary.csv` | Per-file/source-clock hour and power field: valid count and numeric accumulator sum |
| `analysis/monthly_summary.csv` | Per-month source rows, represented households, valid values, mean/median/quartiles and reported numeric sum in source units |
| `analysis/survey_wave_summary.csv` | Each wave's household-information row/ID counts, independently available survey-date count and first/last parsed dates |
| `analysis/household_overlap_counts.csv` | Counts of shared household IDs between source groups; not a joined household-level dataset |
| `VISUALIZATION_INDEX.md` | Link to the profile of each of the 46 CSVs |

## Numeric interpretation

`valid` / `count` counts parseable non-null numeric readings, not necessarily physically plausible readings. `invalid_numeric` counts originally non-null entries that cannot be parsed as numbers after the documented parser rules. Monthly consumption recognizes valid thousands separators; the 57 such formatted values are valid readings, not missing values. No numeric means are reported for zero valid count; empty min/max fields do not imply zero. A zero accumulator with zero valid count likewise does not mean a measured zero.

The `sum` fields are calculation accumulators, not a new electricity total. Never read a sum of cumulative register readings, voltages, frequencies or household counters as energy consumed in that period. Monthly `reported_sum` also retains ambiguous source units and is not a national estimate.

`missing_percent` counts raw blank cells. Structurally inapplicable survey answers and unused electrical phases contribute to it. It is not interchangeable with numeric parse failure or an automatically proven data-error rate.

`duplicate_rows_or_keys_within_chunks` depends on the declared 250,000-row chunk scope. Smart files check household/date/time keys; monthly checks household/month keys; small survey tables check entire rows. Nothing is removed from the original source.

## Source definitions

Original consumption definitions are in [the consumption dictionary](documentation/original/consumption_data/documentation/data_dictionary.csv). Survey definitions and table structure are under [original survey documentation](documentation/original/survey_data/documentation/). Some publisher dictionaries use questionnaire variable codes that differ from renamed CSV columns; no automatic equivalence is asserted. Original HTML data profilers and questionnaire material also remain inside the unchanged archive.

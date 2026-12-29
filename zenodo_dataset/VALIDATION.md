# Zenodo snapshot validation

Validated while preparing the `Zenodo-dataset` branch on 29 December 2026. New electricity observations were not downloaded: analysis uses the user's original Zenodo archive and its extracted files.

## Integrity checks

- The original `data.zip` is 1,184,468,558 bytes and matches Zenodo's published MD5: `dcdac5809b4da6b6362519d33112a5f9`.
- The ZIP SHA-256 is `166192727eb485b01d67f5ac93ba65f4a8c846e67c0b77df66526de3c385a64a`.
- All 87 extracted files match their ZIP member sizes and CRCs; each has an individual SHA-256 in the manifest.
- 27 ordered archive parts total exactly the original archive size. A separately reconstructed ZIP matched the original SHA-256. Parts preserve original bytes, not filtered observations.

## Full-scan checks

- All 46 CSVs were scanned in 250,000-row chunks.
- All eight smart-meter files match the publisher README's stated row counts: 45,613,280 fifteen-minute rows and 4,441,793 six-hour rows.
- Monthly data contains 101,575 household/month rows, 4,063 distinct household IDs, 25 month labels and no repeated household/month keys.
- All column missing/nonmissing identities match each CSV's row count. Numeric means agree with sum/valid-count accumulators and lie within observed numeric ranges.
- Empty numeric fields retain missing min/max/mean values rather than false zero/extreme measurements.
- There are 52 readable PNG files: six overviews and one profile per CSV. Documentation links and Python script syntax were checked.

## Source issues retained

- The monthly table has 590 blanks and 57 correctly grouped thousands-formatted consumption values. After recognizing their formatting, 100,985 values can be parsed numerically. An independent pandas CSV parser with `thousands=","` agreed with the analysis parser. No original values were removed or changed.
- The original README states 20 months, while the monthly file has 25 labels from October 2022 through October 2024.
- Wave 2 household-information rows / unique IDs: 3,501 / 3,500. Wave 3: 3,398 / 3,397. Survey-date counts differ again, and are reported separately.
- The within-chunk duplicate check flags 68 repeated whole survey rows, retained unchanged. It finds no repeated smart household/date/time keys within the tested chunks; this does not prove global uniqueness.
- Thirteen fifteen-minute file-days and seven six-hour file-days have fewer than 100 rows. This is an inspection cue, not a validated rejection rule. Sparse-day source values remain present in means and charts.
- Signed negative export values remain as reported. No unverified sign convention, outlier filter, national estimate or counter-to-interval consumption conversion is applied.
- Source unit descriptions and time-zone metadata are incomplete or inconsistent. Plots retain source field units and date/time columns, and explicitly identify monthly unit ambiguity.

## Reproduce

```powershell
python zenodo_dataset/scripts/validate_analysis.py
```

Machine-readable check results are in [analysis/validation_results.json](analysis/validation_results.json). The full-source verification helper is `scripts/verify_dataset.py`, which expects a parent folder containing `data.zip` and an extracted `data/data/` directory. The analysis and archive restore commands are documented in [README.md](README.md).

These checks establish provenance and internal consistency, not the physical accuracy or population representativeness of the original observations. Complete cross-chunk duplicate detection and causal analysis were not performed.

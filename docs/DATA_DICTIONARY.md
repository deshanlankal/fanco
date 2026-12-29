# Electricity data dictionary

Every row retains the source's provenance and measurement precision. Numeric blanks represent unavailable or inapplicable values. All local timestamps use Asia/Colombo (UTC+05:30). For a single source/day, daily and interval measurements remain separate record types.

| Column | Type / units | Meaning |
|---|---|---|
| `measurement_timestamp` | ISO timestamp or calendar date | Measurement/source interval-end timestamp; daily PDF rows use only a date |
| `timezone` | Text | `Asia/Colombo`; applies to dates/times without an explicit offset |
| `timestamp_precision` | `15min` or `day` | Temporal precision represented by the row |
| `record_type` | Category | `report_dispatch`, `daily_report`, or `portal_dispatch` |
| `source_url` | URL | Public file or endpoint URL used for this observation; includes request dates where applicable |
| `source_file` | Filename | Original downloaded artifact in `source_files/` |
| `source_sheet` | Text, optional | Excel sheet name for dispatch report rows |
| `reporting_date` | Local calendar date | Source's reporting day; a final midnight interval-end timestamp can lie on the next date |
| `notes` | Text | Coverage, corrected date-header conflicts and interpretation notes |
| `total_generation_mw` | MW | Report total or sum of reported plant power; full national coverage is not guaranteed |
| `coal_mw` | MW | Available coal dispatch |
| `hydro_mw` | MW | Available major/mini-hydro dispatch within the source's coverage |
| `thermal_mw` | MW | Oil thermal dispatch, excluding coal |
| `wind_mw` | MW | Available wind dispatch |
| `solar_mw` | MW | Available solar dispatch; source may include explicitly estimated categories |
| `total_demand_mw` | MW, entirely missing | Separately reported actual total demand was not extracted; never inferred from generation |
| `total_generation_mwh` | MWh/day | Daily PDF generation total including estimated figures |
| `generation_excluding_estimates_mwh` | MWh/day | Daily PDF generation total excluding estimated figures |
| `hydro_mwh` | MWh/day | Daily CEB hydro energy only, not all national hydro |
| `coal_mwh` | MWh/day | Daily CEB coal energy |
| `thermal_mwh` | MWh/day | Daily CEB plus IPP oil thermal energy, where both values could be extracted |
| `wind_mwh` | MWh/day | Daily CEB plus IPP wind energy, where both values could be extracted |
| `solar_mwh` | MWh/day | Daily bulk-solar energy excluding additional estimated solar figures |
| `peak_demand_mw` | MW | Larger reported night/day maximum; exact peak time unavailable; source coverage exclusions apply |
| `metadata_source_url` | URL, optional | Plant metadata endpoint used to classify portal fuel categories |
| `reported_plant_count` | Count, optional | Number of plant observations present at a portal timestamp; not necessarily the number with valid numeric readings |
| `collected_at` | ISO timestamp with offset | Original collection clock, preserved when artifacts are regenerated |
| `timestamp_after_collection` | Boolean | Source measurement timestamp was later than the original collection time; preserved as a quality flag |

MW is power. MWh and GWh are energy (1 GWh = 1,000 MWh). No conversion of daily energy into instantaneous demand was performed. Source generation totals, fuel subsets and peak-demand figures can have different exclusions and must not be treated as identical coverage.

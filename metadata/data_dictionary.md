# Data dictionary

All files are UTF-8 CSV with a header row. One row = one U.S. metropolitan statistical area (MSA) in 2024.
Join key everywhere: `cbsa_code`, the 5-digit OMB Core Based Statistical Area code (OMB Bulletin 23-01 delineation), stored as text so leading zeros are kept.

## Cleaned source files (`data/clean/`)

### `rent_2024_clean.csv` (393 rows), from Census ACS 2024 1-year table B25064

| Column | Type | Unit | Description |
|---|---|---|---|
| cbsa_code | text(5) | - | CBSA code taken from the ACS `GEO_ID` (`310M700USxxxxx`) |
| metro_name_acs | text | - | Official CBSA title, with the " Metro Area" suffix removed |
| median_gross_rent_monthly_usd | integer | USD per month | ACS estimate `B25064_001E`: median gross rent (contract rent plus utilities and fuels) of renter-occupied units paying cash rent |
| rent_moe_usd | integer | USD per month | ACS `B25064_001M`: 90% margin of error of the median |
| year | integer | - | Reference year (2024) |
| source | text | - | Provenance label |

### `wages_2024_clean.csv` (393 rows), from BLS OEWS May 2024, file `MSA_M2024_dl.xlsx`

| Column | Type | Unit | Description |
|---|---|---|---|
| cbsa_code | text(5) | - | OEWS `AREA` code, zero-padded to 5 digits |
| metro_name_bls | text | - | OEWS `AREA_TITLE` |
| median_annual_wage_usd | integer | USD per year | OEWS `A_MEDIAN` for all occupations (`OCC_CODE` 00-0000), cross-industry (`NAICS` 000000), all ownerships (`OWN_CODE` 1235) |
| year | integer | - | Reference year (May 2024 estimates) |
| source | text | - | Provenance label |

### `cost_of_living_2024_clean.csv` (387 rows), from the PlainCost extract of BEA Regional Price Parities

| Column | Type | Unit | Description |
|---|---|---|---|
| cbsa_code | text(5) | - | PlainCost `geography_id`, zero-padded to 5 digits |
| metro_name_plaincost | text | - | PlainCost `name`, with footnote markers (" *") and the " Metropolitan Statistical Area" suffix removed |
| rpp_overall_index | decimal | index, U.S. = 100 | BEA all-items Regional Price Parity (`rpp_all`); includes housing |
| rpp_rents_index | decimal | index, U.S. = 100 | BEA housing-rents RPP (`rpp_rents`); used only to cross-check ACS rents |
| year | integer | - | Reference year (2024) |
| source | text | - | Provenance label |

## Integrated file (`data/integrated/merged_metros_2024.csv`, 387 rows)

Inner join of the three cleaned files on `cbsa_code`. Columns carried over keep the definitions above; `metro_name` is the ACS title.

| Column | Type | Unit | Description |
|---|---|---|---|
| annual_rent_pct_median_wage | decimal | percent | 12 x `median_gross_rent_monthly_usd` / `median_annual_wage_usd` x 100 |
| rpp_adjusted_median_wage_usd | decimal | 2024 USD at national-average prices | `median_annual_wage_usd` / (`rpp_overall_index` / 100). Rent is not subtracted again because RPP already includes housing |

## Analysis results (`results/`)

`all_metros_ranked_2024.csv` (387 rows) and `focus_metros_2024.csv` (25 rows) add:

| Column | Type | Unit | Description |
|---|---|---|---|
| rent_share_low_pct / rent_share_high_pct | decimal | percent | Rent share recomputed with rent minus / plus its ACS 90% margin of error |
| above_30pct_rent_burden | boolean | - | True if `annual_rent_pct_median_wage` > 30 (HUD rent-burden convention) |
| wage_change_from_rpp_usd | decimal | USD | Adjusted wage minus nominal wage (positive = cheaper than the U.S. average) |
| rank_nominal_wage, rank_adjusted_wage | integer | rank | 1 = highest, among all 387 metros |
| rank_rent_share | integer | rank | 1 = lowest rent share, among all 387 metros |
| affordability_score | decimal | 0-100 | Mean of the percentile rank of the adjusted wage (higher is better) and of the rent share (lower is better), x 100 |
| pop_rank_2024, population_2024 | integer | rank, persons | Focus file only: Census Vintage 2024 population rank and July 1, 2024 estimate (from `config/focus_metros.csv`) |
| focus_rank_* | integer | rank | Focus file only: the same ranks recomputed within the 25 largest metros |

`analysis_summary.json` holds the numeric answers to the three research questions (rankings, correlations, regression slopes, elasticities).

## Reports (`reports/`)

| File | Contents |
|---|---|
| checksum_verification.json | SHA-256 of every raw file and whether it matches `data/raw/sources.json` |
| cleaning_log.json | Rows read, kept and dropped (with reason) and name transformations for each source |
| integration_summary.json | Join counts, match rate, and any cross-source name disagreements |
| unmatched_metro_codes.csv | The 6 CBSAs not present in all three sources, with presence flags and reason |
| data_quality_report.json / .md | Accuracy, completeness, timeliness and consistency checks |

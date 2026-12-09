# Best Cities to Live After College: Comparing Wages, Rent, and Cost of Living Across U.S. Metropolitan Areas

IS 477 Final Project, Fall 2026, University of Illinois Urbana-Champaign

## Contributors

- Gina Li
- Aryan Sharma
- Ryan Lewis

## Summary

After graduating from college, many students face the tough question of deciding what city to move to. They have to consider many factors, such as the current job market, salaries, housing costs, and the overall cost of living in different cities. Our project asks how far a typical paycheck goes in different U.S. metropolitan areas. Our goal was to tackle three main research questions:

1. Which major U.S. metropolitan areas offer the highest wages after adjusting for cost of living?
2. How much of a person's annual wage would go toward rent in different metropolitan areas?
3. Do metropolitan areas with higher wages also have higher housing costs and overall living expenses?

We used three publicly available datasets from 2024 at the Metropolitan Statistical Area (MSA) level:

- Median annual wages from the Bureau of Labor Statistics (BLS) Occupational Employment and Wage Statistics (OEWS)
- Median monthly gross rent from the U.S. Census Bureau's American Community Survey (ACS), table B25064
- Regional Price Parities (RPPs) from the Bureau of Economic Analysis (BEA), obtained through PlainCost

We combined the three datasets using the five-digit Core Based Statistical Area (CBSA) code. Of the 393 metropolitan areas, 387 were successfully matched across all three datasets. The remaining six were located in Puerto Rico, which is not covered by the BEA's RPP data. For each metropolitan area, we calculated annual rent as a percentage of median wages and adjusted median wages based on the local cost of living. We kept these two measures separate because the RPP already accounts for housing costs.

We created an automated workflow using Python and Snakemake to download and verify the data, clean and combine the datasets, assess data quality, and generate our results and visualizations. Our data quality checks found no missing values, duplicate codes, or values outside the expected ranges in the integrated dataset. We focused on the 25 most populous metropolitan areas using 2024 Census population estimates and used all 387 matched metros to analyze the relationships between wages, rent, and cost of living.

Among the 25 largest metropolitan areas, San Francisco ($63,972), Washington ($62,847), and Seattle ($60,747) had the highest median wages after adjusting for cost of living. Miami ($41,978), Orlando ($44,775), and Riverside ($45,320) had the lowest. Adjusting for cost of living also changed several rankings, with Los Angeles dropping from 10th to 22nd and St. Louis rising from 20th to 10th.

Annual rent ranged from 28.7% of median wages in St. Louis to 52.2% in Miami, with 23 of the 25 largest metros exceeding the commonly used 30% housing affordability benchmark based on our calculated measure. Across all 387 metropolitan areas, higher wages were associated with higher rent (r = 0.60) and higher overall price levels (r = 0.71). However, a 1% higher median wage was associated with approximately 1.2% higher rent and only 0.4% higher overall prices. This suggests that higher-wage metropolitan areas generally offer greater purchasing power, although housing may take up a larger share of income. When considering both adjusted wages and rent affordability, Minneapolis-St. Paul, St. Louis, Washington, Baltimore, and Seattle offered the most balanced results among the 25 largest metropolitan areas.

One important limitation is that our wage data represent workers across all occupations, while our rent data include both new and existing renters. Therefore, our findings provide a general comparison of metropolitan areas rather than predicting the exact income or expenses of a recent college graduate.

## Data Profile
We used three datasets for this project. The original downloaded files are stored in [data/raw/](data/raw/), and the cleaned CSV files are stored in [data/clean/](data/clean/). Information about each dataset, including its source URL, license, and SHA-256 checksum, is recorded in [data/raw/sources.json](data/raw/sources.json). Definitions and descriptions of the columns in each dataset can be found in our [data dictionary](metadata/data_dictionary.md).

### Dataset 1: BLS Occupational Employment and Wage Statistics, May 2024 (wages)

- **Raw file:** [`data/raw/oesm24ma.zip`](data/raw/oesm24ma.zip), the BLS "Metropolitan and nonmetropolitan area" download from https://www.bls.gov/oes/tables.htm. **Cleaned file:** [`data/clean/wages_2024_clean.csv`](data/clean/wages_2024_clean.csv) (393 rows).
- **Structure:** a 40 MB ZIP archive containing three Excel workbooks: `MSA_M2024_dl.xlsx` (metropolitan areas, the one we use), `BOS_M2024_dl.xlsx` (nonmetropolitan areas) and `file_descriptions.xlsx` (column definitions). The metro workbook is in long format, with one row per combination of area and occupation: 150,176 data rows. Columns include the area code (`AREA`, the CBSA code for metros), area title, area type, industry code (`NAICS`), ownership code (`OWN_CODE`), occupation code and title (`OCC_CODE`, `OCC_TITLE`), total employment, and hourly and annual wages: means and the 10th, 25th, 50th (`A_MEDIAN`), 75th and 90th percentiles.
- **Content:** OEWS collects data from nonfarm employers. Each May estimate combines six rounds of survey data collected over three years. The dataset covers wage and salary workers but does not include self-employed workers. Wages represent regular gross pay before taxes and exclude overtime. BLS uses symbols such as `*`, `**`, and `#` to identify unavailable or top-coded values.
- **Characteristics:** We kept the median annual wage for all occupations (00-0000) across all industries and ownership types for each metropolitan area. Across the 387 matched metros, median annual wages range from $33,640 (Eagle Pass, TX) to $82,470 (San Jose-Sunnyvale-Santa Clara, CA), with a median of $46,670 across the metros. We do not use the nonmetropolitan workbook, because the rent and price data have no matching areas.
- **Legal and ethical constraints:** BLS data are publicly available and in the public domain. We cite the original source as requested by BLS. The data do not contain personal information, and BLS suppresses estimates that could identify individual employers. One important limitation is that the median wage for all occupations does not necessarily represent what a recent college graduate would earn. We keep this distinction in mind when interpreting our results.
- **Relation to our questions:** Wage data are used in all three research questions. We use median wages to calculate cost-of-living-adjusted wages (RQ1), determine how much of a person's annual wage would go toward rent (RQ2), and examine the relationship between wages and living expenses (RQ3).

### Dataset 2: Census ACS 2024 1-year estimates, table B25064 (rent)

- **Raw file:** [`data/raw/ACSDT1Y2024.B25064_2026-11-16T130343.zip`](data/raw/ACSDT1Y2024.B25064_2026-11-16T130343.zip), downloaded from https://data.census.gov/table/ACSDT1Y2024.B25064 on November 16, 2026 (the timestamp in the file name). **Cleaned file:** [`data/clean/rent_2024_clean.csv`](data/clean/rent_2024_clean.csv) (393 rows).
- **Structure:** a ZIP archive with three files: the data (`-Data.csv`), column metadata (`-Column-Metadata.csv`) and table notes (`-Table-Notes.txt`). The data file has four named columns: `GEO_ID`, `NAME`, `B25064_001E` (estimate) and `B25064_001M` (margin of error). It has 394 rows after the header: a second label row followed by the 393 MSAs.
- **Content:** median gross rent in dollars per month for renter-occupied housing units paying cash rent. Gross rent is contract rent plus the estimated monthly cost of utilities and fuels when the renter pays them. Estimates come from data collected throughout 2024, and each estimate includes a margin of error based on a 90% confidence level.
- **Characteristics:** Across the 387 matched metros, median gross rent ranges from $712 (Johnstown, PA) to $2,827 (San Jose); the median metro value is $1,183. Margins of error have a median of $58 and a maximum of $533. All six Puerto Rico metros are present here, with rents as low as $471 (Guayama, PR).
- **Legal and ethical constraints:** ACS tables are publicly available and in the public domain. The Census Bureau takes measures to protect respondents' privacy before publishing the data, so the table does not contain personal information. One limitation is that the median gross rent includes both new and existing renters. As a result, the reported median may be lower than what a recent college graduate would pay when signing a new lease.
- **Relation to our questions:** We use median monthly rent to calculate the percentage of annual wages that would go toward housing (RQ2) and examine whether metropolitan areas with higher wages also have higher housing costs (RQ3).

### Dataset 3: Regional Price Parities 2024, PlainCost extract of BEA data (cost of living)

- **Raw file:** [`data/raw/plaincost_rpp_2024.csv`](data/raw/plaincost_rpp_2024.csv), downloaded from https://plaincost.com/data (we renamed it from `plaincost-regional-price-parities-2024 (2).csv`). The original source is BEA, https://www.bea.gov/data/prices-inflation/regional-price-parities-state-and-metro-area. **Cleaned file:** [`data/clean/cost_of_living_2024_clean.csv`](data/clean/cost_of_living_2024_clean.csv) (387 rows).
- **Structure:** a CSV file that begins with four comment lines (starting with `#`) stating the source, vintage and license, followed by a header and 438 rows: 387 metros and 51 state-level entries (including DC). Its 12 columns are `geography_type`, `geography_id`, `name`, `state_abbr`, `slug`, `rpp_all`, `rpp_goods`, `rpp_services`, `rpp_rents`, `data_year`, `population` and `median_income`. The last two are empty for every row.
- **Content:** Regional Price Parities (RPPs) measure how prices in an area compare to the national average, which is set to 100. For example, an RPP of 110 means that prices are 10% higher than the national average, while an RPP of 90 means that prices are 10% lower. The all-items RPP includes goods, services, and housing costs. RPPs compare prices across different locations in the same year rather than measuring inflation over time.
- **Characteristics:** Metro RPPs range from 83.6 (Monroe, LA) to 115.6 (San Francisco), with a median of 93.5 across the matched metropolitan areas. We use the all-items RPP to adjust wages for differences in cost of living and keep the housing-rents RPP to compare against our ACS rent data.
- **Legal and ethical constraints:** The PlainCost dataset is licensed under CC BY 4.0, which requires attribution to PlainCost and BEA. We include this attribution and release our derived data under the same license (see LICENSE-DATA.md). Since we obtained the data through PlainCost rather than directly from BEA, we compared its values with BEA's published results as part of our data quality assessment.
- **Relation to our questions:** We use the RPP to adjust median wages based on the local cost of living (RQ1) and examine whether areas with higher wages also have higher overall living expenses (RQ3).

### How the datasets fit together

All three datasets use metropolitan statistical areas as their geographic unit and share the same five-digit CBSA code. This allows us to combine the datasets using an inner join on `cbsa_code`, which is performed in [`scripts/integrate.py`](scripts/integrate.py):

| Table | Key | Fields used | Rows |
|---|---|---|---|
| ACS rent (cleaned) | `cbsa_code` | median gross rent, margin of error | 393 |
| BLS wages (cleaned) | `cbsa_code` | median annual wage | 393 |
| BEA RPP (cleaned) | `cbsa_code` | all-items RPP, rents RPP | 387 |
| **Integrated table** [`data/integrated/merged_metros_2024.csv`](data/integrated/merged_metros_2024.csv) | `cbsa_code` | all of the above + rent share + adjusted wage | 387 |

```mermaid
erDiagram
    ACS_RENT ||--|| METRO : "cbsa_code"
    BLS_WAGES ||--|| METRO : "cbsa_code"
    BEA_RPP |o--|| METRO : "cbsa_code (no Puerto Rico)"
    FOCUS_METROS |o--|| METRO : "25 largest, by population"
    METRO {
        string cbsa_code PK
        int median_annual_wage_usd
        int median_gross_rent_monthly_usd
        float rpp_overall_index
        float annual_rent_pct_median_wage
        float rpp_adjusted_median_wage_usd
    }
```

The six metropolitan areas that could not be matched are listed in `reports/unmatched_metro_codes.csv`, along with the reason they were excluded. We also used 2024 Census population estimates to select the 25 most populous metropolitan areas. Their CBSA codes, population rankings, and population estimates are stored in `config/focus_metros.csv`. This supplementary data is used to select which metros to focus on rather than to calculate our affordability measures. Our analysis script checks that each selected metro matches the integrated dataset.

## Data quality

We assessed the quality of our data using [`scripts/assess_quality.py`](scripts/assess_quality.py), which writes [`reports/data_quality_report.json`](reports/data_quality_report.json) and a readable summary, [`reports/data_quality_report.md`](reports/data_quality_report.md). We evaluated our data based on four dimensions: accuracy, completeness, timeliness, and consistency.

**Accuracy.** We checked each raw file against its SHA-256 checksum recorded in `data/raw/sources.json` to make sure we were using the same files throughout our analysis. We also checked for unreasonable values and potential errors in units or formatting. All values fell within the expected ranges: monthly rents from $712 to $2,827, annual wages from $33,640 to $82,470, and RPPs from 83.6 to 115.6. Since we obtained the RPP data through PlainCost, we compared its values with BEA's published results. BEA's 2024 release identifies San Francisco (115.6) and Miami (114.2) as the most expensive metros and Monroe, LA (83.6) as the least expensive. These values matched our dataset after rounding. We also compared ACS median rent with BEA's housing-rents RPP across all 387 metros. The two measures were strongly correlated (Pearson r = 0.943, Spearman ρ = 0.913). Since BEA uses ACS data as part of its rent index, this check helps confirm that we matched the correct metropolitan areas and used consistent units, rather than independently proving the accuracy of both datasets. To account for uncertainty in the ACS rent estimates, we examined their margins of error. The median coefficient of variation was 3.0%, with 64 metros exceeding 5% and five exceeding 10%. Wildwood-The Villages, FL, had the highest coefficient of variation at 28.1%. Among the 25 largest metros, rent margins of error ranged from $10 to $30, resulting in rent-share margins of error of no more than 0.75 percentage points. We included these uncertainty intervals in our results. Some metros, such as Houston and Seattle, have overlapping rent-share intervals, making their exact rankings difficult to distinguish. These intervals account for uncertainty in the ACS rent estimates only, since BLS does not publish standard errors for median wages. We also recalculated both affordability measures to confirm that our stored results were accurate within 0.005 due to rounding. Finally, we used the interquartile range (IQR) method to identify 14 metros with unusually high or low rent shares and 11 with unusual adjusted wages. Examples include Napa, CA, with a rent share of 60.1%, and San Jose, CA, with an adjusted wage of $74,686. After reviewing these values, we kept them because they appeared to reflect actual differences between housing and labor markets rather than data errors.

**Completeness.** The ACS and BLS files each cover all 393 MSAs in the OMB Bulletin 23-01 delineation used by these 2024 data (387 in the states and DC, 6 in Puerto Rico). The RPP file covers the 387 non-Puerto Rico metros, because BEA's RPPs are published for the 50 states and DC only. The join therefore keeps 387 of 393 metros (98.5%). We excluded the six Puerto Rico metros rather than estimating their missing cost-of-living values. No cleaned file has a missing value in any column, and all 25 focus metros are present. Two raw PlainCost columns, `population` and `median_income`, are empty in every row and were dropped. The cleaning log ([`reports/cleaning_log.json`](reports/cleaning_log.json)) records every dropped row by reason, so the path from raw to cleaned counts can be audited.

**Timeliness.** All three sources describe 2024. The ACS figures cover calendar 2024 (released September 11, 2025). The OEWS May 2024 estimates pool survey panels collected from November 2021 to May 2024 (released April 2025), so they lag current wages more than the label suggests. BLS initially withheld Colorado's May 2024 estimates and published them later; the metro workbook in our archive is dated February 24, 2026 and includes all seven Colorado metros. The BEA 2024 RPPs were released February 19, 2026. When we collected data in November 2026, newer ACS (2025, released October 29, 2026) and OEWS (May 2025, released May 15, 2026) data existed, but the 2025 RPPs were not scheduled until December 10, 2026. We chose consistency over recency: 2024 is the latest year available from all three sources. The data are about two years old, and both rents and wages have moved since.

**Consistency.** Every CBSA code is five digits, with no duplicates in any source. The ACS and BLS code sets are identical, and the RPP codes are a subset of them. That is strong evidence that all three sources use the same geographic delineation, which our project plan had flagged as a risk. To confirm that each code names the same place, we compared metro names across sources after cleaning: ignoring accents, there are zero disagreements, and ACS and BLS names match exactly for 391 of 393 metros. The two exceptions are the BLS spellings "Mayaguez" and "Bayamon" without accents. Units are made consistent explicitly (monthly rent × 12 against annual wages; RPP as an index with U.S. = 100). Since the RPP already includes housing costs, we kept adjusted wages and rent shares separate to avoid counting housing costs twice.

## Data cleaning

Cleaning is done by [`scripts/clean_sources.py`](scripts/clean_sources.py), which reads each raw file directly (no manual edits or spreadsheet steps) and writes one cleaned CSV per source plus the cleaning log. Each operation addresses a specific issue found while profiling the raw data:

**ACS rent ([`data/clean/rent_2024_clean.csv`](data/clean/rent_2024_clean.csv)).**
- *Read inside the ZIP.* The data CSV is read straight from the downloaded archive, so no one has to unzip or rename anything by hand.
- *Drop the label row.* data.census.gov adds a second header row of human-readable labels ("Geography", "Geographic Area Name", ...). It would otherwise be parsed as a data row; it is the one row removed (394 read, 393 kept).
- *Extract the join key.* ACS identifies areas with `GEO_ID` values such as `310M700US10180`, while the other sources use the bare code `10180`. A regular expression keeps the five-digit CBSA code, which solves the identifier-format inconsistency and also filters out any non-metro geography.
- *Convert and validate numbers.* Estimates and margins become integers; Census annotation symbols (`-`, `N`, `(X)`, `**`, `***`) are treated as missing, and rows without a positive rent would be dropped. None were.
- *Standardize names.* The " Metro Area" suffix is removed from all 393 names so they can be compared with the other sources.

**BLS wages ([`data/clean/wages_2024_clean.csv`](data/clean/wages_2024_clean.csv)).**
- *Stream the workbook.* The 150,176-row Excel file is parsed as streamed XML, reading only the seven columns we need, so it runs on an ordinary laptop without loading the whole workbook into memory.
- *Select one row per metro.* The file is long-format, with one row per occupation. We keep only rows for all occupations (`OCC_CODE` 00-0000), all industries (`NAICS` 000000) and all ownerships (`OWN_CODE` 1235), which removes the 149,783 detailed occupation and industry rows and leaves 393.
- *Validate codes.* Area codes are zero-padded and checked against the same five-digit CBSA pattern as the other sources; all 393 passed. Nonmetropolitan areas are in a separate workbook that we do not read.
- *Handle special symbols.* BLS symbols for unavailable or top-coded wages (`*`, `**`, `#`) are treated as missing. No metro lost its median wage, so all 393 MSAs remain.

**PlainCost RPP ([`data/clean/cost_of_living_2024_clean.csv`](data/clean/cost_of_living_2024_clean.csv)).**
- *Skip comment lines.* The four `#` lines at the top would break the CSV header; they are skipped (their license text is recorded in our documentation instead).
- *Keep metros and the right year.* The 51 state rows are dropped (438 read, 387 kept) and only `data_year` 2024 is accepted (all rows were 2024).
- *Validate codes.* Codes are zero-padded to five digits and checked with the same pattern as the other sources; all already conformed.
- *Clean names.* Two names carried a footnote marker (" *" after "Enid, OK" and "Twin Falls, ID") and one carried a long suffix ("Bridgeport-Stamford-Danbury, CT Metropolitan Statistical Area"). Removing them lets the cross-source name check pass.
- *Drop unused columns.* `population` and `median_income` (empty), `slug` and `state_abbr` (duplicate the name), and `rpp_goods` and `rpp_services` (not used) are removed. We kept `rpp_rents` for the accuracy cross-check.
- *Rename the file.* The downloaded name contained a space and "(2)"; we renamed it `plaincost_rpp_2024.csv` to simplify file handling.

**All sources.** Columns were renamed to state their units (for example `median_gross_rent_monthly_usd`), rows are sorted by CBSA code, and each file records its year and source. We did not impute any value and did not remove any outliers. Unusual values were flagged in the quality report for review instead, because they reflect real places. During integration, the six Puerto Rico metros without an RPP are written to [`reports/unmatched_metro_codes.csv`](reports/unmatched_metro_codes.csv) with the reason, rather than silently disappearing.

## Findings

All results were generated using scripts/analyze.py and are stored in results/analysis_summary.json, results/focus_metros_2024.csv, and results/all_metros_ranked_2024.csv. Figures were generated using scripts/visualize.py.

- Cost-adjusted wage = Median annual wage / (RPP / 100)
- Rent share (%) = (Median monthly rent × 12 / Median annual wage) × 100

**RQ1: cost-adjusted wages.** Among the 25 largest metros, the highest median wages after dividing by the RPP are San Francisco ($63,972), Washington ($62,847), Seattle ($60,747), Boston ($59,686) and Denver ($57,770). The lowest are Miami ($41,978), Orlando ($44,775), Riverside ($45,320), Los Angeles ($47,100) and Tampa ($47,299). The adjustment lowers the wage in 20 of these 25 metros, because their prices are above the national average, and it reorders the list (Figure 1). Los Angeles drops from 10th to 22nd because its prices are 13.6% above the national average, and Phoenix drops from 15th to 20th. St. Louis climbs from 20th to 10th, San Antonio from 24th to 18th and Charlotte from 18th to 14th. Nationally, the top adjusted wages are in San Jose ($74,686), Rochester, MN ($65,205) and Boulder, CO ($64,172).

![Figure 1: Median wage before and after the cost-of-living adjustment, 25 largest metros](figures/fig1_adjusted_wage_top25.png)

**RQ2: rent as a share of the median wage.** Annual rent ranges from 28.7% of median wages in St. Louis to 52.2% in Miami (Figure 2). Only St. Louis and Detroit (29.5%) fall below the common 30% housing affordability benchmark, while Minneapolis (30.1%) is close to the benchmark when accounting for its rent margin of error. Across all 387 metros, the median rent share is 31.5%, with 225 metros exceeding 30%. Among the largest metros, Florida and Southern California have some of the highest rent shares. Our measure compares metropolitan-level medians rather than actual household rent burdens.

![Figure 2: Annual rent as a share of the median wage, 25 largest metros](figures/fig2_rent_share_top25.png)

**RQ3: do higher wages come with higher costs?** Across all 387 metros, median wages are positively correlated with median rent (Pearson r = 0.60, Spearman ρ = 0.52) and overall price levels (Pearson r = 0.71, Spearman ρ = 0.69). A $1,000 higher median annual wage is associated with approximately $35.60 higher monthly rent. A 1% higher wage is associated with 1.21% higher rent but only 0.40% higher overall prices. These results suggest that higher-wage metros generally offer greater purchasing power (r = 0.84), although there is a weak positive relationship between wages and rent share (r = 0.13).

![Figure 3: Median wage against median rent and against the RPP, all 387 metros](figures/fig3_wage_rent_price_relationships.png)

**Overall.** Giving equal weight to adjusted wages and rent affordability, the most balanced large metros are Minneapolis-St. Paul (74.4 out of 100), St. Louis (65.9), Washington (63.7), Baltimore (63.3), and Seattle (61.5). For recent graduates, our findings suggest that it is important to consider both purchasing power and housing costs when comparing job offers in different cities.

## Future work

**Lessons learned.** Our most costly mistake came at the start: we first downloaded the 2023 ACS 5-year table instead of the 2024 1-year table. Checking the vintage, survey type and geography of every file before anything else, and recording a checksum at download time, would have saved us time. A second lesson was to read the definition of every index before combining it with other data. Learning that the RPP already contains housing costs changed our design and kept us from counting rent twice. Third, identifiers can match while the data still disagree, so codes alone are not enough. Comparing names across sources is a simple but useful check that caught footnote markers and suffixes we would otherwise have missed, and gave us confidence that a CBSA code means the same place in every file. Fourth, it is easier to make a project reproducible from the beginning. Our Milestone 3 scripts worked, but they had to be run by hand in the right order with manually placed files. Turning them into a Snakemake pipeline meant fixing argument handling, file locations and a hidden dependency, which surfaced only when we ran the workflow in a fresh virtual environment. Finally, reporting uncertainty helped us understand that some metros have overlapping rent-share intervals, making their exact rankings difficult to distinguish.

**Future work.** The biggest improvement would be data closer to a recent graduate's situation. On the income side, OEWS also publishes the 25th wage percentile and occupation-level medians, so we could compare entry-level pay, or the pay of common graduate occupations such as software developers, accountants and registered nurses, instead of the all-occupation median. Census microdata (ACS PUMS) would allow estimates for workers aged 22 to 27 with a bachelor's degree. On the housing side, the median for all renters understates what a newcomer pays. HUD Fair Market Rents, which reflect recent movers, or ACS rent by number of bedrooms (table B25031) would better represent a graduate renting a studio or one-bedroom apartment.

A second direction is coverage of other costs. Our measures ignore taxes, which vary widely between states with and without an income tax (for example Texas and Washington versus California). They also ignore student-loan payments and commuting costs. Adding state and local tax rates would make the adjusted wage closer to take-home purchasing power.

Third, the analysis is a single-year snapshot. The ACS 2025 and OEWS May 2025 data are already available, and BEA's 2025 RPPs are scheduled for December 2026. Because the workflow is automated, adding years would mostly mean adding entries to the manifest and replacing the year written into a few file names and labels with a parameter. A time series would show whether rent burdens are rising faster in some metros than others.

Fourth, the uncertainty analysis could be extended: bootstrapping rankings from the ACS margins, and testing how sensitive the composite affordability score is to its equal weighting. Finally, we would publish the integrated dataset with a persistent identifier (for example a Zenodo DOI linked to the GitHub release), making it more findable and citable in line with the FAIR principles, and extend coverage to Puerto Rico if a suitable price index can be found.

## Challenges

**Getting the right data.** The Census website offers many years and survey types for the same table, and our first download was the 2023 ACS 5-year dataset rather than the 2024 1-year dataset we needed. Mixing them would have compared 2019-2023 rents with 2024 wages and prices. We replaced it with the 2024 1-year table, and the file name, manifest and SHA-256 digest now pin the exact table used. Using PlainCost created a related question: could we trust a third-party copy of BEA's data? We answered it by checking the extract against the highest and lowest values BEA published.

**Working with a large, awkward file.** The OEWS workbook is large and in long format, with hundreds of occupations for every area, and loading all of it to keep one row per metro wastes memory. We stream the worksheet's XML instead and keep only the all-occupation rows. The file's size also raised a storage question, since GitHub warns about files over 50 MB, so the acquisition script can download the file from BLS automatically if it is not present.

**Matching metros across sources.** Even with a shared CBSA code, we had to confirm that the three sources describe the same places. Six metros were missing from the price data, and we had to work out why before deciding what to do. All six are in Puerto Rico, and BEA does not publish RPPs there, so we excluded them and documented the reason rather than estimating values. Name differences (suffixes, footnote markers, accents) also had to be separated from real mismatches, which we did by normalizing names and comparing them across all three sources.

**Avoiding misleading comparisons.** A natural approach, subtracting rent from wages and then adjusting for cost of living, would count housing twice, because the RPP already includes rents. We kept the two measures separate instead: rent share answers RQ2, and the RPP-adjusted wage answers RQ1. We also had to be careful in how we describe results, since the data describe all workers and all renters, not recent graduates.

**Choosing which cities to compare.** Our plan called for 20 to 30 metros but left the selection rule open. Picking cities by hand would have let our own expectations shape the results, so we needed a rule we could state and defend. We chose the 25 most populous metros, the places most graduates actually consider, and computed the relationships for RQ3 on all 387 metros so that conclusion does not depend on the choice.

**Making the work reproducible.** Moving from scripts that each of us ran by hand to a single automated workflow took more effort than any analysis step. Testing in a fresh virtual environment exposed a package dependency our own machines had hidden, and we rewrote the calculation to remove it. Splitting the three datasets among three people also meant the cleaned files had to share a join key, naming conventions and a reference year before they could be combined.

## Reproducing

Requirements: Git and Python 3.11 or newer. A full run takes under a minute on a laptop; most of the time goes to reading the BLS workbook.

1. **Clone the repository and check out the final release.**
   ```bash
   git clone https://github.com/ginali3-design/IS_477_ARG.git
   cd IS_477_ARG
   git checkout final-project
   ```
2. **Create a virtual environment and install the dependencies** ([`requirements.txt`](requirements.txt); exact versions of every package from `pip freeze` are in [`requirements-lock.txt`](requirements-lock.txt)).
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. **Raw data.** All three raw files are in [`data/raw/`](data/raw/). You do not need to download anything: the first workflow step verifies each file's SHA-256 digest against [`data/raw/sources.json`](data/raw/sources.json). If a file is missing, that step downloads it from the URL in the manifest first. If BLS refuses an automated download, download "May 2024, Metropolitan and nonmetropolitan area" from https://www.bls.gov/oes/tables.htm and save it as `data/raw/oesm24ma.zip`; the checksum confirms it is the same file.
4. **Run the whole workflow.** `--forceall` regenerates every output, even though the outputs are committed.
   ```bash
   snakemake --cores 1 --forceall
   ```
   Without Snakemake, the equivalent is `python run_all.py`, which calls the same six scripts in the same order.
5. **Check the results.** The workflow recreates [`data/clean/`](data/clean/), [`data/integrated/`](data/integrated/), [`reports/`](reports/), [`results/`](results/) and [`figures/`](figures/). The checksum report should show `"all_verified": true`, and `git status` should show no changes to the data, results or figures. Only the timestamps inside the checksum and quality reports differ.

**Workflow stages** ([`Snakefile`](Snakefile)): each rule calls one script.

| Stage | Script | Main outputs |
|---|---|---|
| 1. Acquire and verify | [`scripts/acquire_data.py`](scripts/acquire_data.py) | `reports/checksum_verification.json` |
| 2. Clean | [`scripts/clean_sources.py`](scripts/clean_sources.py) | `data/clean/*.csv`, `reports/cleaning_log.json` |
| 3. Integrate | [`scripts/integrate.py`](scripts/integrate.py) | `data/integrated/merged_metros_2024.csv`, `reports/unmatched_metro_codes.csv`, `reports/integration_summary.json` |
| 4. Assess quality | [`scripts/assess_quality.py`](scripts/assess_quality.py) | `reports/data_quality_report.json`, `.md` |
| 5. Analyze | [`scripts/analyze.py`](scripts/analyze.py) | `results/*.csv`, `results/analysis_summary.json` |
| 6. Visualize | [`scripts/visualize.py`](scripts/visualize.py) | `figures/*.png` |

**Repository structure and naming.** Our file names state content and year (for example `rent_2024_clean.csv`); raw files keep their publisher names except where the name contained spaces.

```
config/focus_metros.csv      25 most populous metros (analysis parameter)
data/raw/                    original downloads + sources.json (URLs, licenses, SHA-256)
data/clean/                  one cleaned CSV per source
data/integrated/             joined table (387 metros)
results/                     analysis tables and numeric summary
figures/                     report figures
reports/                     checksum, cleaning, integration and quality reports
metadata/                    data dictionary, DataCite and DCAT metadata
scripts/                     one script per workflow stage
Snakefile, run_all.py        workflow orchestration
LICENSE, LICENSE-DATA.md     MIT (code) and CC BY 4.0 (data)
ProjectPlan.md, StatusReport.md   Milestone 2 and 3 reports
```

**Metadata.** A data dictionary is in [`metadata/data_dictionary.md`](metadata/data_dictionary.md). Machine-readable descriptive metadata is provided in two standards: DataCite ([`metadata/datacite.json`](metadata/datacite.json)) and DCAT ([`metadata/dcat.jsonld`](metadata/dcat.jsonld)).

## Contribution statement

Work was divided evenly: each member owned one dataset from acquisition through cleaning, one-third of the workflow code, and one-third of the report.

- **Gina Li**
  - Data: located, downloaded and cleaned the Census ACS 2024 rent data (table B25064), including the GEO_ID-to-CBSA conversion and name standardization.
  - Code: wrote the integration step ([`scripts/integrate.py`](scripts/integrate.py)), including the CBSA join, the cross-source name check and the unmatched-metro file, and the figures ([`scripts/visualize.py`](scripts/visualize.py)).
  - Documentation: wrote the data dictionary and the DataCite and DCAT metadata ([`metadata/`](metadata/)).
  - Report: wrote the Data profile and Findings sections; drafted the Milestone 2 project plan and Milestone 3 status report.
- **Aryan Sharma**
  - Data: acquired and cleaned the BLS OEWS May 2024 wage data, including the streamed parsing of the 150,176-row workbook.
  - Code: wrote the quality assessment ([`scripts/assess_quality.py`](scripts/assess_quality.py)) covering accuracy, completeness, timeliness and consistency, and the analysis ([`scripts/analyze.py`](scripts/analyze.py)): city selection, rankings, rent shares with margins of error, correlations and the affordability score.
  - Report: wrote the Data quality and Data cleaning sections.
- **Ryan Lewis**
  - Data: acquired and cleaned the PlainCost/BEA Regional Price Parity data and worked out how the RPP index could adjust wages without double-counting housing.
  - Code: wrote the acquisition and SHA-256 verification step ([`scripts/acquire_data.py`](scripts/acquire_data.py), [`data/raw/sources.json`](data/raw/sources.json)) and the workflow automation ([`Snakefile`](Snakefile), [`run_all.py`](run_all.py), requirements files), and tested the workflow in a fresh environment.
  - Documentation: prepared the software and data licenses ([`LICENSE`](LICENSE), [`LICENSE-DATA.md`](LICENSE-DATA.md)).
  - Report: wrote the Future work, Challenges, Reproducing and References sections.
- **All members:** wrote the Summary together, reviewed each other's code and sections, and checked the final results against the source data.

## References

**Data**

- PlainCost. (2026). *Regional Price Parities extract, 2024* [Data set; CC BY 4.0; compiled from U.S. Bureau of Economic Analysis data]. https://plaincost.com/data
- U.S. Bureau of Economic Analysis. (2026). *Regional price parities by state and metro area, 2024* [Data set]. https://www.bea.gov/data/prices-inflation/regional-price-parities-state-and-metro-area
- U.S. Bureau of Economic Analysis. (2026, February 19). *Real personal consumption expenditures by state and real personal income by state, 2024* [News release]. https://www.bea.gov/news/2026/real-personal-consumption-expenditures-state-and-real-personal-income-state-2024
- U.S. Bureau of Labor Statistics. (2025). *Occupational Employment and Wage Statistics, May 2024: Metropolitan and nonmetropolitan area estimates* [Data set]. https://www.bls.gov/oes/tables.htm
- U.S. Census Bureau. (2025). *Median gross rent (dollars), Table B25064, American Community Survey 2024 1-year estimates* [Data set]. https://data.census.gov/table/ACSDT1Y2024.B25064
- U.S. Census Bureau. (2025). *Annual estimates of the resident population for metropolitan statistical areas: April 1, 2020 to July 1, 2024 (CBSA-MET-EST2024-POP)* [Data set]. https://www.census.gov/data/datasets/time-series/demo/popest/2020s-total-metro-and-micro-statistical-areas.html
- U.S. Office of Management and Budget. (2023). *OMB Bulletin No. 23-01: Revised delineations of metropolitan statistical areas, micropolitan statistical areas, and combined statistical areas.*

**Software**

- Harris, C. R., Millman, K. J., van der Walt, S. J., et al. (2020). Array programming with NumPy. *Nature, 585*, 357–362. https://doi.org/10.1038/s41586-020-2649-2
- Hunter, J. D. (2007). Matplotlib: A 2D graphics environment. *Computing in Science & Engineering, 9*(3), 90–95. https://doi.org/10.1109/MCSE.2007.55
- Mölder, F., Jablonski, K. P., Letcher, B., et al. (2021). Sustainable data analysis with Snakemake. *F1000Research, 10*, 33. https://doi.org/10.12688/f1000research.29032.2
- Python Software Foundation. (2024). *Python language reference, version 3.13*. https://www.python.org
- The pandas development team. (2026). *pandas-dev/pandas: Pandas* (Version 3.1.2) [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.3509134

**Methods**

- Wilkinson, M. D., Dumontier, M., Aalbersberg, I. J., et al. (2016). The FAIR Guiding Principles for scientific data management and stewardship. *Scientific Data, 3*, 160018. https://doi.org/10.1038/sdata.2016.18

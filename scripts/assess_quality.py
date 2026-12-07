"""Stage 4 - Assess data quality on four dimensions: accuracy, completeness,
timeliness and consistency.

Reads the cleaned sources, the integrated table, the cleaning log, the
integration summary and the checksum report, runs the checks below and writes
a machine-readable JSON report plus a human-readable Markdown report.

Usage:
    python scripts/assess_quality.py <clean_dir> <merged.csv> <cleaning_log.json> \
        <integration_summary.json> <checksum_report.json> <focus_metros.csv> \
        <quality_report.json> <quality_report.md>
"""
import json
import sys
from datetime import date
from pathlib import Path

import pandas as pd

# Plausibility bounds for 2024 U.S. metro values (deliberately wide: they catch unit
# or parsing errors such as hourly wages, cents, or an index stored as a fraction).
BOUNDS = {'median_gross_rent_monthly_usd': (300, 5000),
          'median_annual_wage_usd': (15000, 200000),
          'rpp_overall_index': (60, 150)}

# Reference periods and release dates, from each publisher's documentation.
TIMELINESS = [
    {'source': 'Census ACS 2024 1-year, B25064', 'reference_period': 'Calendar year 2024 (interviews Jan 1 - Dec 31, 2024)',
     'released': '2025-09-11', 'newer_vintage_available': '2025 ACS 1-year released 2026-10-29'},
    {'source': 'BLS OEWS May 2024', 'reference_period': 'May 2024 estimate pooled from six semiannual panels (Nov 2021 - May 2024)',
     'released': '2025-04-02', 'newer_vintage_available': 'May 2025 OEWS released 2026-05-15'},
    {'source': 'BEA RPP 2024 (via PlainCost)', 'reference_period': 'Calendar year 2024 price levels',
     'released': '2026-02-19', 'newer_vintage_available': 'None at data collection; 2025 RPPs scheduled for 2026-12-10'},
]


def missing_counts(df):
    return {c: int((df[c].isna() | (df[c].astype(str).str.strip() == '')).sum()) for c in df.columns}


def iqr_outliers(series, k=1.5):
    q1, q3 = series.quantile([0.25, 0.75])
    lo, hi = q1 - k * (q3 - q1), q3 + k * (q3 - q1)
    return series[(series < lo) | (series > hi)], (round(lo, 2), round(hi, 2))


def main():
    (clean_dir, merged_path, log_path, integ_path, checksum_path, focus_path,
     out_json, out_md) = map(Path, sys.argv[1:9])
    rent = pd.read_csv(clean_dir / 'rent_2024_clean.csv', dtype={'cbsa_code': str})
    wages = pd.read_csv(clean_dir / 'wages_2024_clean.csv', dtype={'cbsa_code': str})
    rpp = pd.read_csv(clean_dir / 'cost_of_living_2024_clean.csv', dtype={'cbsa_code': str})
    merged = pd.read_csv(merged_path, dtype={'cbsa_code': str})
    log = json.loads(log_path.read_text(encoding='utf-8'))
    integ = json.loads(integ_path.read_text(encoding='utf-8'))
    checksums = json.loads(checksum_path.read_text(encoding='utf-8'))
    focus = pd.read_csv(focus_path, dtype={'cbsa_code': str})
    sources = {'rent': rent, 'wages': wages, 'rpp': rpp}

    # ---------------- Accuracy ----------------
    range_violations = {}
    for col, (lo, hi) in BOUNDS.items():
        bad = merged[(merged[col] < lo) | (merged[col] > hi)]
        range_violations[col] = {'bounds': [lo, hi], 'violations': int(len(bad)),
                                 'min': float(merged[col].min()), 'max': float(merged[col].max())}

    # ACS sampling precision: 90% MOE -> standard error -> coefficient of variation.
    cv = (rent['rent_moe_usd'] / 1.645) / rent['median_gross_rent_monthly_usd'] * 100
    precision = {'median_cv_pct': round(float(cv.median()), 2), 'max_cv_pct': round(float(cv.max()), 2),
                 'metros_cv_over_5pct': int((cv > 5).sum()), 'metros_cv_over_10pct': int((cv > 10).sum()),
                 'median_moe_usd': float(rent['rent_moe_usd'].median()),
                 'max_moe_usd': float(rent['rent_moe_usd'].max())}

    # Cross-source validation: ACS median rent should track BEA's housing-rent price parity.
    pair = merged[['median_gross_rent_monthly_usd', 'rpp_rents_index']].dropna()
    cross = {'pearson_r': round(float(pair.corr(method='pearson').iloc[0, 1]), 3),
             'spearman_rho': round(float(pair.rank().corr().iloc[0, 1]), 3), 'n': int(len(pair))}  # Pearson on ranks

    # Recompute the derived measures independently and compare with the integrated table.
    share = 12 * merged['median_gross_rent_monthly_usd'] / merged['median_annual_wage_usd'] * 100
    adj = merged['median_annual_wage_usd'] / (merged['rpp_overall_index'] / 100)
    recompute = {'max_abs_diff_rent_share_pct_points': round(float((share - merged['annual_rent_pct_median_wage']).abs().max()), 4),
                 'max_abs_diff_adjusted_wage_usd': round(float((adj - merged['rpp_adjusted_median_wage_usd']).abs().max()), 4)}

    flagged = {}
    for col in ['annual_rent_pct_median_wage', 'rpp_adjusted_median_wage_usd']:
        out, fence = iqr_outliers(merged[col])
        rows = merged.loc[out.index, ['cbsa_code', 'metro_name', col]].sort_values(col, ascending=False)
        flagged[col] = {'iqr_fences': list(fence), 'count': int(len(rows)), 'metros': rows.to_dict('records')}

    accuracy = {'checksums_all_verified': checksums.get('all_verified'),
                'checksum_status': {f['id']: f['status'] for f in checksums['files']},
                'plausibility_ranges': range_violations, 'acs_rent_sampling_precision': precision,
                'cross_source_rent_validation': cross, 'derived_value_recomputation': recompute,
                'statistical_outliers_for_review': flagged}

    # ---------------- Completeness ----------------
    union = integ['union_cbsa_count']
    completeness = {
        'cleaning_log': {k: {'raw_rows_read': v['raw_rows_read'], 'rows_kept': v['rows_kept'],
                             'rows_dropped': v['rows_dropped']} for k, v in log.items()},
        'missing_values_in_cleaned_files': {k: missing_counts(df) for k, df in sources.items()},
        'coverage_of_all_cbsas': {k: f'{len(df)}/{union}' for k, df in sources.items()},
        'expected_universe_note': 'OMB Bulletin 23-01 defines 393 metropolitan statistical areas (387 in the 50 states and DC, 6 in Puerto Rico).',
        'matched_rows': integ['matched_cbsa_count'], 'match_rate_pct': integ['match_rate_pct_of_union'],
        'focus_metros_present': f"{int(focus['cbsa_code'].isin(merged['cbsa_code']).sum())}/{len(focus)}"}

    # ---------------- Timeliness ----------------
    years = {k: sorted(df['year'].astype(int).unique().tolist()) for k, df in sources.items()}
    timeliness = {'year_values_found': years, 'all_sources_2024': all(v == [2024] for v in years.values()),
                  'data_age_years_at_assessment': date.today().year - 2024,
                  'assessed_on': date.today().isoformat(), 'reference_periods': TIMELINESS}

    # ---------------- Consistency ----------------
    fmt = {k: int((~df['cbsa_code'].str.fullmatch(r'\d{5}')).sum()) for k, df in sources.items()}
    dups = {k: int(df['cbsa_code'].duplicated().sum()) for k, df in sources.items()}
    codes = {k: set(df['cbsa_code']) for k, df in sources.items()}
    raw_name_exact = int((rent.set_index('cbsa_code')['metro_name_acs']
                          .reindex(wages['cbsa_code']).values == wages['metro_name_bls'].values).sum())
    consistency = {'invalid_cbsa_format': fmt, 'duplicate_cbsa': dups,
                   'rent_and_wage_code_sets_identical': codes['rent'] == codes['wages'],
                   'rpp_codes_subset_of_rent_codes': codes['rpp'] <= codes['rent'],
                   'acs_vs_bls_exact_name_matches_after_cleaning': f'{raw_name_exact}/{len(wages)}',
                   'name_disagreements_after_accent_folding': len(integ['name_disagreements_after_accent_folding']),
                   'units': {'median_gross_rent_monthly_usd': 'USD per month', 'median_annual_wage_usd': 'USD per year',
                             'rpp_overall_index': 'index, U.S. = 100'}}

    report = {'accuracy': accuracy, 'completeness': completeness, 'timeliness': timeliness, 'consistency': consistency}
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, indent=2, default=str) + '\n', encoding='utf-8')

    # ---------------- Markdown summary ----------------
    md = ['# Data quality report', '', f'Generated by `scripts/assess_quality.py` on {date.today().isoformat()}.', '',
          '## Accuracy', '',
          f"- SHA-256 verification of raw files: {accuracy['checksum_status']}",
          f"- Plausibility-range violations: " + ', '.join(f"{c} {v['violations']}" for c, v in range_violations.items()),
          f"- ACS rent sampling precision: median CV {precision['median_cv_pct']}%, max CV {precision['max_cv_pct']}%; "
          f"{precision['metros_cv_over_5pct']} metros above 5%, {precision['metros_cv_over_10pct']} above 10%",
          f"- Cross-source check, ACS median rent vs BEA rents RPP (n={cross['n']}): Pearson r = {cross['pearson_r']}, Spearman rho = {cross['spearman_rho']}",
          f"- Recomputed derived values, max difference: rent share {recompute['max_abs_diff_rent_share_pct_points']} pts, adjusted wage ${recompute['max_abs_diff_adjusted_wage_usd']}",
          f"- IQR outliers flagged for review: rent share {flagged['annual_rent_pct_median_wage']['count']}, "
          f"adjusted wage {flagged['rpp_adjusted_median_wage_usd']['count']}", '',
          '## Completeness', '']
    for k, v in completeness['cleaning_log'].items():
        md.append(f"- {k}: {v['raw_rows_read']} raw rows -> {v['rows_kept']} kept; dropped {v['rows_dropped']}")
    md += [f"- Coverage of the {union} CBSAs: {completeness['coverage_of_all_cbsas']}",
           f"- Missing values in cleaned files: {sum(sum(v.values()) for v in completeness['missing_values_in_cleaned_files'].values())}",
           f"- Matched rows after integration: {completeness['matched_rows']} ({completeness['match_rate_pct']}%)",
           f"- Focus metros present: {completeness['focus_metros_present']}", '', '## Timeliness', '',
           f"- Year values: {years}", f"- Data age at assessment: {timeliness['data_age_years_at_assessment']} years", '']
    md += [f"- {t['source']}: {t['reference_period']}; released {t['released']}; newer: {t['newer_vintage_available']}" for t in TIMELINESS]
    md += ['', '## Consistency', '', f"- Invalid CBSA formats: {fmt}", f"- Duplicate CBSAs: {dups}",
           f"- Rent and wage CBSA sets identical: {consistency['rent_and_wage_code_sets_identical']}",
           f"- RPP CBSAs a subset of rent CBSAs: {consistency['rpp_codes_subset_of_rent_codes']}",
           f"- Name disagreements across sources after cleaning (accent-insensitive): {consistency['name_disagreements_after_accent_folding']}", '']
    out_md.write_text('\n'.join(md), encoding='utf-8')
    print('\n'.join(md))


if __name__ == '__main__':
    if len(sys.argv) != 9:
        raise SystemExit(__doc__)
    main()

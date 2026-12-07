"""Stage 5 - Answer the three research questions.

RQ1  Which major metros offer the highest wages after adjusting for cost of living?
RQ2  How much of the median annual wage would go toward rent in each metro?
RQ3  Do metros with higher wages also have higher rent and overall prices?

City selection: the "major metros" are the 25 most populous metropolitan statistical
areas (Census Bureau Vintage 2024 estimates, listed in config/focus_metros.csv).
Rankings are reported for these 25; correlations for RQ3 use all 387 matched metros
so the conclusion does not depend on which metros were selected.

Usage:
    python scripts/analyze.py <merged.csv> <focus_metros.csv> <results_dir>
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RENT_BURDEN_THRESHOLD = 30.0  # HUD convention: housing costs above 30% of income are a burden


def ols_slope(x, y):
    xc = x - x.mean()
    return float((xc * (y - y.mean())).sum() / (xc ** 2).sum())


def corr_block(df, x, y):
    # Spearman rho = Pearson r on average ranks (avoids a SciPy dependency).
    return {'pearson_r': round(float(df[x].corr(df[y])), 3),
            'spearman_rho': round(float(df[x].rank().corr(df[y].rank())), 3), 'n': int(len(df))}


def main():
    merged_path, focus_path, out_dir = map(Path, sys.argv[1:4])
    out_dir.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(merged_path, dtype={'cbsa_code': str})
    focus_cfg = pd.read_csv(focus_path, dtype={'cbsa_code': str})

    # Validate the selection list against the integrated data before using it.
    missing = set(focus_cfg['cbsa_code']) - set(df['cbsa_code'])
    if missing:
        raise SystemExit(f'Focus metros missing from integrated data: {sorted(missing)}')
    names = df.set_index('cbsa_code')['metro_name']
    wrong = [c for c, p in zip(focus_cfg['cbsa_code'], focus_cfg['expected_name_prefix']) if not names[c].startswith(p)]
    if wrong:
        raise SystemExit(f'CBSA codes whose names do not match the selection list: {wrong}')

    # ACS 90% margin of error carried into the rent-share measure.
    df['rent_share_low_pct'] = (12 * (df['median_gross_rent_monthly_usd'] - df['rent_moe_usd'])
                                / df['median_annual_wage_usd'] * 100).round(2)
    df['rent_share_high_pct'] = (12 * (df['median_gross_rent_monthly_usd'] + df['rent_moe_usd'])
                                 / df['median_annual_wage_usd'] * 100).round(2)
    df['above_30pct_rent_burden'] = df['annual_rent_pct_median_wage'] > RENT_BURDEN_THRESHOLD
    df['wage_change_from_rpp_usd'] = (df['rpp_adjusted_median_wage_usd'] - df['median_annual_wage_usd']).round(2)

    # National ranks (1 = best) across all 387 metros.
    df['rank_nominal_wage'] = df['median_annual_wage_usd'].rank(ascending=False, method='min').astype(int)
    df['rank_adjusted_wage'] = df['rpp_adjusted_median_wage_usd'].rank(ascending=False, method='min').astype(int)
    df['rank_rent_share'] = df['annual_rent_pct_median_wage'].rank(ascending=True, method='min').astype(int)
    # Composite: equal-weight average of the two percentile scores (0-100, higher = more affordable).
    pct_wage = df['rpp_adjusted_median_wage_usd'].rank(pct=True)
    pct_rent = (-df['annual_rent_pct_median_wage']).rank(pct=True)
    df['affordability_score'] = ((pct_wage + pct_rent) / 2 * 100).round(1)
    df = df.sort_values('affordability_score', ascending=False)
    df.to_csv(out_dir / 'all_metros_ranked_2024.csv', index=False)

    # ---------- Focus metros (the 25 largest) ----------
    focus = focus_cfg[['pop_rank_2024', 'cbsa_code', 'population_2024']].merge(df, on='cbsa_code')
    focus['focus_rank_adjusted_wage'] = focus['rpp_adjusted_median_wage_usd'].rank(ascending=False, method='min').astype(int)
    focus['focus_rank_rent_share'] = focus['annual_rent_pct_median_wage'].rank(method='min').astype(int)
    focus['focus_rank_nominal_wage'] = focus['median_annual_wage_usd'].rank(ascending=False, method='min').astype(int)
    focus['focus_rank_affordability'] = focus['affordability_score'].rank(ascending=False, method='min').astype(int)
    focus = focus.sort_values('focus_rank_affordability')
    focus.to_csv(out_dir / 'focus_metros_2024.csv', index=False)

    def records(frame, cols):
        return frame[cols].to_dict('records')

    by_adj = focus.sort_values('rpp_adjusted_median_wage_usd', ascending=False)
    by_share = focus.sort_values('annual_rent_pct_median_wage')
    rank_moves = focus.assign(move=focus['focus_rank_nominal_wage'] - focus['focus_rank_adjusted_wage'])

    summary = {
        'n_all_metros': int(len(df)), 'n_focus_metros': int(len(focus)),
        'national_medians_all_metros': {
            'median_annual_wage_usd': float(df['median_annual_wage_usd'].median()),
            'median_gross_rent_monthly_usd': float(df['median_gross_rent_monthly_usd'].median()),
            'annual_rent_pct_median_wage': float(df['annual_rent_pct_median_wage'].median()),
            'rpp_adjusted_median_wage_usd': float(df['rpp_adjusted_median_wage_usd'].median())},
        'rq1_adjusted_wage': {
            'focus_top5': records(by_adj.head(5), ['metro_name', 'median_annual_wage_usd', 'rpp_overall_index', 'rpp_adjusted_median_wage_usd']),
            'focus_bottom5': records(by_adj.tail(5), ['metro_name', 'median_annual_wage_usd', 'rpp_overall_index', 'rpp_adjusted_median_wage_usd']),
            'largest_rank_gains_after_adjustment': records(rank_moves.nlargest(3, 'move'), ['metro_name', 'focus_rank_nominal_wage', 'focus_rank_adjusted_wage']),
            'largest_rank_losses_after_adjustment': records(rank_moves.nsmallest(3, 'move'), ['metro_name', 'focus_rank_nominal_wage', 'focus_rank_adjusted_wage']),
            'national_top5': records(df.nsmallest(5, 'rank_adjusted_wage'), ['metro_name', 'rpp_adjusted_median_wage_usd'])},
        'rq2_rent_share': {
            'focus_lowest5': records(by_share.head(5), ['metro_name', 'median_gross_rent_monthly_usd', 'median_annual_wage_usd', 'annual_rent_pct_median_wage', 'rent_share_low_pct', 'rent_share_high_pct']),
            'focus_highest5': records(by_share.tail(5), ['metro_name', 'median_gross_rent_monthly_usd', 'median_annual_wage_usd', 'annual_rent_pct_median_wage', 'rent_share_low_pct', 'rent_share_high_pct']),
            'focus_count_above_30pct': int(focus['above_30pct_rent_burden'].sum()),
            'all_count_above_30pct': int(df['above_30pct_rent_burden'].sum()),
            'national_highest3': records(df.nlargest(3, 'annual_rent_pct_median_wage'), ['metro_name', 'annual_rent_pct_median_wage']),
            'national_lowest3': records(df.nsmallest(3, 'annual_rent_pct_median_wage'), ['metro_name', 'annual_rent_pct_median_wage'])},
        'rq3_relationships_all_metros': {
            'wage_vs_rent': corr_block(df, 'median_annual_wage_usd', 'median_gross_rent_monthly_usd'),
            'wage_vs_rpp': corr_block(df, 'median_annual_wage_usd', 'rpp_overall_index'),
            'wage_vs_adjusted_wage': corr_block(df, 'median_annual_wage_usd', 'rpp_adjusted_median_wage_usd'),
            'wage_vs_rent_share': corr_block(df, 'median_annual_wage_usd', 'annual_rent_pct_median_wage'),
            'rent_usd_per_month_per_1000_usd_wage': round(ols_slope(df['median_annual_wage_usd'] / 1000, df['median_gross_rent_monthly_usd']), 2),
            'rpp_points_per_1000_usd_wage': round(ols_slope(df['median_annual_wage_usd'] / 1000, df['rpp_overall_index']), 3),
            # Log-log slopes: % change in rent / prices associated with a 1% higher median wage.
            'elasticity_rent_wrt_wage': round(ols_slope(np.log(df['median_annual_wage_usd']), np.log(df['median_gross_rent_monthly_usd'])), 3),
            'elasticity_rpp_wrt_wage': round(ols_slope(np.log(df['median_annual_wage_usd']), np.log(df['rpp_overall_index'])), 3)},
        'rq3_relationships_focus_metros': {
            'wage_vs_rent': corr_block(focus, 'median_annual_wage_usd', 'median_gross_rent_monthly_usd'),
            'wage_vs_rpp': corr_block(focus, 'median_annual_wage_usd', 'rpp_overall_index')},
        'composite_affordability_focus_top5': records(focus.head(5), ['metro_name', 'affordability_score', 'rpp_adjusted_median_wage_usd', 'annual_rent_pct_median_wage']),
        'composite_affordability_focus_bottom5': records(focus.tail(5), ['metro_name', 'affordability_score', 'rpp_adjusted_median_wage_usd', 'annual_rent_pct_median_wage']),
    }
    (out_dir / 'analysis_summary.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    if len(sys.argv) != 4:
        raise SystemExit('Usage: python scripts/analyze.py <merged.csv> <focus_metros.csv> <results_dir>')
    main()

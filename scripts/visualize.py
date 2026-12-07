"""Stage 6 - Create the figures used in the report.

fig1  RQ1: nominal vs cost-of-living-adjusted median wage, 25 largest metros
fig2  RQ2: annual rent as a share of the median wage, 25 largest metros (ACS 90% MOE)
fig3  RQ3: median wage vs median rent and vs overall price level, all 387 metros

Usage:
    python scripts/visualize.py <results_dir> <figures_dir>
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use('Agg')  # file output only; no display needed
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter

# Validated categorical slots (blue, orange) and neutral chart inks.
BLUE, ORANGE = '#257de0', '#f47230'
INK, INK2, GRID, AXIS, MUTED = '#191919', '#666666', '#e7e7e7', '#c2c2c2', '#c9c9c9'

plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 9.5, 'axes.edgecolor': AXIS, 'axes.labelcolor': INK2,
    'xtick.color': INK2, 'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False,
    'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.6, 'axes.axisbelow': True,
    'figure.dpi': 110, 'savefig.dpi': 200, 'savefig.bbox': 'tight', 'legend.frameon': False})

dollars = FuncFormatter(lambda v, _: f'${v / 1000:,.0f}k')


def short(name):
    """'San Francisco-Oakland-Fremont, CA' -> 'San Francisco'."""
    return name.split(',')[0].split('-')[0]


def title(ax, text, sub):
    ax.set_title(text, loc='left', fontsize=12, fontweight='bold', color=INK, pad=22)
    ax.text(0, 1.015, sub, transform=ax.transAxes, fontsize=9, color=INK2, va='bottom')


def fig_adjusted_wage(focus, national_median, out):
    d = focus.sort_values('rpp_adjusted_median_wage_usd')
    y = range(len(d))
    fig, ax = plt.subplots(figsize=(8, 7.6))
    ax.hlines(y, d['median_annual_wage_usd'], d['rpp_adjusted_median_wage_usd'], color=MUTED, lw=2, zorder=1)
    ax.scatter(d['median_annual_wage_usd'], y, s=46, facecolor='white', edgecolor=ORANGE, lw=2, zorder=2,
               label='Median wage (nominal)')
    ax.scatter(d['rpp_adjusted_median_wage_usd'], y, s=52, color=BLUE, edgecolor='white', lw=1, zorder=3,
               label='Adjusted for cost of living (RPP)')
    ax.axvline(national_median, color=INK2, lw=1, ls=(0, (4, 3)))
    ax.text(national_median, len(d) - 0.3, f' median of all 387 metros,\n adjusted (${national_median:,.0f})',
            fontsize=8, color=INK2, va='top')
    ax.set_yticks(list(y), [short(n) for n in d['metro_name']])
    ax.tick_params(axis='y', length=0)
    ax.grid(axis='y', visible=False)
    ax.xaxis.set_major_formatter(dollars)
    ax.set_xlabel('Median annual wage, all occupations (2024 dollars)')
    ax.legend(loc='lower right', fontsize=8.5)
    title(ax, 'Cost-of-living adjustment reshuffles the 25 largest metros',
          'Median wage before (open) and after (filled) dividing by the BEA Regional Price Parity')
    fig.savefig(out)
    plt.close(fig)


def fig_rent_share(focus, out):
    d = focus.sort_values('annual_rent_pct_median_wage')
    y = range(len(d))
    err = [d['annual_rent_pct_median_wage'] - d['rent_share_low_pct'], d['rent_share_high_pct'] - d['annual_rent_pct_median_wage']]
    fig, ax = plt.subplots(figsize=(8, 7.6))
    ax.barh(list(y), d['annual_rent_pct_median_wage'], height=0.62, color=BLUE)
    ax.errorbar(d['annual_rent_pct_median_wage'], list(y), xerr=err, fmt='none', ecolor=INK, elinewidth=1, capsize=2)
    for yi, v, hi in zip(y, d['annual_rent_pct_median_wage'], d['rent_share_high_pct']):
        ax.text(hi + 0.6, yi, f'{v:.1f}%', va='center', fontsize=8, color=INK, zorder=4,
                bbox=dict(facecolor='white', edgecolor='none', pad=0.6))
    ax.axvline(30, color=INK, lw=1, ls=(0, (4, 3)))
    ax.text(30.4, -1.05, '30% rent-burden threshold', fontsize=8, color=INK, va='center')
    ax.set_yticks(list(y), [short(n) for n in d['metro_name']])
    ax.tick_params(axis='y', length=0)
    ax.grid(axis='y', visible=False)
    ax.set_xlim(0, 60)
    ax.set_ylim(-1.6, len(d) - 0.4)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:.0f}%'))
    ax.set_xlabel('12 x median monthly gross rent / median annual wage')
    title(ax, 'Rent would take 29% to 52% of the median wage',
          'Annual rent / metro median wage, 25 largest metros, 2024; whiskers = ACS 90% margin of error')
    fig.savefig(out)
    plt.close(fig)


def fig_relationships(all_metros, summary, out):
    focus_codes = set(summary['focus_codes'])
    is_focus = all_metros['cbsa_code'].isin(focus_codes)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.9))
    panels = [('median_gross_rent_monthly_usd', 'Median gross rent, $ per month', 'wage_vs_rent',
               FuncFormatter(lambda v, _: f'${v:,.0f}')),
              ('rpp_overall_index', 'Regional Price Parity (U.S. = 100)', 'wage_vs_rpp',
               FuncFormatter(lambda v, _: f'{v:.0f}'))]
    labels = {'San Francisco', 'Miami', 'St. Louis', 'Washington', 'Riverside', 'Detroit'}
    for ax, (col, ylabel, key, fmt) in zip(axes, panels):
        x, y = all_metros['median_annual_wage_usd'], all_metros[col]
        ax.scatter(x[~is_focus], y[~is_focus], s=22, color=MUTED, edgecolor='white', lw=0.5, label='Other metros (362)')
        ax.scatter(x[is_focus], y[is_focus], s=40, color=BLUE, edgecolor='white', lw=1, label='25 largest metros')
        slope = (((x - x.mean()) * (y - y.mean())).sum() / ((x - x.mean()) ** 2).sum())
        xs = pd.Series([x.min(), x.max()])
        ax.plot(xs, y.mean() + slope * (xs - x.mean()), color=INK, lw=1.2)
        stats = summary['rq3_relationships_all_metros'][key]
        ax.text(0.03, 0.96, f"Pearson r = {stats['pearson_r']:.2f}\nSpearman ρ = {stats['spearman_rho']:.2f}\nn = {stats['n']}",
                transform=ax.transAxes, va='top', fontsize=8.5, color=INK)
        for _, row in all_metros[is_focus].iterrows():
            nm = short(row['metro_name'])
            if nm in labels:
                ax.annotate(nm, (row['median_annual_wage_usd'], row[col]), xytext=(5, 3),
                            textcoords='offset points', fontsize=8, color=INK)
        ax.xaxis.set_major_formatter(dollars)
        ax.yaxis.set_major_formatter(fmt)
        ax.set_xlabel('Median annual wage, all occupations')
        ax.set_ylabel(ylabel)
    axes[1].legend(loc='lower right', fontsize=8.5)
    fig.suptitle('Rent rises faster than wages across metros; overall prices rise more slowly',
                 x=0.01, ha='left', fontsize=12, fontweight='bold', color=INK)
    fig.text(0.01, 0.905, 'All 387 metros with data from all three sources, 2024; line = least-squares fit',
             fontsize=9, color=INK2)
    fig.tight_layout(rect=(0, 0, 1, 0.91))
    fig.savefig(out)
    plt.close(fig)


def main():
    results, figures = map(Path, sys.argv[1:3])
    figures.mkdir(parents=True, exist_ok=True)
    focus = pd.read_csv(results / 'focus_metros_2024.csv', dtype={'cbsa_code': str})
    all_metros = pd.read_csv(results / 'all_metros_ranked_2024.csv', dtype={'cbsa_code': str})
    summary = json.loads((results / 'analysis_summary.json').read_text(encoding='utf-8'))
    summary['focus_codes'] = focus['cbsa_code'].tolist()
    fig_adjusted_wage(focus, summary['national_medians_all_metros']['rpp_adjusted_median_wage_usd'],
                      figures / 'fig1_adjusted_wage_top25.png')
    fig_rent_share(focus, figures / 'fig2_rent_share_top25.png')
    fig_relationships(all_metros, summary, figures / 'fig3_wage_rent_price_relationships.png')
    print('Wrote', sorted(p.name for p in figures.glob('*.png')))


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('Usage: python scripts/visualize.py <results_dir> <figures_dir>')
    main()

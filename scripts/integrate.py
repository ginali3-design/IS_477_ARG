"""Stage 3 - Integrate the three cleaned sources on the 5-digit CBSA code.

Performs an inner join (rent x wages x RPP) on cbsa_code, so each output row is
one metropolitan area with a value from every source. CBSAs that are not in all
three sources are written to an exclusion file with the reason, rather than
being imputed. Derived affordability measures are added to each joined row.

Usage:
    python scripts/integrate.py <clean_dir> <merged.csv> <unmatched.csv> <integration_summary.json>
Standard library only.
"""
import csv
import json
import sys
import unicodedata
from pathlib import Path

PUERTO_RICO_REASON = ('Puerto Rico metro: BEA Regional Price Parities cover the 50 states and DC only, '
                      'so PlainCost has no RPP value')


def read(path):
    with open(path, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def save(path, rows, headers):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=headers)
        w.writeheader()
        w.writerows(rows)


def name_key(name):
    """Accent- and case-insensitive key used to confirm that a CBSA code names the same place."""
    folded = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode()
    return ' '.join(folded.lower().split())


def main():
    clean_dir, merged_path, unmatched_path, summary_path = map(Path, sys.argv[1:5])
    source = {'rent': read(clean_dir / 'rent_2024_clean.csv'),
              'wages': read(clean_dir / 'wages_2024_clean.csv'),
              'rpp': read(clean_dir / 'cost_of_living_2024_clean.csv')}
    indexed = {k: {r['cbsa_code']: r for r in rows} for k, rows in source.items()}
    sets = {k: set(d) for k, d in indexed.items()}
    common = set.intersection(*sets.values())
    union = set.union(*sets.values())

    rows, name_mismatches = [], []
    for code in sorted(common):
        rent, wage, rpp = indexed['rent'][code], indexed['wages'][code], indexed['rpp'][code]
        names = (rent['metro_name_acs'], wage['metro_name_bls'], rpp['metro_name_plaincost'])
        if len({name_key(n) for n in names}) > 1:
            name_mismatches.append({'cbsa_code': code, 'acs': names[0], 'bls': names[1], 'plaincost': names[2]})
        monthly = float(rent['median_gross_rent_monthly_usd'])
        annual = float(wage['median_annual_wage_usd'])
        index = float(rpp['rpp_overall_index'])
        rows.append({'cbsa_code': code,
                     'metro_name': rent['metro_name_acs'],
                     'median_annual_wage_usd': int(annual),
                     'median_gross_rent_monthly_usd': int(monthly),
                     'rent_moe_usd': rent['rent_moe_usd'],
                     'rpp_overall_index': index,
                     'rpp_rents_index': rpp['rpp_rents_index'],
                     # Annual rent as a share of the metro median wage (%).
                     'annual_rent_pct_median_wage': round(12 * monthly / annual * 100, 2),
                     # Wage expressed in national-average dollars. RPP already includes housing,
                     # so rent is NOT subtracted again (avoids double counting).
                     'rpp_adjusted_median_wage_usd': round(annual / (index / 100), 2),
                     'year': 2024})
    save(merged_path, rows, list(rows[0]))

    # Record every CBSA that could not be joined, with the reason.
    names = {**{c: r['metro_name_plaincost'] for c, r in indexed['rpp'].items()},
             **{c: r['metro_name_bls'] for c, r in indexed['wages'].items()},
             **{c: r['metro_name_acs'] for c, r in indexed['rent'].items()}}
    excluded = []
    for code in sorted(union - common):
        name = names[code]
        reason = PUERTO_RICO_REASON if name.endswith(', PR') else 'Missing from at least one source'
        excluded.append({'cbsa_code': code, 'metro_name': name, 'in_rent': int(code in sets['rent']),
                         'in_wages': int(code in sets['wages']), 'in_rpp': int(code in sets['rpp']),
                         'reason': reason})
    save(unmatched_path, excluded, ['cbsa_code', 'metro_name', 'in_rent', 'in_wages', 'in_rpp', 'reason'])

    summary = {'join_key': 'cbsa_code (5-digit OMB Core Based Statistical Area code)',
               'join_type': 'inner join of rent x wages x rpp',
               'records_per_source': {k: len(v) for k, v in source.items()},
               'union_cbsa_count': len(union), 'matched_cbsa_count': len(common),
               'match_rate_pct_of_union': round(100 * len(common) / len(union), 1),
               'unmatched_cbsa_count': len(excluded),
               'missing_by_source': {k: len(union - sets[k]) for k in sets},
               'name_disagreements_after_accent_folding': name_mismatches}
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in summary.items() if k != 'name_disagreements_after_accent_folding'}, indent=2))
    print('name disagreements:', len(name_mismatches))


if __name__ == '__main__':
    if len(sys.argv) != 5:
        raise SystemExit('Usage: python scripts/integrate.py <clean_dir> <merged.csv> <unmatched.csv> <integration_summary.json>')
    main()

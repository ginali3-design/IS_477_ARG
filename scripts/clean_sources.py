"""Stage 2 - Clean the 2024 ACS B25064, BLS OEWS and PlainCost (BEA RPP) files.

Each cleaner keeps only metropolitan statistical areas (5-digit CBSA codes),
drops metadata rows and suppressed/invalid values, standardises metro names,
keeps only the columns the analysis needs, and writes one tidy CSV per source.
Every dropped row and every transformation is counted in a cleaning log so the
quality report can trace each operation back to the issue it addresses.

Usage:
    python scripts/clean_sources.py <acs.zip> <bls.zip> <plaincost.csv> <clean_dir> <cleaning_log.json>
Standard library only; no machine-specific paths.
"""
import csv
import io
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from pathlib import Path

# Values the three agencies use for suppressed, top-coded or unavailable estimates.
MISSING_TOKENS = ('', '-', '*', '**', '***', 'N', '(X)', 'null', '#')
# Suffixes and footnote markers that are not part of the official CBSA title.
NAME_SUFFIXES = (' Metropolitan Statistical Area', ' Metro Area')


def write_rows(path, columns, rows):
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=columns)
        w.writeheader()
        w.writerows(rows)


def number(s):
    try:
        s = str(s).replace(',', '').strip()
        if s in MISSING_TOKENS:
            return None
        return float(s)
    except (ValueError, TypeError):
        return None


def normalize_name(name, changes):
    """Trim whitespace, drop a trailing footnote marker (' *') and title suffixes."""
    cleaned = ' '.join(str(name).split())
    if cleaned.endswith(' *'):
        cleaned = cleaned[:-2].rstrip()
        changes['footnote_marker_removed'] += 1
    for suffix in NAME_SUFFIXES:
        if cleaned.endswith(suffix):
            cleaned = cleaned[:-len(suffix)]
            changes[f'suffix_removed:{suffix.strip()}'] += 1
    return cleaned


def clean_acs(path, out):
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.endswith('-Data.csv'))
        records = list(csv.DictReader(io.TextIOWrapper(z.open(name), encoding='utf-8-sig')))
    results, skipped, changes = [], Counter(), Counter()
    for row in records:
        geoid = (row.get('GEO_ID') or '').strip()
        match = re.fullmatch(r'310M700US(\d{5})', geoid)
        if not match:
            skipped['column_label_or_non_metro_row'] += 1
            continue
        val = number(row.get('B25064_001E'))
        if val is None or val <= 0:
            skipped['suppressed_or_invalid_rent'] += 1
            continue
        moe = number(row.get('B25064_001M'))
        results.append({'cbsa_code': match.group(1),
                        'metro_name_acs': normalize_name(row['NAME'], changes),
                        'median_gross_rent_monthly_usd': int(val),
                        'rent_moe_usd': int(moe) if moe is not None else '',
                        'year': 2024, 'source': 'Census ACS 2024 1-year B25064'})
    results.sort(key=lambda x: x['cbsa_code'])
    write_rows(out / 'rent_2024_clean.csv', list(results[0]), results)
    return results, {'raw_rows_read': len(records), 'rows_dropped': dict(skipped),
                     'transformations': dict(changes),
                     'columns_kept': list(results[0]), 'raw_columns': list(records[0])}


def extract_bls_rows(z, counts):
    # Read only the occupational total records from the large Excel sheet, using
    # streamed Office Open XML parsing to avoid loading ~150,000 rows into RAM.
    n = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
    with z.open('xl/sharedStrings.xml') as f:
        strings = [''.join(t.text or '' for t in e.iter(n + 't'))
                   for event, e in ET.iterparse(f, events=('end',)) if e.tag == n + 'si']
    with z.open('xl/worksheets/sheet1.xml') as f:
        for event, e in ET.iterparse(f, events=('end',)):
            if e.tag != n + 'row':
                continue
            if e.attrib.get('r') == '1':
                e.clear()
                continue
            counts['raw_rows_read'] += 1
            cols = {}
            for c in e.findall(n + 'c'):
                col = re.match(r'[A-Z]+', c.attrib['r']).group()
                # A=AREA, B=AREA_TITLE, C=AREA_TYPE, E=NAICS, H=OWN_CODE, I=OCC_CODE, AB=A_MEDIAN
                if col not in ('A', 'B', 'C', 'E', 'H', 'I', 'AB'):
                    continue
                v = c.find(n + 'v')
                value = v.text if v is not None else ''
                if c.attrib.get('t') == 's' and value:
                    value = strings[int(value)]
                cols[col] = value
            # All occupations (00-0000), cross-industry (000000), all ownerships (1235)
            if cols.get('I') == '00-0000' and cols.get('E') == '000000' and cols.get('H') == '1235':
                yield cols
            else:
                counts['detailed_occupation_or_industry_row'] += 1
            e.clear()


def clean_bls(path, out):
    results, skipped, changes, counts = [], Counter(), Counter(), Counter()
    with zipfile.ZipFile(path) as z:
        xlsx = next(p for p in z.namelist() if p.endswith('MSA_M2024_dl.xlsx'))
        # Open inner xlsx ZIP from outer BLS ZIP
        with zipfile.ZipFile(io.BytesIO(z.read(xlsx))) as workbook:
            for row in extract_bls_rows(workbook, counts):
                code = str(row.get('A', '')).zfill(5)
                if not re.fullmatch(r'\d{5}', code):
                    skipped['nonmetropolitan_area_code'] += 1
                    continue
                wage = number(row.get('AB'))
                if wage is None or wage <= 0:
                    skipped['suppressed_or_invalid_wage'] += 1
                    continue
                results.append({'cbsa_code': code,
                                'metro_name_bls': normalize_name(row.get('B', ''), changes),
                                'median_annual_wage_usd': int(wage),
                                'year': 2024, 'source': 'BLS OEWS May 2024 all occupations'})
    skipped['detailed_occupation_or_industry_row'] = counts['detailed_occupation_or_industry_row']
    results.sort(key=lambda x: x['cbsa_code'])
    write_rows(out / 'wages_2024_clean.csv', list(results[0]), results)
    return results, {'raw_rows_read': counts['raw_rows_read'], 'rows_dropped': dict(skipped),
                     'transformations': dict(changes), 'columns_kept': list(results[0]),
                     'raw_columns': 'OEWS MSA_M2024_dl.xlsx (32 columns); A, B, E, H, I, AB read'}


def clean_plaincost(path, out):
    results, skipped, changes = [], Counter(), Counter()
    with open(path, encoding='utf-8-sig', newline='') as f:
        comment_lines = 0
        lines = []
        for line in f:
            if line.startswith('#'):
                comment_lines += 1
            else:
                lines.append(line)
    reader = list(csv.DictReader(lines))
    for row in reader:
        if row.get('geography_type') != 'metro':
            skipped['state_level_row'] += 1
            continue
        if row.get('data_year') != '2024':
            skipped['other_year'] += 1
            continue
        raw_code = str(row.get('geography_id', '')).strip()
        code = raw_code.zfill(5)
        if code != raw_code:
            changes['cbsa_code_zero_padded'] += 1
        if not re.fullmatch(r'\d{5}', code):
            skipped['invalid_cbsa'] += 1
            continue
        rpp = number(row.get('rpp_all'))
        if rpp is None or rpp <= 0:
            skipped['invalid_rpp'] += 1
            continue
        rents = number(row.get('rpp_rents'))
        results.append({'cbsa_code': code,
                        'metro_name_plaincost': normalize_name(row['name'], changes),
                        'rpp_overall_index': round(rpp, 3),
                        'rpp_rents_index': round(rents, 3) if rents is not None else '',
                        'year': 2024, 'source': 'PlainCost / BEA 2024 RPP'})
    results.sort(key=lambda x: x['cbsa_code'])
    write_rows(out / 'cost_of_living_2024_clean.csv', list(results[0]), results)
    return results, {'raw_rows_read': len(reader), 'comment_lines_skipped': comment_lines,
                     'rows_dropped': dict(skipped), 'transformations': dict(changes),
                     'columns_kept': list(results[0]), 'raw_columns': list(reader[0]),
                     'columns_dropped_reason': 'population and median_income are empty for every row; '
                                               'slug and state_abbr duplicate the name; '
                                               'rpp_goods and rpp_services are not used'}


def main():
    acs, bls, plain, out, log_path = map(Path, sys.argv[1:6])
    out.mkdir(parents=True, exist_ok=True)
    log = {}
    for title, fun, path in [('acs_rent', clean_acs, acs), ('bls_wages', clean_bls, bls),
                             ('plaincost_rpp', clean_plaincost, plain)]:
        rows, details = fun(path, out)
        codes = [r['cbsa_code'] for r in rows]
        details.update({'input_file': path.name, 'rows_kept': len(rows),
                        'duplicate_cbsa_after_cleaning': len(codes) - len(set(codes))})
        log[title] = details
        print(title, 'raw rows:', details['raw_rows_read'], 'kept:', len(rows), 'dropped:', details['rows_dropped'])
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(json.dumps(log, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    if len(sys.argv) != 6:
        raise SystemExit('Usage: python scripts/clean_sources.py <acs.zip> <bls.zip> <plaincost.csv> <clean_dir> <cleaning_log.json>')
    main()

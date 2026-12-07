"""Run-all alternative to the Snakefile: calls each stage script in order.

Use this if Snakemake is unavailable:   python run_all.py
It holds no analysis logic; it only invokes the single-purpose scripts in scripts/
with the same arguments the Snakefile uses, and stops at the first failure.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ACS = 'data/raw/ACSDT1Y2024.B25064_2026-11-16T130343.zip'
BLS = 'data/raw/oesm24ma.zip'
PLAINCOST = 'data/raw/plaincost_rpp_2024.csv'
MERGED = 'data/integrated/merged_metros_2024.csv'

STAGES = [
    ['scripts/acquire_data.py', 'data/raw/sources.json', 'data/raw', 'reports/checksum_verification.json'],
    ['scripts/clean_sources.py', ACS, BLS, PLAINCOST, 'data/clean', 'reports/cleaning_log.json'],
    ['scripts/integrate.py', 'data/clean', MERGED, 'reports/unmatched_metro_codes.csv', 'reports/integration_summary.json'],
    ['scripts/assess_quality.py', 'data/clean', MERGED, 'reports/cleaning_log.json', 'reports/integration_summary.json',
     'reports/checksum_verification.json', 'config/focus_metros.csv',
     'reports/data_quality_report.json', 'reports/data_quality_report.md'],
    ['scripts/analyze.py', MERGED, 'config/focus_metros.csv', 'results'],
    ['scripts/visualize.py', 'results', 'figures'],
]

if __name__ == '__main__':
    for stage in STAGES:
        print(f'\n=== {stage[0]} ===', flush=True)
        subprocess.run([sys.executable, *stage], cwd=ROOT, check=True)
    print('\nWorkflow complete.')

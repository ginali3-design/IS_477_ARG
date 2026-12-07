# End-to-end workflow: acquisition -> cleaning -> integration -> quality -> analysis -> figures.
# Run from the repository root:   snakemake --cores 1
# Each rule calls one single-purpose script in scripts/.
import sys

PY = sys.executable  # the interpreter Snakemake runs under (your virtual environment)

RAW = {
    "acs": "data/raw/ACSDT1Y2024.B25064_2026-11-16T130343.zip",
    "bls": "data/raw/oesm24ma.zip",
    "plaincost": "data/raw/plaincost_rpp_2024.csv",
}
CLEAN = ["data/clean/rent_2024_clean.csv", "data/clean/wages_2024_clean.csv",
         "data/clean/cost_of_living_2024_clean.csv"]
MERGED = "data/integrated/merged_metros_2024.csv"
FIGURES = ["figures/fig1_adjusted_wage_top25.png", "figures/fig2_rent_share_top25.png",
           "figures/fig3_wage_rent_price_relationships.png"]


rule all:
    input:
        FIGURES,
        "reports/data_quality_report.json",
        "results/analysis_summary.json"


# Raw files are not declared as outputs: Snakemake deletes a rule's outputs before
# re-running it, and the committed raw files must never be deleted. The checksum
# report is the dependency that guarantees every raw file is present and verified.
rule acquire:
    input:
        manifest="data/raw/sources.json"
    output:
        report="reports/checksum_verification.json"
    shell:
        "{PY} scripts/acquire_data.py {input.manifest} data/raw {output.report}"


rule clean:
    input:
        verified="reports/checksum_verification.json"
    params:
        acs=RAW["acs"], bls=RAW["bls"], plaincost=RAW["plaincost"]
    output:
        CLEAN,
        log="reports/cleaning_log.json"
    shell:
        "{PY} scripts/clean_sources.py {params.acs} {params.bls} {params.plaincost} data/clean {output.log}"


rule integrate:
    input:
        CLEAN
    output:
        merged=MERGED,
        unmatched="reports/unmatched_metro_codes.csv",
        summary="reports/integration_summary.json"
    shell:
        "{PY} scripts/integrate.py data/clean {output.merged} {output.unmatched} {output.summary}"


rule assess_quality:
    input:
        CLEAN,
        merged=MERGED,
        log="reports/cleaning_log.json",
        summary="reports/integration_summary.json",
        checksums="reports/checksum_verification.json",
        focus="config/focus_metros.csv"
    output:
        json="reports/data_quality_report.json",
        md="reports/data_quality_report.md"
    shell:
        "{PY} scripts/assess_quality.py data/clean {input.merged} {input.log} {input.summary} "
        "{input.checksums} {input.focus} {output.json} {output.md}"


rule analyze:
    input:
        merged=MERGED,
        focus="config/focus_metros.csv"
    output:
        "results/all_metros_ranked_2024.csv",
        "results/focus_metros_2024.csv",
        summary="results/analysis_summary.json"
    shell:
        "{PY} scripts/analyze.py {input.merged} {input.focus} results"


rule visualize:
    input:
        "results/all_metros_ranked_2024.csv",
        "results/focus_metros_2024.csv",
        "results/analysis_summary.json"
    output:
        FIGURES
    shell:
        "{PY} scripts/visualize.py results figures"

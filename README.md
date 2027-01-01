# SBA 504 Capital Project Outcomes Benchmark

**Status:** v1.0.4, 31 December 2026 | **DOI (this version):** [10.5281/zenodo.25855692](https://doi.org/10.5281/zenodo.25855692) | **DOI (all versions):** [10.5281/zenodo.25852446](https://doi.org/10.5281/zenodo.25852446) | **Maintainer:** Flavia Abane Ayolka, [ORCID 0009-0002-0001-7550](https://orcid.org/0009-0002-0001-7550) | **License:** code MIT, derived data CC BY 4.0

**In plain terms:** The government backs loans that help small businesses buy buildings and equipment. This project counts how often those loans end in a loss, by industry, loan size and business stage. Advisers can compare a new project with past ones, and auditors can compare a lender with the national record.

**Plain-language website:** https://flavia-abane-ayolka.github.io/sba504-benchmark/

Unfamiliar words are in [docs/GLOSSARY.md](docs/GLOSSARY.md).

## Headline numbers

SBA files as of 30 September 2026. Loans approved from FY2001, excluding retail, grocery wholesale, food manufacturing, food services and refinancing.

| | Rate | Loans |
|---|---|---|
| Charged off within 10 years of funding | 8.7% | 72,972 |
| Same, leaving out approvals from FY2005 to 2008 | 3.8% | 48,164 |
| Same, approved FY2005 to 2008 | 18.3% | 24,808 |
| Same, approved FY2009 to 2012 | 2.6% | 19,081 |
| Paid off early within 10 years (funded after May 2005) | 49.3% | 57,726 |

**Warning for anyone using SBA's 7(a) file:** the recorded loan term may be updated after a loan defaults. The files suggest this but do not prove it. Check the field before using it to select loans. See `term_integrity.csv`, `term_shortcut.csv` and section VI of the report.

**Quote the first two rows together.** Approvals from FY2005 to 2008 make up 71% of the charge-offs, so 8.7% on its own mostly describes one bad period.

## What is here

```
code/          numbered scripts in run order, score_portfolio.py
tests/         tests of the exclusion, duplicate, censoring and payoff rules
data/raw/      checksums; the inflation series; the 1 GB of SBA files is downloaded, not stored
data/processed/  grouped results tables, qa_report.txt
data/local/    a loan-level working file the code builds on your computer; not released
standard/      proposed minimum data standard v0.1
report/        technical report, figures, stats.json
docs/          methodology, codebook, limitations, data quality, provenance log, reference check, contributions
```

For planners: `data/processed/tables/reference_class_lookup_sample.csv` gives group rates by sector, size and approval period, with a strength-of-evidence label and a wider group to use when a cell is too small. It is not a credit score.

## Run it

Python 3.11 or later. The build used about 2 GB of memory in testing and downloads about 1 GB.

```
pip install -r requirements.txt
python tests/test_methods.py
python code/01_fetch.py
python code/02_build.py
python code/03_qa.py
python code/04_figures.py --final
python code/05_report.py --final
python code/06_data_quality.py
```

SBA renames its files every quarter and may remove old ones. If a download fails, follow the note at the top of `code/01_fetch.py`. Newer files will give different numbers.

## Score a portfolio

```
python code/score_portfolio.py my_loans.csv --horizon 5
```

The input needs three columns: `approval_fy`, `amount`, `charged_off` (1 or 0). It prints observed charge-offs against the number expected at national rates.

## Sources

| Source | Vintage | Terms | Accessed |
|---|---|---|---|
| [SBA 7(a) and 504 FOIA files](https://data.sba.gov/dataset/7a-504-foia) | As of 30 September 2026 | U.S. Government Works | 31 December 2026 |
| [GDP price deflator, BEA via FRED](https://fred.stlouisfed.org/series/GDPDEF) | Through Q3 2026 | Public domain, citation requested | 31 December 2026 |

## Limitations

Read [docs/LIMITATIONS.md](docs/LIMITATIONS.md) before citing. The most important: a charge-off is a loan loss, not proof that the project failed, and recent loans look better than they will turn out.

## Citation

Ayolka, F. A. (2026). *SBA 504 Capital Project Outcomes Benchmark* (Version 1.0.4) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25855692

## Author's role and AI use

The author set the research question, data sources, exclusion rule and required outputs, and approves each release. Claude (Anthropic) assisted with the code, analysis, literature search and drafting. See [docs/CONTRIBUTIONS.md](docs/CONTRIBUTIONS.md).

# Data quality and validation report

*Written by `code/06_data_quality.py`. You need this if someone asks how reliable the source files are.*

Source: SBA files as of 2026-09-30. Rows in the excluded industries are dropped before any value is examined.

## 504: 182,547 rows after duplicates and excluded industries are removed

**Columns against SBA's data dictionary**

| File | Columns | In file, not in dictionary | In dictionary, not in file |
|---|---|---|---|
| FOIA_504_FY1991_FY2009_asof_260930.csv | 39 | none | none |
| FOIA_504_FY2010_Present_asof_260930.csv | 39 | none | none |

**Consistency tests**

| Test | Rows | Share |
|---|---|---|
| Dates that cannot be read | 0 | 0.00% |
| Numbers that cannot be read | 0 | 0.00% |
| As-of date differs from the release | 0 | 0.00% |
| Fiscal year does not match approval date | 0 | 0.00% |
| Loan amount zero or negative | 0 | 0.00% |
| Industry code not six digits (blank codes not counted) | 0 | 0.00% |
| Funded before approval | 3 | 0.00% |
| Paid in full before funding | 6 | 0.00% |
| Charged off before funding | 0 | 0.00% |
| Paid in full without a payoff date | 2 | 0.00% |
| Charged off without a charge-off date | 0 | 0.00% |
| Charge-off amount above the approved amount | 624 | 0.34% |
| Event dated after the as-of date | 0 | 0.00% |
| Payoff date equal to the 2005-05-31 placeholder | 14,027 | 7.68% |
| Paid in full or charged off, no funding date | 58 | 0.03% |

**Blank values in fields used or considered**

| Field | Blank |
|---|---|
| NaicsCode | 12.0% |
| BusinessAge | 0.2% |
| BusinessType | 0.3% |
| FirstDisbursementDate | 17.4% |
| TermInMonths | 0.0% |
| ProjectState | 0.0% |
| JobsSupported | 0.0% |

## 7(a): 1,481,649 rows after duplicates and excluded industries are removed

**Columns against SBA's data dictionary**

| File | Columns | In file, not in dictionary | In dictionary, not in file |
|---|---|---|---|
| FOIA_7a_FY1991_FY1999_asof_260930.csv | 42 | none | none |
| FOIA_7a_FY2000_FY2009_asof_260930.csv | 42 | none | none |
| FOIA_7a_FY2010_FY2019_asof_260930.csv | 42 | none | none |
| FOIA_7a_FY2020_Present_asof_260930.csv | 42 | none | none |

**Consistency tests**

| Test | Rows | Share |
|---|---|---|
| Dates that cannot be read | 0 | 0.00% |
| Numbers that cannot be read | 0 | 0.00% |
| As-of date differs from the release | 0 | 0.00% |
| Fiscal year does not match approval date | 0 | 0.00% |
| Loan amount zero or negative | 3 | 0.00% |
| Industry code not six digits (blank codes not counted) | 0 | 0.00% |
| Funded before approval | 810 | 0.05% |
| Paid in full before funding | 492 | 0.03% |
| Charged off before funding | 3 | 0.00% |
| Paid in full without a payoff date | 0 | 0.00% |
| Charged off without a charge-off date | 52 | 0.00% |
| Charge-off amount above the approved amount | 4,286 | 0.29% |
| Event dated after the as-of date | 16 | 0.00% |
| Payoff date equal to the 2005-05-31 placeholder | 84,770 | 5.72% |
| Paid in full or charged off, no funding date | 1,476 | 0.10% |

**Blank values in fields used or considered**

| Field | Blank |
|---|---|
| NaicsCode | 13.8% |
| BusinessAge | 0.1% |
| BusinessType | 0.3% |
| FirstDisbursementDate | 13.5% |
| TermInMonths | 0.0% |
| ProjectState | 0.0% |
| JobsSupported | 0.0% |

## What was done about each problem

- **Placeholder payoff dates.** Payoff timing is used only for loans funded after 31 May 2005. Charge-off rates do not need payoff dates.
- **Blank industry codes.** Dropped, because they cannot be cleared against the exclusion rule. Bounds are in `robustness_10y.csv`.
- **7(a) terms that may change after default.** The 7(a) term field is not used. The pattern suggests updating after default but does not prove it. Evidence is in `term_integrity.csv`.
- **Business stage.** One label covers most loans through FY2017 and is read as an existing business. Stage tables skip FY2009 to 2017.
- **Charge-offs above the approved amount.** Kept as reported. Severity is shown as a median so they carry little weight.
- **Charged off with no date (7(a) only).** Left out of all timed rates.
- **Events before funding.** Too few to matter; the time is set to zero.
- **Release date.** SBA's page says "Last modified April 28, 2026", but its files are labeled as of 30 September 2026 and carry a server date of 30 October 2026. The file labels, the AsOfDate column and the checksums are relied on, not the page date.
- **SIC codes.** The files contain NAICS codes only, so no SIC exclusion was possible or needed. The 1997 NAICS code for grocery wholesale (4224) is excluded alongside 4244.

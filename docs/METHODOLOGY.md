# Research methodology

*The full rules behind every number. You need this if a reviewer asks how something was done. Every rule that a person could change is in `code/config.py`.*

| Step | Rule | Where |
|---|---|---|
| Source | SBA 504 and 7(a) FOIA files as of 30 September 2026 | `01_fetch.py` |
| Duplicates | Rows identical in every column are dropped (69 in the 504 files) | `common.py`, `load` |
| Exclusions | NAICS 44, 45, 4244, 4224 (1997 edition), 311, 722. No SIC codes exist in the files | `config.py`, `RULE2` |
| No industry code | Dropped, because the row cannot be cleared against the exclusions | `load` |
| Main group | Approved FY2001 or later, not under a refinancing method, funded | `HEADLINE_FY`, `REFI` |
| Clock | First disbursement to 30 September 2026 | `load` |
| Rate at h years | Loans funded at least h years ago. Event within h years, divided by those loans | `rate_table` |
| Charge-off | Status CHGOFF with a charge-off date | `STATUS` |
| Paid in full, early payoff | Status PIF, funded after 31 May 2005. Early means more than one month before the term ends | `load` |
| Active loans | Never counted as successes. In rates they count only as "not yet charged off" and "not yet paid" | `rate_table` |
| Curves | Payoff and charge-off compete. Ended loans stay in the risk set until their own cut-off date | `cum_curve` |
| Size | 504 loan in FY2025 dollars. A financing proxy, not project cost | `SIZE_EDGES` |
| Stage | SBA's labels grouped as startup or new, existing, change of ownership, not reported | `STAGE` |
| Industry | Two-digit sector. A three-digit table maps older editions to 2022 | `subsector22` |
| Year adjustment | Observed over expected from approval-year rates, times the overall rate | `02_build.py`, `adjusted` |
| 7(a) comparison | Non-revolving loans under the Preferred Lenders, Certified Lenders and general methods, reweighted to the 504 mix of year, size and sector | `std` |
| 7(a) term | Not used. It may be updated after default, though this is not established | `term_integrity.csv` |
| Small cells | Fewer than 30 loans: withheld. Lookup table: fewer than 100 | `MIN_CELL` |
| Release | Grouped tables only. The loan-level working file stays in `data/local`, which git ignores | `02_build.py`, `.gitignore` |

## Terms kept apart

- **Loan performance:** repaid or written off. Measured here.
- **Borrower distress:** trouble paying debts. Only partly visible.
- **Operational success:** the asset was finished and used. Not measured.
- **Economic return:** the investment earned more than it cost. Not measured.

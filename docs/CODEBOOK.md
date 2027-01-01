# Codebook

*What every column means. You need this if you use the results tables.*

## Results tables (`data/processed/tables/`)

Each rate table has `horizon_years`, `loans` (loans followed at least that long), `events`, `rate_pct`, `ci_low` and `ci_high` (95% Wilson interval) and `note`.

| File | Contents |
|---|---|
| `chargeoff_*`, `early_payoff_*`, `paid_in_full_*` | Rates overall and by sector, size, stage, approval period, approval year, Census division, loan term, approval method, business type, and period combined with sector, size or stage. Payoff rates for FY2001-2004 cover only loans funded late and are not typical |
| `year_adjusted_10y` | Ten-year charge-off rates adjusted for approval year |
| `time_to_outcome` | Quartiles of time to charge-off or payoff, among loans that ended |
| `robustness_10y` | Ten-year rates under other bands, periods, groupings and missing-data rules |
| `competing_risk_check` | Effect of ignoring payoffs as a competing outcome |
| `reference_class_lookup_sample` | Lookup table for planners: rates, interval, evidence label, and `use_instead` when a cell is withheld |
| `chargeoff_by_subsector` | Rates by three-digit industry, older codes mapped to 2022 equivalents |
| `comparison_7a_*` | The same rates for standard 7(a) term loans |
| `comparison_standardized` | 504 and 7(a) rates weighted to the same approval years, sizes and sectors |
| `survival_curves` | Cumulative charge-off and payment in full by quarter-year since funding |
| `cancelled_by_*` | Share of approvals cancelled before funding, FY2001 to 2022 |
| `loss_severity_by_cohort` | Amount written off on charged-off loans |
| `reference_rates` | National rates used by `score_portfolio.py` |
| `sensitivity` | Headline rates under different rules |
| `term_integrity` | Evidence that 7(a) terms may be updated after default |
| `term_shortcut` | Charge-offs among finished loans approved FY1991 to 2014, split at a recorded term of 240 months, in each file |

## Local loan file (not released)

Running `code/02_build.py` writes `data/local/sba504_project_outcomes_v1.0.zip` on your own computer. It lets `code/03_qa.py` recheck the tables. It is not part of this release, and git ignores the folder. Do not share it. It holds no names, but many rows are one of a kind once outcomes and timing are counted, and SBA's own file names borrowers.

"withheld" in a trait column means the combination of traits was rare and was coarsened.

One row per 504 loan, 160,625 rows. Source: SBA 504 FOIA files as of 30 September 2026.

| Column | Meaning |
|---|---|
| `record_id` | Row number after sorting. Carries no link to SBA data. |
| `approval_fy` | Federal fiscal year of approval (1 October to 30 September). |
| `census_division` | Census division of the project state. "Territories" covers everything outside the 50 states and DC. |
| `sector_code` | Two-digit NAICS sector. "other" combines 21, 22, 55 and 92. |
| `sector` | Sector name. |
| `size_class_2025usd` | 504 loan amount in FY2025 dollars, in five bands. |
| `business_stage` | Startup or new; Existing; Change of ownership; Not reported. Comparable only for FY2001 to 2008 and from FY2018. |
| `term_class` | Loan term band. |
| `refinancing` | 1 if approved under a refinancing-only method. |
| `in_headline_cohort` | 1 if approved from FY2001 and not refinancing. |
| `funded` | 1 if money was disbursed. |
| `outcome` | paid in full; charged off; active; cancelled; not yet funded; closed, reason not given. |
| `years_followed` | Whole years from first disbursement to 30 September 2026. |
| `years_to_chargeoff` | Whole years from first disbursement to charge-off. |
| `payoff_timing_known` | 1 if funded after 31 May 2005, so the payoff date is real. |
| `years_to_payoff` | Whole years from first disbursement to payoff. Blank if timing is unknown. |
| `loss_share_band` | Amount charged off as a share of the amount approved. |
| `chargeoff_1y` | Charged off within 1 year(s): 1 yes, 0 no. Blank if not funded or not followed that long. |
| `paid_in_full_1y` | Paid in full within 1 year(s). Blank also if payoff timing is unknown. |
| `early_payoff_1y` | Paid in full before the end of the term, within 1 year(s). Blank also if payoff timing is unknown. |
| `chargeoff_3y` | Charged off within 3 year(s): 1 yes, 0 no. Blank if not funded or not followed that long. |
| `paid_in_full_3y` | Paid in full within 3 year(s). Blank also if payoff timing is unknown. |
| `early_payoff_3y` | Paid in full before the end of the term, within 3 year(s). Blank also if payoff timing is unknown. |
| `chargeoff_5y` | Charged off within 5 year(s): 1 yes, 0 no. Blank if not funded or not followed that long. |
| `paid_in_full_5y` | Paid in full within 5 year(s). Blank also if payoff timing is unknown. |
| `early_payoff_5y` | Paid in full before the end of the term, within 5 year(s). Blank also if payoff timing is unknown. |
| `chargeoff_10y` | Charged off within 10 year(s): 1 yes, 0 no. Blank if not funded or not followed that long. |
| `paid_in_full_10y` | Paid in full within 10 year(s). Blank also if payoff timing is unknown. |
| `early_payoff_10y` | Paid in full before the end of the term, within 10 year(s). Blank also if payoff timing is unknown. |
| `chargeoff_15y` | Charged off within 15 year(s): 1 yes, 0 no. Blank if not funded or not followed that long. |
| `paid_in_full_15y` | Paid in full within 15 year(s). Blank also if payoff timing is unknown. |
| `early_payoff_15y` | Paid in full before the end of the term, within 15 year(s). Blank also if payoff timing is unknown. |

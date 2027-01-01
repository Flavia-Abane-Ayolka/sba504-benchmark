# Limitations

*An honest list of what these numbers cannot tell you. Read it before citing anything.*

1. **Not the whole 504 program.** Retail, grocery wholesale, food manufacturing and food services are removed under the author's conflict rule (48,049 rows).
2. **Rows with no industry code are removed too** (21,922). They cannot be checked against the conflict rule. Nearly all are from FY1991 to 2000. Loans that kept a code in those years may not be typical, so headline results start in FY2001.
3. **A charge-off is a loan loss, not proof the project failed.** A project can fail and its loan still be repaid.
4. **Charge-offs come late.** The median is 5.2 years after funding. Low rates for recent loans partly reflect that delay.
5. **Rates at 3, 5, 10 and 15 years cover different loans.** Do not join them into a curve. Use `survival_curves.csv`.
6. **Payoff dates before June 2005 are placeholders.** Early payoff is measured only for loans funded after 31 May 2005.
7. **Business stage is coarse and has a gap.** Most loans through FY2017 carry one odd label, read here as "existing". Stage tables skip FY2009 to 2017.
8. **Size is the 504 loan, not the whole project.** The lender's share is missing for most early loans. The borrower's share is never reported.
9. **The 7(a) group is not a like-for-like match.** It includes working capital loans that cannot be separated out.
10. **Differences between groups are not causes.**
11. **Industry codes changed over time.** Sectors are broadly stable. The three-digit mapping is the author's own approximation, not the official Census table. Some wholesalers in the 1997 code edition would be classed as retail in later editions, so a few may remain despite the conflict rule.
12. **Active loans are opaque.** SBA does not publish whether they are behind on payments.
13. **The 7(a) term finding is not proven.** The pattern suggests terms may be updated after default. The files show no history, and SBA has not confirmed it.
14. **Loan outcomes are not project outcomes.** Nothing here shows whether a project met its forecast cost, jobs, revenue, NPV or ROI.
15. **The data standard is untested.** No lender or borrower has tried it, and its reporting burden is unknown.

"""Score a loan portfolio against the national 504 base rate.

Input CSV columns: approval_fy, amount (dollars at approval), charged_off (1 or 0 within the horizon).
Include only loans funded at least as many years ago as the horizon (3, 5 or 10).
Usage: python code/score_portfolio.py my_loans.csv --horizon 5
Expected charge-offs = sum of the national rate for each loan's approval year and size class."""
import argparse, numpy as np, pandas as pd
import config as C
from common import deflator
def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("csv"); a.add_argument("--horizon", type=int, default=5, choices=[3, 5, 10]); a = a.parse_args()
    x = pd.read_csv(a.csv); r = pd.read_csv(C.OUT/"tables/reference_rates.csv"); r = r[(r.horizon_years == a.horizon) & r.rate_pct.notna()]
    if x[["approval_fy", "amount", "charged_off"]].isna().any().any() or not x.charged_off.isin([0, 1]).all(): raise SystemExit("Blank values, or charged_off is not 0/1.")
    x["size_class"] = pd.cut(x.amount*x.approval_fy.map(deflator()), C.SIZE_EDGES, right=False, labels=C.SIZE_LABELS).astype(str)
    cell = r[r.size_class != "All sizes"].set_index(["fy", "size_class"]).rate_pct; yr = r[r.size_class == "All sizes"].set_index("fy").rate_pct
    x["p"] = [cell.get((f, s), yr.get(f, np.nan))/100 for f, s in zip(x.approval_fy, x.size_class)]
    skip = int(x.p.isna().sum()); x = x.dropna(subset=["p"])
    if x.empty: raise SystemExit("No loan falls in a year with a published rate at this horizon.")
    O, E, V = int(x.charged_off.sum()), x.p.sum(), (x.p*(1-x.p)).sum()
    print(f"Loans scored: {len(x):,} (skipped, no national rate: {skip})\nCharge-offs observed: {O}\nCharge-offs expected at national rates: {E:.1f}")
    print(f"Observed to expected ratio: {O/E:.2f}" if E else "Expected is zero")
    if E < 5: print("Fewer than 5 expected charge-offs: too few to draw a conclusion.")
    else: print(f"Expected range if the portfolio performed at national rates (approx. 95%): {max(0, E-1.96*V**.5):.0f} to {E+1.96*V**.5:.0f}")
main()

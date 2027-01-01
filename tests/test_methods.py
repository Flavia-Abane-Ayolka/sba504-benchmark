"""Tests on small made-up data. Run: python tests/test_methods.py"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"code"))
import numpy as np, pandas as pd, tempfile
import config as C, common as M
COL = "ApprovalFY GrossApproval FirstDisbursementDate ProcessingMethod TermInMonths NaicsCode NaicsDescription ProjectState BusinessType BusinessAge LoanStatus PaidInFullDate ChargeOffDate GrossChargeOffAmount ApprovalDate ThirdPartyDollars".split()
def row(**k):
    b = dict(ApprovalFY="2006", GrossApproval="400000.0", FirstDisbursementDate="2006-09-30", ProcessingMethod="504 Basic", TermInMonths="240.0", NaicsCode="332710", NaicsDescription="Machine Shops",
             ProjectState="ME", BusinessType="CORPORATION", BusinessAge="Unanswered", LoanStatus="EXEMPT", PaidInFullDate="", ChargeOffDate="", GrossChargeOffAmount="0.0", ApprovalDate="2006-01-02", ThirdPartyDollars="1.0"); b.update(k); return b
def run(rows, **k):
    with tempfile.TemporaryDirectory() as t:
        t = Path(t); (t/"GDPDEF.csv").write_bytes((C.RAW/"GDPDEF.csv").read_bytes()); pd.DataFrame(rows, columns=COL).to_csv(t/"x.csv", index=False)
        old, C.RAW = C.RAW, t
        try: return M.load(["x.csv"], "504", **k)
        finally: C.RAW = old
def test_exclusions():
    codes = ["441110", "454390", "424410", "422410", "311811", "722511", "", "332710", "423840", "312120"]
    d, q = run([row(NaicsCode=c, GrossApproval=f"{i+1}000.0") for i, c in enumerate(codes)])
    assert sorted(d.NaicsCode) == ["312120", "332710", "423840"] and q["rule2_dropped"] == 6 and q["no_industry_code_dropped"] == 1
def test_duplicates():
    r = [row(), row(), row(GrossApproval="5.0")]; assert len(run(r)[0]) == 2 and len(run(r, drop_duplicates=False)[0]) == 3
def test_censoring():
    d, _ = run([row(ApprovalFY="2023", FirstDisbursementDate="2023-09-30"), row(LoanStatus="CHGOFF", ChargeOffDate="2010-09-29", GrossChargeOffAmount="1.0"),
                row(LoanStatus="CANCLD", FirstDisbursementDate="", GrossApproval="7.0"), row(LoanStatus="CHGOFF", ApprovalFY="2023", FirstDisbursementDate="2023-09-30", ChargeOffDate="2025-09-30", GrossApproval="9.0")])
    assert d.co5.isna().tolist() == [True, False, True, True]         # not followed five years, even if already charged off
    assert d.co5[1] == 1 and d.co3[1] == 0 and d.co3[3] == 1 and d.pf5[1] == 0
def test_placeholder_payoff():
    d, _ = run([row(ApprovalFY="2001", FirstDisbursementDate="2001-05-01", LoanStatus="PIF", PaidInFullDate="2005-05-31"), row(LoanStatus="PIF", PaidInFullDate="2010-01-01")])
    assert np.isnan(d.pf5[0]) and d.co5[0] == 0 and d.pf5[1] == 1 and d.ep5[1] == 1
def test_curve_matches_hand_count():
    # ten loans, all followed 20 years: 1 charged off in year 3, 1 in year 6, rest paid in year 4
    r = [row(LoanStatus="CHGOFF", ChargeOffDate="2009-09-01"), row(LoanStatus="CHGOFF", ChargeOffDate="2012-09-01")]+[row(LoanStatus="PIF", PaidInFullDate="2010-06-01", GrossApproval=f"{i}.0") for i in range(8)]
    c = M.cum_curve(run(r)[0]).set_index("years").incidence_pct; assert abs(c[5]-10) < 1e-9 and abs(c[7]-20) < 1e-9
def test_wilson():
    lo, hi = M.wilson(10, 100); assert abs(lo-.0552) < 1e-3 and abs(hi-.1744) < 1e-3
if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f(); print("pass", n)

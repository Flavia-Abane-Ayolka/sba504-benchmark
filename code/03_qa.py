"""Step 3. Independent checks. Writes qa_report.txt and stops with an error if any check fails.
The checks recompute results from the local loan file or the raw files, not from 02_build.py."""
import json, numpy as np, pandas as pd
import config as C
from common import load, cum_curve
st = json.load(open(C.REP/"stats.json")); T = C.OUT/"tables"; out = []; bad = 0
def check(name, ok, detail=""):
    global bad; bad += (not ok); out.append(f"[{'PASS' if ok else 'FAIL'}] {name}{': '+detail if detail else ''}")
P = pd.read_csv(C.LOCAL/"sba504_project_outcomes_v1.0.zip", dtype={"sector_code": str}, low_memory=False)
q = st["qa504"]; q7 = st["qa7a"]
out.append(f"QA REPORT, SBA files as of {C.ASOF}\n\nRow accounting")
for n, x in (("504", q), ("7(a)", q7)):
    out.append(f"  {n}: read {x['rows_read']:,}; exact duplicates {x['exact_duplicates_dropped']:,}; excluded industries {x['rule2_dropped']:,}; no industry code {x['no_industry_code_dropped']:,}; kept {x['kept']:,}")
    check(f"{n} rows add up", x["rows_read"] == x["exact_duplicates_dropped"]+x["rule2_dropped"]+x["no_industry_code_dropped"]+x["kept"])
check("Local loan file row count matches", len(P) == q["kept"], f"{len(P):,}")
check("No excluded sector in the local loan file", not P.sector_code.isin(["44-45", "44", "45"]).any())
raw = pd.concat([pd.read_csv(C.RAW/f, dtype=str, usecols=["ApprovalFY", "GrossApproval", "NaicsCode", "LoanStatus"], encoding_errors="replace") for f in C.F504])
r21 = raw[raw.ApprovalFY == "2021"]
check("FY2021 504 approvals match the Congressional Research Service (R41184: 9,676 loans, over $8.2 billion)",
      len(r21) == 9676 and 8.2e9 < r21.GrossApproval.astype(float).sum() < 8.3e9, f"{len(r21):,} loans, ${r21.GrossApproval.astype(float).sum()/1e9:.2f} billion (all industries, count only)")
d, _ = load(C.F504, "504")
check("No excluded code survives loading", not d.NaicsCode.str.startswith(C.RULE2).any())
check("Every row maps to a named sector", d.sector.isin(C.SECTORS).all(), str(sorted(set(d.sector)-set(C.SECTORS))))
H = P[P.in_headline_cohort == 1]
for h in C.HORIZONS:
    for p, k in (("chargeoff", "chargeoff"), ("early_payoff", "early_payoff"), ("paid_in_full", "paid_in_full")):
        v = H[f"{p}_{h}y"].dropna(); s = st[k][str(h)]
        check(f"{p} at {h} years rebuilt from the local loan file", len(v) == s["loans"] and int(v.sum()) == s["events"], f"{int(v.sum()):,}/{len(v):,} = {v.mean()*100:.2f}%")
hd = d[d.headline]
for a, b in C.COHORTS[:3]:
    g = hd[hd.fy.between(a, b)]; c = cum_curve(g); x = float(c.loc[c.years == 10, "incidence_pct"].iloc[0]); y = g.co10.mean()*100
    check(f"Curve agrees with the simple count at 10 years, FY{a}-{b}", abs(x-y) < 0.05, f"{x:.2f}% vs {y:.2f}%")
check("Charge-off horizons never decrease for a loan", (H[["chargeoff_1y", "chargeoff_3y", "chargeoff_5y", "chargeoff_10y", "chargeoff_15y"]].diff(axis=1).min().min() >= 0))
cells_ok = True
for f in sorted(T.glob("*.csv")):
    t = pd.read_csv(f)
    if "loans" in t and "horizon_years" in t: 
        cells_ok &= not (t.loans.min() < C.MIN_CELL)
    if "rate_pct" in t: 
        cells_ok &= bool(t.rate_pct.dropna().between(0, 100).all())
check(f"No published cell holds fewer than {C.MIN_CELL} loans; all rates lie between 0 and 100", cells_ok)
small = [f.name for f in sorted(T.glob("*.csv")) for c in ("loans", "loans_followed_10y", "approved") if c in (t := pd.read_csv(f)) and t[c].dropna().lt(C.MIN_CELL).any()]
check("Released tables are grouped: every loan count shown is at least %d" % C.MIN_CELL, not small, ", ".join(small))
biggest = max(len(pd.read_csv(f)) for f in T.glob("*.csv")); ids = {"record_id", "BorrName", "BankName", "ProjectCounty"}
check("No loan-level file or borrower field among the released data", not any(set(pd.read_csv(f, nrows=0)) & ids for f in C.OUT.rglob("*.csv")) and not list(C.OUT.rglob("*.zip")), f"largest table has {biggest:,} rows")
words = ("retail", "food serv", "restaurant", "grocery")
named = {str(v) for f in T.glob("*.csv") for t in [pd.read_csv(f, dtype=str)] for c in ("sector_name", "sector") if c in t for v in t[c].dropna().unique()}
subs = {str(v)[:3] for v in pd.read_csv(T/"chargeoff_by_subsector.csv", dtype=str).subsector.dropna()}
check("No released table has a row for an excluded industry", not any(w in n.lower() and "excl." not in n for n in named for w in words) and not any(s.startswith(("44", "45", "311", "722")) for s in subs), f"{len(named)} sectors, {len(subs)} three-digit industries")
L = pd.read_csv(T/"reference_class_lookup_sample.csv")
check("Every withheld lookup row points to a published row", set(L.loc[L.evidence.eq("withheld"), "use_instead"]) <= set(L.loc[L.evidence.ne("withheld"), "lookup_id"]))
sc = pd.read_csv(T/"survival_curves.csv").pivot_table(index=["program", "cohort", "years"], columns="event", values="incidence_pct").dropna()
check("Charged off plus paid in full never exceeds 100%", bool((sc.sum(axis=1) <= 100.01).all()), f"largest total {sc.sum(axis=1).max():.1f}%")
ti = pd.read_csv(T/"term_integrity.csv"); out.append("\nTerm integrity (does the loan term survive a default?)\n"+ti.to_string(index=False))
z = ti.set_index(["program", "outcome"]).whole_year_term_pct
check("504 terms intact after charge-off", abs(z["504", "charged off"]-z["504", "paid in full"]) < 1)
out.append(f"  7(a): {z['7(a) term loans', 'charged off']}% of charged-off loans have a whole-year term vs {z['7(a) term loans', 'paid in full']}% of paid-off loans, so the 7(a) term field is not used.")
bl = {int(k): v for k, v in q["blank_by_fy"].items()}; kp = {int(k): v for k, v in q["kept_by_fy"].items()}
s1 = lambda a, b: sum(bl[y] for y in range(a, b+1))/sum(bl[y]+kp[y] for y in range(a, b+1))*100
out.append(f"\nIndustry code missing, after excluded industries are removed: FY1991-2000 {s1(1991, 2000):.1f}%, FY2001-2026 {s1(2001, 2026):.2f}%")
out.append(f"Placeholder payoff date {C.PAYOFF_FLOOR}: {st['placeholder_504']:,} 504 rows kept in the file\nLocal loan file, seven descriptive traits only (outcome and timing columns not counted, so this is not a privacy guarantee): rows sharing their traits with fewer than {C.MIN_K} rows: {st["rare_before_pct"]}% before coarsening, {st["rare_after_pct"]}% after; unique {st["unique_on_published_traits_pct"]}%")
st["blank_1991_2000"] = round(s1(1991, 2000), 1); st["blank_2001_2026"] = round(s1(2001, 2026), 2); json.dump(st, open(C.REP/"stats.json", "w"), indent=1)
# exact dates and amounts could point to a borrower, so this file is git-ignored and never published
priv = ["PRIVATE: for the author's hand checks only. Do not publish.", "Open the 504 file for FY1991-2009, find each row by ApprovalDate and GrossApproval, and compare.", ""]
for i, r in d[d.headline & d.ok & d.fy.between(2005, 2008)].sample(6, random_state=504).iterrows():
    f = lambda v: "blank" if pd.isna(v) else v
    priv.append(f"ApprovalDate {r.ApprovalDate} | GrossApproval {r.amt:.1f} | NaicsCode {r.NaicsCode} | ProjectState {r.ProjectState}  ->  LoanStatus {r.LoanStatus} | FirstDisbursementDate {f(r.FirstDisbursementDate)} | PaidInFullDate {f(r.PaidInFullDate)} | ChargeOffDate {f(r.ChargeOffDate)}")
(C.ROOT/"private_spot_checks.txt").write_text("\n".join(priv)+"\n")
out.append(f"\n{'ALL CHECKS PASSED' if not bad else str(bad)+' CHECK(S) FAILED'}")
(C.OUT/"qa_report.txt").write_text("\n".join(out)+"\n"); print("\n".join(out)); raise SystemExit(bool(bad))

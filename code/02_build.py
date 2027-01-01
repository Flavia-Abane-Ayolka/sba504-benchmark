"""Step 2. Clean, apply the rules, compute base rates, write the grouped tables and stats, and a loan-level file that stays on this computer."""
import json, numpy as np, pandas as pd
import config as C
from common import load, rate_table, cum_curve, wilson
C.OUT.mkdir(parents=True, exist_ok=True); (C.OUT/"tables").mkdir(exist_ok=True)
T = C.OUT/"tables"
for old in T.glob("*.csv"): old.unlink()          # never leave a table from an earlier rule set
d, q5 = load(C.F504, "504"); s, q7 = load(C.F7A, "7a")
def cohort(fy):
    for a, b in C.COHORTS:
        if a <= fy <= b: return f"FY{a}-{b}"
for x in (d, s): x["cohort"] = x.fy.map(cohort)
d["sector_name"] = d.sector.map(C.SECTORS); s["sector_name"] = s.sector.map(C.SECTORS)
for x in (d, s): x["biz"] = x.BusinessType.fillna("NOT REPORTED").str.capitalize()
d["term_class"] = np.select([d.term <= 120, d.term <= 240], ["10 years or less", "Over 10 to 20 years"], "Over 20 years")
H, S = d[d.headline], s[s.headline]
instage = H.fy.map(lambda y: any(a <= y <= b for a, b in C.STAGE_YEARS))

tab = {}
def save(name, df): df.to_csv(T/f"{name}.csv", index=False); tab[name] = df
for p, lab in [("co", "chargeoff"), ("ep", "early_payoff"), ("pf", "paid_in_full")]:
    save(f"{lab}_overall", rate_table(H, None, p))
    save(f"{lab}_by_sector", rate_table(H, "sector_name", p))
    save(f"{lab}_by_size", rate_table(H, "size_class", p))
    save(f"{lab}_by_stage", rate_table(H[instage & H.stage.ne("Not reported")], "stage", p))
    save(f"{lab}_by_cohort", rate_table(H, "cohort", p))
    save(f"{lab}_by_approval_year", rate_table(H, "fy", p))
    save(f"{lab}_by_cohort_sector", rate_table(H, ["cohort", "sector_name"], p))
    save(f"{lab}_by_cohort_size", rate_table(H, ["cohort", "size_class"], p))
    save(f"{lab}_by_cohort_stage", rate_table(H[instage & H.stage.ne("Not reported")], ["cohort", "stage"], p))
    save(f"{lab}_by_division", rate_table(H, "division", p))
    save(f"{lab}_by_term", rate_table(H, "term_class", p)); save(f"{lab}_by_method", rate_table(H, "ProcessingMethod", p))
    save(f"{lab}_by_business_type", rate_table(H, "biz", p))
save("chargeoff_by_subsector", rate_table(H, "subsector", "co"))

# term integrity: do charged-off loans still carry their original term?
def integrity(x, name):
    x = x[x.fy.ge(2001) & x.ok & x.outcome.isin(["paid in full", "charged off"])]
    g = x.assign(whole=x.term.mod(12).eq(0)*100., long=x.term.ge(240)*100.).groupby("outcome").agg(loans=("term", "size"),
        median_term_months=("term", "median"), whole_year_term_pct=("whole", "mean"), term_240_plus_pct=("long", "mean")).round(1).reset_index()
    g.insert(0, "program", name); return g
ti = pd.concat([integrity(d, "504"), integrity(s[s.RevolverStatus.eq("N")], "7(a) term loans")]); save("term_integrity", ti)
# what the published "20 years or more means real estate" shortcut would show in each file (finished loans, FY1991-2014)
def split(x, name):
    x = x[x.fy.between(1991, 2014) & x.outcome.isin(["paid in full", "charged off"]) & x.term.notna()]
    rows = []
    for lab, g in [("240 months or more", x[x.term >= 240]), ("Under 240 months", x[x.term < 240])]:
        k = int(g.outcome.eq("charged off").sum()); lo, hi = wilson(k, len(g))
        rows.append([name, lab, len(g), k, *(round(v*100, 2) for v in (k/len(g), lo, hi))])
    return pd.DataFrame(rows, columns=["program", "recorded_term", "loans", "events", "rate_pct", "ci_low", "ci_high"])
ts = pd.concat([split(s, "7(a)"), split(d, "504")]); save("term_shortcut", ts)

# 7(a) comparison: standard term loans
save("comparison_7a_overall", rate_table(S, None, "co"))
save("comparison_7a_by_cohort", rate_table(S, "cohort", "co"))
save("comparison_7a_by_cohort_size", rate_table(S, ["cohort", "size_class"], "co"))
save("comparison_7a_by_sector", rate_table(S, "sector_name", "co"))
save("comparison_7a_by_size", rate_table(S, "size_class", "co")); save("comparison_7a_by_stage", rate_table(S[S.stage.ne("Not reported")], "stage", "co"))
save("comparison_7a_paid_in_full_by_cohort", rate_table(S, "cohort", "pf"))

# standardized gap: 504 rate minus 7(a) rate, both weighted to the 504 mix of approval year and size
def std(h, H=H, S=S, cohort="All"):
    keys = ["fy", "size_class", "sector"]
    a = H.dropna(subset=[f"co{h}"]).groupby(keys)[f"co{h}"].agg(["mean", "size"])
    b = S.dropna(subset=[f"co{h}"]).groupby(keys)[f"co{h}"].agg(["mean", "size"])
    m = a.join(b, how="inner", lsuffix="_5", rsuffix="_7"); w = m.size_5/m.size_5.sum()
    return dict(cohort=cohort, horizon=h, p504=float((w*m.mean_5).sum()*100), p7a=float((w*m.mean_7).sum()*100),
                share_504_matched=float(m.size_5.sum()/a["size"].sum()*100))
std_rows = [std(h) for h in (5, 10, 15)]
for co, h in [("FY2001-2004", 10), ("FY2005-2008", 10), ("FY2009-2012", 10), ("FY2013-2016", 5), ("FY2017-2020", 5)]:
    std_rows.append(std(h, H[H.cohort.eq(co)], S[S.cohort.eq(co)], co)); save("comparison_standardized", pd.DataFrame(std_rows).round(2))

# survival curves
cv = []
for prog, x in [("504", H), ("7(a) standard term loans", S)]:
    for co, g in x.groupby("cohort"):
        for ev, nm in [("t_co", "charged off"), ("t_pif", "paid in full")]:
            if ev == "t_pif" and co == "FY2001-2004": continue            # too few loans with a real payoff date
            c = cum_curve(g, ev); c.insert(0, "event", nm); c.insert(0, "cohort", co); c.insert(0, "program", prog); cv.append(c)
curves = pd.concat(cv).round(3); save("survival_curves", curves)

# cancelled before funding, among approvals old enough to have been decided
C0 = H[H.fy.between(2001, 2022)]
def cancel(by):
    g = C0.assign(c=C0.outcome.eq("cancelled")).groupby(by, observed=True).c.agg(["size", "sum"]).reset_index()
    ci = np.array([wilson(k, n) for k, n in zip(g["sum"], g["size"])])*100
    g["rate_pct"], g["ci_low"], g["ci_high"] = (g["sum"]/g["size"]*100).round(2), ci[:, 0].round(2), ci[:, 1].round(2)
    g = g.rename(columns={"size": "approved", "sum": "cancelled"}); return g[g.approved >= C.MIN_CELL]
for b, n in [("sector_name", "sector"), ("size_class", "size"), ("cohort", "cohort")]: save(f"cancelled_by_{n}", cancel(b))

# loss given charge-off
L = H[H.outcome.eq("charged off")].copy(); L["ratio"] = L.co_amt/L.amt
sev = L.groupby("cohort").agg(charged_off=("ratio", "size"), median_loss_share=("ratio", "median"),
      charged_off_dollars=("co_amt", "sum"), approved_dollars_of_charged_off=("amt", "sum")).reset_index()
save("loss_severity_by_cohort", sev[sev.charged_off >= C.MIN_CELL].round(3))

# sensitivity
ap = pd.Timestamp(C.ASOF); G = d[d.fy.ge(2001) & d.ok]
def r(x, h): v = x[f"co{h}"].dropna(); return round(float(v.mean()*100), 2), int(len(v))
ta = (H.cod-H.appr).dt.days/365.25; fa = (ap-H.appr).dt.days/365.25
def alt(h):
    m = H.ok & (fa >= h); return round(float((ta[m] <= h).mean()*100), 2), int(m.sum())
E = d[d.fy.lt(2001) & ~d.refi]
sens = []
for h in (5, 10, 15):
    sens += [["Headline", h, *r(H, h)], ["Clock starts at approval, not first disbursement", h, *alt(h)],
             ["Refinancing loans added back", h, *r(d[d.fy.ge(2001)], h)],
             ["FY1991-2000 loans with an industry code (partial coverage)", h, *r(E, h)]]
    v = H.dropna(subset=[f"co{h}"]); sens.append(["Weighted by loan dollars", h, round(float((v[f"co{h}"]*v.amt25).sum()/v.amt25.sum()*100), 2), len(v)])
save("sensitivity", pd.DataFrame(sens, columns=["variant", "horizon_years", "rate_pct", "loans"]))

# year-adjusted rates: observed charge-offs over the number expected from each loan's approval year
def adjusted(key, h=10):
    v = H.dropna(subset=[f"co{h}"]); base = v[f"co{h}"].mean()*100; e = v.groupby("fy")[f"co{h}"].transform("mean")
    g = v.assign(e=e).groupby(key).agg(loans=(f"co{h}", "size"), observed=(f"co{h}", "sum"), expected=("e", "sum")).reset_index(); g = g[g.loans >= C.MIN_CELL]
    g["raw_rate_pct"] = g.observed/g.loans*100; g["ratio"] = g.observed/g.expected; w = 1.96/np.sqrt(g.observed.clip(lower=1))
    g["ratio_low"], g["ratio_high"] = g.ratio*np.exp(-w), g.ratio*np.exp(w); g["adjusted_rate_pct"] = g.ratio*base
    g.insert(0, "dimension", key); return g.rename(columns={key: "group"}).round(2)
adj = pd.concat([adjusted(k) for k in ("sector_name", "size_class", "term_class")]); save("year_adjusted_10y", adj)

# time from funding to the end of the loan, among loans that ended (recent cohorts show only the fast ones)
tt = []
for prog, x in [("504", H), ("7(a) standard term loans", S)]:
    for co, g in x[x.ok].groupby("cohort"):
        for col, nm in [("t_co", "charged off"), ("t_pif", "paid in full")]:
            v = g[col].dropna()
            if len(v) >= C.MIN_CELL and not (col == "t_pif" and co == "FY2001-2004"): tt.append([prog, co, nm, len(v), *v.quantile([.25, .5, .75]).round(2)])
save("time_to_outcome", pd.DataFrame(tt, columns=["program", "cohort", "outcome", "loans", "p25_years", "median_years", "p75_years"]))

# robustness: other bands, periods, groupings and missing-data rules, ten-year charge-off
rb = []; V = H.dropna(subset=["co10"]).copy()
def add(test, key, x=None):
    x = V if x is None else x
    for g, v in x.groupby(key, observed=True):
        k, n = int(v.co10.sum()), len(v)
        if n >= C.MIN_CELL: lo, hi = wilson(k, n); rb.append([test, str(g), n, k, round(k/n*100, 2), round(lo*100, 2), round(hi*100, 2)])
V["q"] = pd.qcut(V.amt25, 5, labels=["1 smallest", "2", "3", "4", "5 largest"]); add("Size: fifths of the loan amount", "q")
V["nom"] = pd.cut(V.amt, C.SIZE_EDGES, right=False, labels=C.SIZE_LABELS); add("Size: dollars at approval, no inflation adjustment", "nom")
fi = V[(V.fy >= 2003) & (V.third > 0)].copy(); fi["fin"] = pd.qcut((fi.amt+fi.third)*fi.amt25/fi.amt, 5, labels=["1 smallest", "2", "3", "4", "5 largest"]); add("Size: fifths of 504 loan plus lender loan, FY2003 on", "fin", fi)
V["alt"] = V.fy.map(lambda y: next((f"FY{a}-{b}" for a, b in C.ALT_COHORTS if a <= y <= b), None)); add("Periods: alternative cohorts", "alt")
V["grp"] = V.sector.map(C.ALT_SECTOR).fillna("Business and other services"); add("Industry: five broad groups", "grp")
add("Leaving out lodging", "one", V[V.sector != "72"].assign(one="All other sectors")); add("Leaving out FY2005 to 2008", "one", V[~V.fy.between(2005, 2008)].assign(one="All other years"))
add("Stage: unreported kept as its own group, FY2001 to 2008", "stage", V[V.fy <= 2008])
dd, _ = load(C.F504, "504", drop_duplicates=False); add("Exact duplicate rows kept", "one", dd[dd.headline & dd.co10.notna()].assign(one="All"))
k, n = int(V.co10.sum()), len(V); m = sum(v for y, v in q5["blank_by_fy"].items() if 2001 <= y <= 2016)
rb.append(["Missing industry codes: if none of them had been charged off", "All", n+m, k, round(k/(n+m)*100, 2), None, None])
rb.append(["Missing industry codes: if every one had been charged off", "All", n+m, k+m, round((k+m)/(n+m)*100, 2), None, None])
save("robustness_10y", pd.DataFrame(rb, columns=["check", "group", "loans", "events", "rate_pct", "ci_low", "ci_high"]))

# why competing outcomes matter: treating payoffs as if those loans might still fail overstates risk
def naive(x, h):
    x = x[x.ok & x.pif_known]; t = np.where(x.t_co.notna(), x.t_co, np.where(x.t_pif.notna(), x.t_pif, x.follow)); e = x.t_co.notna().to_numpy()
    o = np.sort(t); u, c = np.unique(t[e & (t <= h)], return_counts=True); return float((1-np.prod(1-c/(len(o)-np.searchsorted(o, u, "left"))))*100)
cmp_rows = []
for co in ("FY2005-2008", "FY2009-2012"):
    x = H[H.cohort.eq(co) & H.pif_known]; c = cum_curve(x); cmp_rows.append([co, 10, round(float(c[c.years == 10].incidence_pct.iloc[0]), 2), round(naive(x, 10), 2)])
cr = pd.DataFrame(cmp_rows, columns=["cohort", "years", "competing_outcomes_pct", "payoffs_treated_as_censored_pct"]); save("competing_risk_check", cr)

# sample lookup table for a capital allocation toolkit
LK = H[~H.sector.isin(C.SMALL_SECTORS)].copy(); LK["size3"] = LK.size_class.map(C.LOOKUP_SIZES)
REG = {"All years": LK.fy.between(2001, 2016), "Stress: approved FY2005-2008": LK.fy.between(2005, 2008), "Other: FY2001-2004 and FY2009-2016": LK.fy.between(2001, 2016) & ~LK.fy.between(2005, 2008)}
lk = []
for rn, mask in REG.items():
    x = LK[mask]
    for se in ["All sectors"]+sorted(x.sector_name.unique()):
        for sz in ["All sizes", "Under $500k", "$500k to $2M", "$2M and over"]:
            g = x[(se == "All sectors") | x.sector_name.eq(se)]; g = g[(sz == "All sizes") | g.size3.eq(sz)]; v = g.dropna(subset=["co10"]); n = len(v); k = int(v.co10.sum())
            sv = (g.co_amt/g.amt)[g.outcome.eq("charged off") & g.co10.eq(1)]; five = g.co5.dropna(); ep_ = g.ep10.dropna(); lo, hi = wilson(k, n) if n else (0, 0)
            ev = "withheld" if n < 100 else "strong" if n >= 300 and k >= 30 else "moderate" if k >= 10 else "weak"; hide = ev == "withheld"; rid = "|".join(["504", se, sz, rn.split(":")[0]])
            lk.append([rid, "SBA 504", se, sz, rn, None if hide else n, None if hide else round(five.mean()*100, 1), None if hide else round(k/n*100, 1), None if hide else round(lo*100, 1), None if hide else round(hi*100, 1),
                       None if hide or len(ep_) < 100 else round(ep_.mean()*100, 1), None if hide or len(sv) < C.MIN_CELL else round(sv.median()*100), ev, "|".join(["504", se if (x.sector_name.eq(se) & x.co10.notna()).sum() >= 100 or se == "All sectors" else "All sectors", "All sizes", rn.split(":")[0]]) if hide else ""])
save("reference_class_lookup_sample", pd.DataFrame(lk, columns=["lookup_id", "program", "sector", "size_504_loan_2025usd", "approval_regime", "loans_followed_10y", "chargeoff_5y_pct", "chargeoff_10y_pct",
     "chargeoff_10y_low", "chargeoff_10y_high", "early_payoff_10y_pct", "median_loss_share_pct", "evidence", "use_instead"]))

# local loan file, used by 03_qa.py to recheck the tables. It is written to data/local, which is git-ignored, and is not released
P = pd.DataFrame({"approval_fy": d.fy, "census_division": d.division, "sector_code": d.sector.where(~d.sector.isin(C.SMALL_SECTORS), "other"),
 "sector": d.sector_name.where(~d.sector.isin(C.SMALL_SECTORS), "Small sectors combined (21, 22, 55, 92)"),
 "size_class_2025usd": d.size_class, "business_stage": d.stage,
 "term_class": d.term_class,
 "refinancing": d.refi.astype(int), "in_headline_cohort": d.headline.astype(int), "funded": d.funded.astype(int), "outcome": d.outcome,
 "years_followed": np.floor(d.follow.where(d.ok)).astype("Int64"), "years_to_chargeoff": np.floor(d.t_co).astype("Int64"),
 "payoff_timing_known": (d.pif_known & d.ok).astype(int), "years_to_payoff": np.floor(d.t_pif).astype("Int64")})
P["loss_share_band"] = pd.cut((d.co_amt/d.amt).where(d.outcome.eq("charged off")), [-1, .25, .5, .75, 1, 99], labels=["0 to 25%", "25 to 50%", "50 to 75%", "75 to 100%", "over 100%"]).astype(object)
for h in C.HORIZONS:
    P[f"chargeoff_{h}y"] = d[f"co{h}"].astype("Int64"); P[f"paid_in_full_{h}y"] = d[f"pf{h}"].astype("Int64"); P[f"early_payoff_{h}y"] = d[f"ep{h}"].astype("Int64")
qi = ["approval_fy", "census_division", "sector_code", "size_class_2025usd", "business_stage", "term_class", "refinancing"]
rare = lambda: P.groupby(qi)["funded"].transform("size") < C.MIN_K
r0 = round(float(rare().mean()*100), 2)
for col in ("census_division", "size_class_2025usd", "business_stage", "term_class"): P.loc[rare(), col] = "withheld"
r1 = round(float(rare().mean()*100), 2)
P = P.sort_values(list(P.columns), kind="stable", na_position="last").reset_index(drop=True)
P.insert(0, "record_id", np.arange(1, len(P)+1)); 
# zipped with a fixed timestamp so that every rebuild gives an identical file
import zipfile
zi = zipfile.ZipInfo("sba504_project_outcomes_v1.0.csv", (2026, 12, 31, 0, 0, 0)); zi.compress_type = zipfile.ZIP_DEFLATED
C.LOCAL.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(C.LOCAL/"sba504_project_outcomes_v1.0.zip", "w") as z: z.writestr(zi, P.to_csv(index=False), compresslevel=9)
k = P.groupby(qi).record_id.transform("size")

# reference rates for scoring a portfolio
ref = rate_table(H, ["fy", "size_class"], "co", (3, 5, 10)); allv = rate_table(H, "fy", "co", (3, 5, 10))
allv.insert(1, "size_class", "All sizes"); save("reference_rates", pd.concat([ref, allv]).sort_values(["horizon_years", "fy", "size_class"]))

def pick(name, h, **kw):
    t = tab[name]; t = t[t.horizon_years == h]
    for a, b in kw.items(): t = t[t[a] == b]
    x = t.iloc[0]; return {k: (None if pd.isna(x[k]) else float(x[k])) for k in ("loans", "events", "rate_pct", "ci_low", "ci_high")}
def bygroup(name, key, h):
    t = tab[name]; t = t[(t.horizon_years == h) & t.rate_pct.notna()]
    return {str(x[key]): dict(loans=int(x.loans), events=int(x.events), rate_pct=x.rate_pct, ci_low=x.ci_low, ci_high=x.ci_high, note=x.note) for _, x in t.iterrows()}
st = dict(version=C.VERSION, asof=C.ASOF, base_fy=C.BASE_FY, qa504=q5, qa7a=q7,
 local_rows=len(P), rare_before_pct=r0, rare_after_pct=r1, paid_in_full={h: pick("paid_in_full_overall", h) for h in C.HORIZONS},
 competing=cr.to_dict("records"), blank_2001_2016=m, term_integrity=ti.to_dict("records"), term_shortcut=ts.to_dict("records"),
 unique_on_published_traits_pct=round(float((k == 1).mean()*100), 2),
 chargeoff={h: pick("chargeoff_overall", h) for h in C.HORIZONS}, early_payoff={h: pick("early_payoff_overall", h) for h in C.HORIZONS},
 by={f"{n}_{h}": bygroup(f"{lab}_by_{n2}", key, h) for lab, pre in [("chargeoff", "co"), ("early_payoff", "ep")] for n2, key in
     [("sector", "sector_name"), ("size", "size_class"), ("stage", "stage"), ("cohort", "cohort"), ("approval_year", "fy")] for h in C.HORIZONS for n in [f"{pre}_{n2}"]},
 c7a={h: pick("comparison_7a_overall", h) for h in C.HORIZONS}, c7a_cohort={h: bygroup("comparison_7a_by_cohort", "cohort", h) for h in C.HORIZONS},
 standardized=std_rows, cancelled=dict(approved=len(C0), cancelled=int(C0.outcome.eq("cancelled").sum()), rate_pct=round(float(C0.outcome.eq("cancelled").mean()*100), 2)),
 severity=dict(n=len(L), median=round(float(L.ratio.median()), 3), dollar=round(float(L.co_amt.sum()/L.amt.sum()), 3), over_100=int((L.ratio > 1).sum()), dollars=float(L.co_amt.sum())),
 median_years_0508={o: float(H[H.fy.between(2005, 2008) & H.ok & H.outcome.eq(o)][c].median()) for o, c in (("charged off", "t_co"), ("paid in full", "t_pif"))},
 median_years_to_chargeoff=round(float(L.t_co.median()), 2), sensitivity=tab["sensitivity"].to_dict("records"),
 stage_label_share_504=round(float((d.BusinessAge == "Less than 4 years old but at least 3").loc[d.fy <= 2017].mean()*100), 1),
 placeholder_504=int((d.pif == C.PAYOFF_FLOOR).sum()), placeholder_7a=int((s.pif == C.PAYOFF_FLOOR).sum()), refi=int((d.refi & d.fy.ge(2001)).sum()))
C.REP.mkdir(exist_ok=True); json.dump(st, open(C.REP/"stats.json", "w"), indent=1, default=float)
print(json.dumps({k: st[k] for k in ("chargeoff", "early_payoff", "c7a", "standardized", "cancelled", "severity", "median_years_to_chargeoff", "local_rows", "unique_on_published_traits_pct", "placeholder_504", "placeholder_7a", "term_integrity", "refi", "stage_label_share_504")}, indent=0, default=float))

"""Reading, cleaning and the statistics shared by later steps."""
import numpy as np, pandas as pd
import config as C

def deflator():
    d = pd.read_csv(C.RAW/"GDPDEF.csv"); d.columns = ["date", "v"]; d["date"] = pd.to_datetime(d.date)
    d["fy"] = d.date.dt.year + (d.date.dt.month >= 10)          # fiscal year starts 1 October
    g = d.groupby("fy").v.agg(["mean", "size"]); g = g[g["size"] == 4]["mean"]
    return g[C.BASE_FY]/g

def subsector22(code, fy, desc):
    """Map a recorded 6-digit code of any edition to a 2022-edition 3-digit subsector."""
    p3 = code[:3]
    if code.startswith("23311"): return "237"                     # land subdivision
    m = {"233": "236", "234": "237", "235": "238", "421": "423", "422": "424", "511": "513", "515": "516"}
    if p3 in m: return m[p3]
    if p3 == "513":
        old = code in {"513111", "513112", "513220"} or code.startswith(("5133", "5134", "5139")) \
              or any(w in desc.lower() for w in ("televis", "cable", "radio", "telecom", "paging"))
        if not old: return "513"
        return "517" if code.startswith("5133") or code == "513220" else "516"
    if p3 == "514": return "518" if code.startswith("5142") else "519"
    if p3 == "516" and fy < 2022: return "519"
    if code == "518111": return "517"
    if code == "518112": return "519"
    return p3

def sector(code):
    p = code[:2]
    if p in ("31", "32", "33"): return "31-33"
    if p in ("48", "49"): return "48-49"
    return p

STAGE = {"Startup, Loan Funds will Open Business": "Startup or new",
 "New, Less than 1 Year old": "Startup or new", "New Business or 2 years or less": "Startup or new",
 "Change of Ownership": "Change of ownership"}
def stage(s):
    if pd.isna(s) or s == "Unanswered": return "Not reported"
    # "Less than 4 years old but at least 3" labels most loans to 2017 and is SBA's catch-all
    # for established firms, so it is read as "Existing" and never as a true age.
    return STAGE.get(s, "Existing")

STATUS = {"PIF": "paid in full", "P I F": "paid in full", "CHGOFF": "charged off", "CANCLD": "cancelled",
 "EXEMPT": "active", "NOT FUNDED": "not yet funded", "COMMIT": "not yet funded", "CLOSED": "closed, reason not given"}

def load(files, program, drop_duplicates=True):
    cols = ["GrossApproval", "ApprovalFY", "FirstDisbursementDate", "ProcessingMethod", "TermInMonths",
            "NaicsCode", "NaicsDescription", "ProjectState", "BusinessType", "BusinessAge", "LoanStatus",
            "PaidInFullDate", "ChargeOffDate", "GrossChargeOffAmount", "ApprovalDate"]
    cols += ["ThirdPartyDollars"] if program == "504" else ["RevolverStatus"]
    q = {}; byfile = {}; parts = []; raw = dup = r2 = blank = 0; bl = {}
    for f in files:
        d = pd.read_csv(C.RAW/f, dtype=str, encoding_errors="replace", keep_default_na=False, na_values=[""])
        raw += len(d); k = d.duplicated() if drop_duplicates else pd.Series(False, index=d.index); n0 = len(d); dup += int(k.sum()); d = d[~k]
        m = d.NaicsCode.fillna("").str.startswith(C.RULE2); r2 += int(m.sum()); d = d[~m]
        # rows with no industry code cannot be cleared against the exclusions, so they are dropped too
        b = d.NaicsCode.isna(); blank += int(b.sum())
        fy = d.ApprovalFY.astype(int)
        for y, g in b.groupby(fy): bl[int(y)] = bl.get(int(y), 0) + int(g.sum())
        parts.append(d.loc[~b, cols]); byfile[f] = dict(rows_read=n0, rows_kept=int((~b).sum()))
    d = pd.concat(parts, ignore_index=True)
    d["fy"] = d.ApprovalFY.astype(int)
    q.update(rows_read=raw, exact_duplicates_dropped=dup, rule2_dropped=r2, no_industry_code_dropped=blank,
             kept=len(d), by_file=byfile, blank_by_fy=bl, kept_by_fy={int(k): int(v) for k, v in d.fy.value_counts().sort_index().items()})
    for a, b in [("FirstDisbursementDate", "disb"), ("PaidInFullDate", "pif"), ("ChargeOffDate", "cod"), ("ApprovalDate", "appr")]:
        d[b] = pd.to_datetime(d[a], errors="coerce")
    asof = pd.Timestamp(C.ASOF); D = 365.25
    d["amt"] = d.GrossApproval.astype(float); d["co_amt"] = d.GrossChargeOffAmount.astype(float).fillna(0)
    d["term"] = pd.to_numeric(d.TermInMonths, errors="coerce")
    d["amt25"] = d.amt*d.fy.map(deflator())
    d["size_class"] = pd.cut(d.amt25, C.SIZE_EDGES, right=False, labels=C.SIZE_LABELS).astype(str)
    d["sector"] = d.NaicsCode.map(sector)
    d["subsector"] = [subsector22(c, y, str(n)) for c, y, n in zip(d.NaicsCode, d.fy, d.NaicsDescription)]
    d["stage"] = d.BusinessAge.map(stage)
    d["outcome"] = d.LoanStatus.map(STATUS); assert d.outcome.notna().all()
    d["division"] = d.ProjectState.map(C.STATE_DIV).fillna("Territories")
    d["funded"] = d.disb.notna() & ~d.outcome.isin(["cancelled", "not yet funded"])
    d["follow"] = (asof-d.disb).dt.days/D
    d["t_co"] = ((d.cod-d.disb).dt.days/D).where(d.outcome == "charged off").clip(lower=0)
    d["pif_known"] = (d.disb > C.PAYOFF_FLOOR)            # payoff timing observable from the start
    d["t_pif"] = ((d.pif-d.disb).dt.days/D).where((d.outcome == "paid in full") & d.pif_known).clip(lower=0)
    d["early"] = (d.t_pif < d.term/12 - 1/12)
    ok = d.funded & d.outcome.ne("closed, reason not given") & ~(d.outcome.eq("charged off") & d.cod.isna())
    for h in C.HORIZONS:
        d[f"co{h}"] = (d.t_co <= h).astype(float).where(ok & (d.follow >= h))
        d[f"pf{h}"] = (d.t_pif <= h).astype(float).where(ok & d.pif_known & (d.follow >= h))
        d[f"ep{h}"] = ((d.t_pif <= h) & d.early).astype(float).where(ok & d.pif_known & (d.follow >= h))
    d["ok"] = ok
    if program == "504":
        d["third"] = pd.to_numeric(d.ThirdPartyDollars, errors="coerce").fillna(0)
        d["refi"] = d.ProcessingMethod.isin(C.REFI)
        d["headline"] = d.fy.ge(C.HEADLINE_FY) & ~d.refi
    else:
        # The term field is NOT used to pick 7(a) loans: it may be updated after a loan defaults
        # (see term_integrity in 02_build.py), so a "20 years or more" filter would hide failures.
        d["headline"] = d.fy.ge(C.HEADLINE_FY) & d.RevolverStatus.eq("N") & d.ProcessingMethod.isin(C.STD_7A)
    q["funded"] = int(d.funded.sum()); q["headline_approved"] = int(d.headline.sum())
    q["headline_funded"] = int((d.headline & d.ok).sum())
    q["paid_off_before_funded"] = int((d.pif < d.disb).sum()); q["charged_off_before_funded"] = int((d.cod < d.disb).sum())
    q["funded_status_without_date"] = int((~d.outcome.isin(["cancelled", "not yet funded"]) & d.disb.isna()).sum())
    return d, q

def wilson(k, n, z=1.959964):
    if n == 0: return (np.nan, np.nan)
    p = k/n; den = 1+z*z/n; mid = (p+z*z/(2*n))/den; w = z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return max(0.0, mid-w), min(1.0, mid+w)

def rate_table(d, by, prefix, horizons=C.HORIZONS):
    """Share of loans with the event by each horizon; only loans followed that long count."""
    rows = []
    groups = [("All", d)] if by is None else d.groupby(by, observed=True)
    for key, g in groups:
        for h in horizons:
            v = g[f"{prefix}{h}"].dropna(); n, k = len(v), int(v.sum())
            if n == 0: continue
            sup = n < C.MIN_CELL; lo, hi = wilson(k, n)
            key2 = key if isinstance(key, tuple) else (key,)
            rows.append([*key2, h, n if not sup else np.nan, k if not sup else np.nan, *(np.round([k/n*100, lo*100, hi*100], 2) if not sup else [np.nan]*3),
                         "suppressed (fewer than %d loans)" % C.MIN_CELL if sup else ("few events" if k < C.FEW_EVENTS else "")])
    names = ["group"] if by is None else ([by] if isinstance(by, str) else list(by))
    return pd.DataFrame(rows, columns=[*names, "horizon_years", "loans", "events", "rate_pct", "ci_low", "ci_high", "note"])

def cum_curve(d, event="t_co", grid=np.arange(0, 25.01, 0.25)):
    """Cumulative incidence of charge-off (t_co) or payment in full (t_pif, known payoff dates only). A loan that ended the other way can never have the event, so it stays in the
    risk set until its own cut-off (as-of date minus disbursement). Every loan's cut-off is known,
    so a charge-off curve needs no payoff date (Fine-Gray risk set under administrative censoring)."""
    d = d[d.ok & d.pif_known] if event == "t_pif" else d[d.ok]
    n = len(d); follow = np.sort(d.follow.to_numpy())
    e = d[d[event].notna()]; t_ev, f_ev = e[event].to_numpy(), e.follow.to_numpy(); out = []
    u, c = np.unique(t_ev, return_counts=True)
    # at risk just before s: cut-off not yet reached, minus loans that already charged off
    atr = np.array([n-np.searchsorted(follow, s, "left")-np.count_nonzero((t_ev < s) & (f_ev >= s)) for s in u], float)
    Ss = np.cumprod(1-c/atr); V = np.cumsum(c/(atr*np.maximum(atr-c, 1)))
    mx = np.quantile(d.follow, 0.5)
    for g in grid:
        if g > mx: break                       # stop once half the cohort has run out of follow-up
        j = np.searchsorted(u, g, "right")-1
        s, v = (1.0, 0.0) if j < 0 else (Ss[j], V[j])
        se = s*np.sqrt(v); out.append([g, (1-s)*100, max(0, (1-s-1.96*se)*100), (1-s+1.96*se)*100])
    return pd.DataFrame(out, columns=["years", "incidence_pct", "ci_low", "ci_high"])

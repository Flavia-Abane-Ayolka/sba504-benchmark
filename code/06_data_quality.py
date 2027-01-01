"""Step 6. Checks on the source files. Writes docs/DATA_QUALITY.md and docs/DATA_PROVENANCE_LOG.csv.
Rows in excluded industries are dropped before any value is examined; only their count is reported."""
import csv, hashlib, json, re, pandas as pd, openpyxl
import config as C
st = json.load(open(C.REP/"stats.json")); D = C.ROOT/"docs"; asof = pd.Timestamp(C.ASOF)
wb = openpyxl.load_workbook(C.RAW/C.DICT, data_only=True)
names = {k: {str(r[0]).strip() for r in ws.iter_rows(min_row=2, values_only=True) if r[0]} for k, ws in zip(("7a", "504"), wb.worksheets)}
out = ["# Data quality and validation report", "", "*Written by `code/06_data_quality.py`. You need this if someone asks how reliable the source files are.*", "",
       f"Source: SBA files as of {C.ASOF}. Rows in the excluded industries are dropped before any value is examined.", ""]
log = []; rows = {}
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
for prog, files, q in (("504", C.F504, st["qa504"]), ("7a", C.F7A, st["qa7a"])):
    parts = []; schema = []
    for f in files:
        d = pd.read_csv(C.RAW/f, dtype=str, encoding_errors="replace", keep_default_na=False, na_values=[""]); cols = set(d.columns)
        schema.append((f, len(cols), sorted(cols-names[prog]), sorted(names[prog]-cols)))
        d = d.drop_duplicates(); d = d[~d.NaicsCode.fillna("").str.startswith(C.RULE2)]; parts.append(d)
    d = pd.concat(parts, ignore_index=True); n = len(d); label = "504" if prog == "504" else "7(a)"
    out += [f"## {label}: {n:,} rows after duplicates and excluded industries are removed", "", "**Columns against SBA's data dictionary**", "", "| File | Columns | In file, not in dictionary | In dictionary, not in file |", "|---|---|---|---|"]
    out += [f"| {a} | {b} | {', '.join(c) or 'none'} | {', '.join(e) or 'none'} |" for a, b, c, e in schema]
    dt = {c: pd.to_datetime(d[c], errors="coerce") for c in ("AsOfDate", "ApprovalDate", "FirstDisbursementDate", "PaidInFullDate", "ChargeOffDate")}
    num = {c: pd.to_numeric(d[c], errors="coerce") for c in ("GrossApproval", "GrossChargeOffAmount", "TermInMonths", "ApprovalFY")}
    pif, cof = d.LoanStatus.isin(["PIF", "P I F"]), d.LoanStatus.eq("CHGOFF"); fy = dt["ApprovalDate"].dt.year+(dt["ApprovalDate"].dt.month >= 10)
    tests = [("Dates that cannot be read", sum(int((d[c].notna() & v.isna()).sum()) for c, v in dt.items())), ("Numbers that cannot be read", sum(int((d[c].notna() & v.isna()).sum()) for c, v in num.items())),
      ("As-of date differs from the release", int((dt["AsOfDate"] != asof).sum())), ("Fiscal year does not match approval date", int((fy != num["ApprovalFY"]).sum())),
      ("Loan amount zero or negative", int((num["GrossApproval"] <= 0).sum())), ("Industry code not six digits (blank codes not counted)", int((d.NaicsCode.notna() & ~d.NaicsCode.fillna("").str.fullmatch(r"\d{6}")).sum())),
      ("Funded before approval", int((dt["FirstDisbursementDate"] < dt["ApprovalDate"]).sum())), ("Paid in full before funding", int((dt["PaidInFullDate"] < dt["FirstDisbursementDate"]).sum())),
      ("Charged off before funding", int((dt["ChargeOffDate"] < dt["FirstDisbursementDate"]).sum())), ("Paid in full without a payoff date", int((pif & dt["PaidInFullDate"].isna()).sum())),
      ("Charged off without a charge-off date", int((cof & dt["ChargeOffDate"].isna()).sum())), ("Charge-off amount above the approved amount", int((num["GrossChargeOffAmount"] > num["GrossApproval"]).sum())),
      ("Event dated after the as-of date", int(((dt["PaidInFullDate"] > asof) | (dt["ChargeOffDate"] > asof)).sum())), (f"Payoff date equal to the {C.PAYOFF_FLOOR} placeholder", int((dt["PaidInFullDate"] == C.PAYOFF_FLOOR).sum())),
      ("Paid in full or charged off, no funding date", int(((pif | cof) & dt["FirstDisbursementDate"].isna()).sum()))]
    out += ["", "**Consistency tests**", "", "| Test | Rows | Share |", "|---|---|---|"]+[f"| {a} | {b:,} | {b/n*100:.2f}% |" for a, b in tests]
    miss = [(c, d[c].isna().mean()*100) for c in ("NaicsCode", "BusinessAge", "BusinessType", "FirstDisbursementDate", "TermInMonths", "ProjectState", "JobsSupported")]
    out += ["", "**Blank values in fields used or considered**", "", "| Field | Blank |", "|---|---|"]+[f"| {a} | {b:.1f}% |" for a, b in miss]+[""]
    for f in files:
        b = q["by_file"][f]; cv = C.COVERAGE[f]
        log.append(["U.S. Small Business Administration", "https://data.sba.gov/dataset/7a-504-foia", C.BASE_URL+f, f, cv, C.ASOF, C.RELEASED[f], "2026-12-31", (C.RAW/f).stat().st_size, sha(C.RAW/f), b["rows_read"], b["rows_kept"], "U.S. Government Works (public domain)", "Exact duplicates, excluded industries and rows with no industry code dropped; see docs/METHODOLOGY.md"])
f = C.DICT; log.insert(0, ["U.S. Small Business Administration", "https://data.sba.gov/dataset/7a-504-foia", C.BASE_URL+f, f, C.COVERAGE[f], "", C.RELEASED[f], "2026-12-31", (C.RAW/f).stat().st_size, sha(C.RAW/f), "", "", "U.S. Government Works (public domain)", "Read only, to check column names and meanings"])
f = "GDPDEF.csv"; g = pd.read_csv(C.RAW/f); log.append(["U.S. Bureau of Economic Analysis via Federal Reserve Bank of St. Louis", "https://fred.stlouisfed.org/series/GDPDEF", C.DEFL_URL, f, f"{g.iloc[0, 0]} to {g.iloc[-1, 0]} (quarters)", "", "not recorded", "2026-12-31", (C.RAW/f).stat().st_size, sha(C.RAW/f), len(g), len(g), "Public domain, citation requested", "Averaged by federal fiscal year; base year FY2025"])
with open(D/"DATA_PROVENANCE_LOG.csv", "w", newline="") as h:
    w = csv.writer(h); w.writerow("source_agency landing_page download_url original_filename coverage data_as_of file_date_on_server accessed bytes sha256 rows_original rows_processed license_terms transformations".split()); w.writerows(log)
out += ["## What was done about each problem", "",
 "- **Placeholder payoff dates.** Payoff timing is used only for loans funded after 31 May 2005. Charge-off rates do not need payoff dates.",
 "- **Blank industry codes.** Dropped, because they cannot be cleared against the exclusion rule. Bounds are in `robustness_10y.csv`.",
 "- **7(a) terms that may change after default.** The 7(a) term field is not used. The pattern suggests updating after default but does not prove it. Evidence is in `term_integrity.csv`.",
 "- **Business stage.** One label covers most loans through FY2017 and is read as an existing business. Stage tables skip FY2009 to 2017.",
 "- **Charge-offs above the approved amount.** Kept as reported. Severity is shown as a median so they carry little weight.",
 "- **Charged off with no date (7(a) only).** Left out of all timed rates.",
 "- **Events before funding.** Too few to matter; the time is set to zero.",
 "- **Release date.** SBA's page says \"Last modified April 28, 2026\", but its files are labeled as of 30 September 2026 and carry a server date of 30 October 2026. The file labels, the AsOfDate column and the checksums are relied on, not the page date.",
 "- **SIC codes.** The files contain NAICS codes only, so no SIC exclusion was possible or needed. The 1997 NAICS code for grocery wholesale (4224) is excluded alongside 4244.", ""]
(D/"DATA_QUALITY.md").write_text("\n".join(out)); print("data quality report and provenance log written")

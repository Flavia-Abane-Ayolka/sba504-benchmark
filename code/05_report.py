"""Step 5. Build the P5 technical report (Word). Every number comes from report/stats.json or the tables.
Add --final to remove the draft banner."""
import json, sys, pandas as pd
import paper as TX          # records the same text for the two-column PDF
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import config as C
FINAL = "--final" in sys.argv; st = json.load(open(C.REP/"stats.json")); T = C.OUT/"tables"
A = json.load(open(C.ROOT/"AUTHORS.json"))["authors"][0]; R = lambda n: pd.read_csv(T/f"{n}.csv")
def get(tb, h, col="rate_pct", **k):
    t = R(tb); t = t[t.horizon_years == h]
    for a, b in k.items(): t = t[t[a] == b]
    x = t.iloc[0]; return float(x.events/x.loans*100 if col == "rate_pct" else x[col])      # from the counts, so nothing is rounded twice
p1 = lambda v: f"{v:.1f}%"; p2 = lambda v: f"{v:.2f}%" if v < 1 else f"{v:.1f}%"
co, ep = st["chargeoff"], st["early_payoff"]; S = {(r["cohort"], r["horizon"]): r for r in st["standardized"]}
Q, Q7 = st["qa504"], st["qa7a"]; TI = {(r["program"], r["outcome"]): r for r in st["term_integrity"]}
G, B = "FY2005-2008", "FY2001-2004"

VDOI = "10.5281/zenodo.25855692"          # reserved for this version; change it with every release
STATEMENT = json.load(open(C.ROOT/"AUTHORS.json")).get("author_statement", "")
if FINAL and not STATEMENT: sys.exit("Final build refused: AUTHORS.json holds no author_statement.")
pf = st["paid_in_full"]
for grp in (co, ep, pf):
    for v_ in grp.values(): v_["rate_pct"] = v_["events"]/v_["loans"]*100
ADJ = R("year_adjusted_10y").set_index(["dimension", "group"]); RB = R("robustness_10y"); TT = R("time_to_outcome").set_index(["program", "cohort", "outcome"])
CR = {r["cohort"]: r for r in st["competing"]}; RB["rate_pct"] = RB.events/RB.loans*100; rb = lambda c, g="All": RB[RB.check.str.startswith(c) & RB.group.eq(g)].iloc[0]
D = Document(); s = D.sections[0]; s.page_width, s.page_height = Inches(8.5), Inches(11)
s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Inches(1)
def font(style, size, bold=False, color=None, before=0, after=6):
    x = D.styles[style]; x.font.name = "Calibri"; x.font.size = Pt(size); x.font.bold = bold; x.element.rPr.rFonts.set(qn("w:asciiTheme"), "") if False else None
    rf = x.element.get_or_add_rPr().get_or_add_rFonts()
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"): rf.attrib.pop(qn(a), None)
    rf.set(qn("w:ascii"), "Calibri"); rf.set(qn("w:hAnsi"), "Calibri")
    if color: x.font.color.rgb = RGBColor.from_string(color)
    x.paragraph_format.space_before, x.paragraph_format.space_after = Pt(before), Pt(after)
font("Normal", 11, after=7); D.styles["Normal"].paragraph_format.line_spacing = 1.08
font("Title", 22, True, "1F3A5F", 0, 4); font("Heading 1", 15, True, "1F3A5F", 16, 5); font("Heading 2", 12, True, "1F3A5F", 10, 3); font("Caption", 9.5, False, "444444", 3, 10)
D.styles["Caption"].font.italic = False; font("List Bullet", 11, after=4); font("List Number", 11, after=4)
def P(t, style=None, bold_lead=None):
    TX.para(t, style, bold_lead)
    p = D.add_paragraph(style=style)
    if bold_lead: p.add_run(bold_lead+" ").bold = True
    p.add_run(t); return p
def H1(t): TX.h1(t); D.add_heading(t, 1)
def H2(t): TX.h2(t); D.add_heading(t, 2)
def cell(c, t, bold=False, fill=None, right=False, size=9.5):
    c.text = ""; p = c.paragraphs[0]; p.paragraph_format.space_after = Pt(1); p.paragraph_format.space_before = Pt(1); r = p.add_run(str(t)); r.font.size = Pt(size); r.bold = bold
    if right: p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    if fill: e = OxmlElement("w:shd"); e.set(qn("w:val"), "clear"); e.set(qn("w:color"), "auto"); e.set(qn("w:fill"), fill); c._tc.get_or_add_tcPr().append(e)
def table(head, rows, widths, num=True, size=9.5):
    TX.table(head, rows, widths, num)
    t = D.add_table(rows=1, cols=len(head)); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    for i, h in enumerate(head): cell(t.rows[0].cells[i], h, True, "DCE6F2", num and i > 0, size)
    e = OxmlElement("w:tblHeader"); e.set(qn("w:val"), "true"); t.rows[0]._tr.get_or_add_trPr().append(e)
    for r in rows:
        k = t.add_row(); q = OxmlElement("w:cantSplit"); k._tr.get_or_add_trPr().append(q)
        for i, v in enumerate(r): cell(k.cells[i], v, right=num and i > 0, size=size)
    for r in t.rows:
        for i, w in enumerate(widths): r.cells[i].width = Inches(w)
    for i, w in enumerate(widths): t.columns[i].width = Inches(w)
    for r in t.rows[:-1]:
        for c in r.cells:
            for q in c.paragraphs: q.paragraph_format.keep_with_next = True      # keep the table on one page
    return t
ntab = nfig = 0
def cap_t(t):
    TX.caption(t); global ntab; ntab += 1; p = D.add_paragraph(f"Table {ntab}. {t}", style="Caption"); p.paragraph_format.keep_with_next = True; p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(3)
def fig(name, t, w=6.3):
    TX.figure(name, t); global nfig; nfig += 1; p = D.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(C.REP/f"figures/{name}.png"), width=Inches(w)); D.add_paragraph(f"Figure {nfig}. {t}", style="Caption")
gap = lambda: D.add_paragraph().paragraph_format.__setattr__("space_after", Pt(2))

if not FINAL:
    r = s.header.paragraphs[0].add_run("DRAFT, not yet verified by the author. Do not cite."); r.font.color.rgb = RGBColor(0xB0, 0, 0x20); r.bold = True
fp = s.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
for typ, txt in (("begin", None), (None, "PAGE"), ("end", None)):
    r = fp.add_run(); e = OxmlElement("w:fldChar" if typ else "w:instrText")
    if typ: e.set(qn("w:fldCharType"), typ)
    else: e.text = txt
    r._r.append(e)

D.add_paragraph("A Reference Class for Publicly Supported Capital Projects: Loan Outcomes in the SBA 504 Program, FY1991 to FY2026", style="Title")
P(f"Technical report with a proposed minimum data standard. SBA 504 Capital Project Outcomes Benchmark v{st['version']}")
P(f"{A['name']}, {A['affiliation']}. ORCID {A['orcid']}. {A['email']}")
lod, hea = "Accommodation (excl. food services)", "Health care and social assistance"
coh = lambda c, h=10: get("chargeoff_by_cohort", h, cohort=c); ad = lambda d, g, c="adjusted_rate_pct": float(ADJ.loc[(d, g), c])

calm = float(rb("Leaving out FY2005", "All other years")["rate_pct"]); crisis = get("chargeoff_by_cohort", 10, "events", cohort=G)/co["10"]["events"]*100
H1("Abstract")
P(f"Decisions about capital projects improve when a forecast can be compared with what happened to similar projects. For small businesses in the United States, a targeted search found no such comparison in ready public form. This report builds one from the Small Business Administration's loan files for the 504 program, which finances buildings and equipment. Among {co['10']['loans']:,.0f} loans approved from fiscal year 2001 and followed for ten years, {p1(co['10']['rate_pct'])} were charged off. Approvals from FY2005 to 2008 account for {crisis:.0f}% of those charge-offs; without them the rate is {p1(calm)}. The rate ranged from {p1(coh('FY2013-2016'))} to {p1(coh(G))} across approval periods and from {p1(get('chargeoff_by_sector',10,sector_name=hea))} to {p1(get('chargeoff_by_sector',10,sector_name=lod))} across the larger sectors. Against 7(a) term loans of the same year, size and sector, 504 loans were charged off less often, a descriptive difference and not an effect of the program. Recorded terms in the 7(a) file differ sharply between failed and repaid loans. This suggests, but does not establish, that terms may be updated after default, which could distort comparisons that rely on them. Loan repayment is not project success. The public file does not show whether projects finished, cost what was planned or earned a return, so the report closes with a twelve-field reporting standard for approval and years 1, 3 and 5.")
P("small business finance; capital budgeting; SBA 504; reference class forecasting; capital allocation; post-investment review", None, "Keywords:")

H1("1. Introduction")
P("An owner plans to buy a building with a 504 loan. A lender or adviser reviews the plan. Both can see the plan's own numbers. Neither can easily see how often similar loans have gone wrong. This report asks how loan outcomes for SBA-financed fixed assets vary by industry, size, business stage and approval period, and how those outcomes can inform capital allocation and later review.")
P("It makes four contributions:")
P("A public benchmark of charge-off and repayment for 504 loans, with intervals, sample sizes and code.", "List Bullet")
P("A lookup table that gives a planner the outside view for a proposed project.", "List Bullet")
P("Evidence that terms recorded in the 7(a) file may change after default, which could mislead comparisons between the two programs.", "List Bullet")
P("A reporting standard that would let project results, and not only loan results, be measured.", "List Bullet")
H2("Four things that are not the same")
cap_t("What this report measures and what it does not")
table(["Concept", "Question", "Measured here?"], [
 ["Loan performance", "Was the loan repaid or written off?", "Yes"],
 ["Borrower financial distress", "Did the business struggle to pay its debts?", "Only in part. Missed payments on active loans are not public"],
 ["Operational project success", "Was the asset finished, used and kept in use?", "No"],
 ["Economic return", "Did the investment earn more than it cost?", "No"]], [1.8, 2.6, 2.1], num=False)
gap()
P("A project can fail while its loan is repaid from other income. A sound project can end in a charge-off when a recession or an unrelated debt sinks the business. Table 1 keeps these apart. The rates in this report describe its first row only.")

H1("2. Related work")
P("Reference class forecasting places a planned project within the distribution of outcomes for similar past projects. Flyvbjerg [1] sets out three steps: choose the class, establish its distribution, and compare the project with it. He notes that a class must be broad enough for statistics and narrow enough to be comparable. That trade-off shapes the lookup table here, which moves to a wider class when a narrow one holds too few loans.")
P("Research on SBA loan default has centered on the 7(a) program. Glennon and Nigro [2] found that default risk for medium-maturity 7(a) loans depends on loan age and economic conditions, rising at first, peaking in the second year and then declining. In related work they found that both the timing and the drivers of default differ by loan maturity [3]. Li, Mickel and Taylor [4] released 899,164 SBA-guaranteed loans from 1987 to 2014 for teaching, which made loan-level records easy to reuse. Section 6 returns to one of their variables.")
P("Another line of work asks what the loans achieve. Brown and Earle [5] linked SBA loans to employer records and estimated about three to three and a half additional jobs per million dollars lent in the first three years. Their two estimation methods ranked the 504 and 7(a) programs differently, and the difference was not statistically significant under the preferred one.")
P("This search was targeted and not a systematic review. Within it, no public, regularly reproducible table of 504 outcomes by sector, size, stage and period was found. That is the gap this benchmark addresses.")

H1("3. Program background")
P("The 504 program finances long-lived assets such as land, buildings and machinery, and cannot be used for working capital or inventory [6]. A private lender typically provides at least half of the project cost and holds the first claim. A Certified Development Company (CDC) provides up to 40% through a debenture fully guaranteed by SBA. The borrower contributes at least 10%, and more for new businesses or special-purpose properties [6, 7]. Loan terms are generally 20 or 25 years for real estate and 10 years for equipment [6]. Projects must meet job creation or other policy goals [7].")
P("The 7(a) program guarantees loans made by private lenders for working capital and other general business purposes [8]. That makes it a useful comparison but not an equivalent one. The two programs differ in what they fund, whom they accept, how risk is shared and where the lender stands if the borrower fails.")
P("Oversight bodies have asked for better outcome data. GAO found in 2007 that 7(a) performance measures showed loans made and not what happened to the businesses [9]. In 2014 it found that SBA had not explained how CDCs should calculate jobs created and retained, and it reports that its recommendations have since been implemented [10]. SBA's Inspector General found similar weaknesses elsewhere: job figures for 7(a) and Recovery Act stabilization loans approved in June 2009 were likely overstated by at least 16% [11].")

H1("4. Data and methods")
P(f"SBA publishes loan-level files for both programs and refreshes them each quarter [12]. This report uses the files as of 30 September 2026: {Q['rows_read']:,} rows for 504 and {Q7['rows_read']:,} for 7(a). As a check on completeness, the 504 file holds 9,676 approvals for FY2021, the number reported by the Congressional Research Service [6].")
H2("Who is counted")
P(f"{Q['exact_duplicates_dropped']:,} rows of the 504 files repeat another row in every column and are removed first.", None, "Duplicates.")
P(f"Under the author's research independence rule, loans in retail trade (NAICS 44 and 45), grocery wholesale (4244, and 4224 in the 1997 edition), food manufacturing (311) and food services (722) are then removed: {Q['rule2_dropped']:,} rows from the 504 files. The files carry no SIC codes. Results describe the program without those industries.", None, "Excluded industries.")
P(f"{Q['no_industry_code_dropped']:,} further rows have no industry code. They cannot be cleared against the rule, so they are removed. Almost all are from FY1991 to 2000, where {st['blank_1991_2000']:.0f}% of remaining rows lack a code, against {st['blank_2001_2026']:.1f}% from FY2001. Main results therefore start in FY2001. Coded loans from FY1991 to 2000 are kept outside the main group.", None, "Missing codes.")
assert Q["rows_read"]-Q["exact_duplicates_dropped"]-Q["rule2_dropped"]-Q["no_industry_code_dropped"] == Q["kept"]
P(f"The count is {Q['rows_read']:,} rows read, less {Q['exact_duplicates_dropped']:,} duplicates, {Q['rule2_dropped']:,} in excluded industries and {Q['no_industry_code_dropped']:,} without a code, which leaves {Q['kept']:,}.", None, "Reconciliation.")
P(f"Loans approved under SBA's refinancing methods ({st['refi']:,} approvals from FY2001) are left out of the main group because their main purpose is not a new project. Of {Q['kept']:,} rows kept, {Q['headline_funded']:,} are in the main group and were funded.", None, "Refinancing.")
H2("Outcomes")
P("SBA's own status codes are used: paid in full, charged off, cancelled, not funded, and exempt. Exempt means the loan was funded and is still active, and SBA withholds its payment status. Active loans are never counted as successes.")
P("The clock starts at first disbursement. A rate at five years counts only loans funded at least five years before the file date, so each loan has been followed for the whole period. Rates at different horizons cover different loans and should not be joined into one line.")
P("Early payoff means paid in full before the end of the loan term. SBA's file gives one date, 31 May 2005, for payoffs on or before that day. It is a placeholder, so payoff timing is measured only for loans funded later.")
P("Curves over time treat payment in full and charge-off as competing outcomes [13]. A loan that has been paid off cannot later be charged off. Because every loan's cut-off date is known, loans that ended one way can stay in the calculation until that date, so a charge-off rate needs no payoff date at all.")
H2("Groups and amounts")
P("Total project cost is not in the file. The size of the 504 loan, in fiscal year 2025 dollars using the GDP price deflator [14], stands in for it and is labeled as financing size. Industry codes span six editions; results use two-digit sectors, which are broadly stable. Startups are borrowers SBA labels as startups or as businesses less than one or two years old.")
P(f"SBA labels {st['stage_label_share_504']:.0f}% of the 504 loans kept through FY2017 as \"Less than 4 years old but at least 3\". That cannot be literally true. It is read as an existing business and never as an age. Between FY2009 and FY2017 the file almost stops labeling 504 borrowers as new, so stage results cover FY2001 to 2008 and FY2018 onward.")
P("Intervals are 95% Wilson intervals [15]. Cells with fewer than 30 loans are withheld. Because sectors borrowed at different times, year-adjusted rates are also shown: actual charge-offs divided by the number expected from each loan's approval year, multiplied by the overall rate.")

H1("5. Results")
H2("Overall")
cap_t("504 loans charged off and paid in full, by years since funding")
table(["Within", "Loans", "Charged off", "95% interval", "Loans*", "Paid in full", "Paid early", ], [[f"{h} year"+("s" if h != "1" else ""), f"{co[h]['loans']:,.0f}", p2(co[h]['rate_pct']), f"{co[h]['ci_low']:.2f} to {co[h]['ci_high']:.2f}", f"{pf[h]['loans']:,.0f}", p2(pf[h]['rate_pct']), p2(ep[h]['rate_pct'])] for h in ("1", "3", "5", "10", "15")], [.8, .85, .95, 1.15, .85, .95, .9])
TX.note("* Loans funded after 31 May 2005 only. Each row covers a different set of loans.")
D.add_paragraph("* Loans funded after 31 May 2005 only. Each row covers a different set of loans.", style="Caption")
P(f"Table 2 gives the overall rates. Charge-offs come late. Among loans approved in FY2005 to 2008 that were charged off, the median time from funding was {st['median_years_0508']['charged off']:.1f} years. For loans paid in full it was {st['median_years_0508']['paid in full']:.1f} years. One-year and three-year rates say little about how a project will end.")
H2("Approval period")
P(f"Figures 1 and 2 show how outcomes built up over time. Within ten years, {p1(coh(G))} of loans approved in FY2005 to 2008 were charged off, compared with {p1(coh(B))} for FY2001 to 2004, {p1(coh('FY2009-2012'))} for FY2009 to 2012 and {p1(coh('FY2013-2016'))} for FY2013 to 2016. GAO reported the same peak earlier in these loans' lives, with the highest 18-month default rates for FY2006 to 2008 approvals [10].")
fig("fig1_curves_by_cohort", "Share of 504 loans charged off, by years since first disbursement and approval period. Bands are 95% intervals. Each line stops when half its loans have run out of follow-up. FY2021 to 2026 is omitted because follow-up is short.", 5.7)
fig("fig5_competing_outcomes", "How 504 loans ended, for two approval periods. At each point the three shares add to 100%. Loans funded on or before 31 May 2005 are left out because their payoff dates are not known.", 6.0)
H2("Industry")
P(f"Lodging had the highest ten-year rate, {p1(get('chargeoff_by_sector',10,sector_name=lod))} (Figure 3). Part of that reflects timing. Adjusted for approval year it falls to {p1(ad('sector_name', lod))}, still {ad('sector_name', lod, 'ratio'):.1f} times what its approval years alone would predict. Real estate and rental moves the other way, from {p1(ad('sector_name','Real estate and rental','raw_rate_pct'))} to {p1(ad('sector_name','Real estate and rental'))}. Health care and professional services had about {(1-ad('sector_name', hea, 'ratio'))*100:.0f}% fewer charge-offs than expected.")
fig("fig2_sector", "Share of 504 loans charged off within ten years, by sector, before adjusting for approval year. Loan counts are in brackets. Lines are 95% intervals. Open circles rest on fewer than ten charge-offs.", 5.6)
H2("Financing size and business stage")
z = lambda c, k: get("chargeoff_by_cohort_size", 10, cohort=c, size_class=k); g = lambda c, k: get("chargeoff_by_cohort_stage", 10, cohort=c, stage=k)
P(f"Larger loans were charged off more often (Figure 4). Adjusted for approval year, the ten-year rate was {p1(ad('size_class','$2M and over'))} for loans of $2 million and over and {p1(ad('size_class','Under $250k'))} for loans under $250,000.")
P(f"Loans to startups and new businesses were charged off more often than loans to existing ones: {p1(g(B,'Startup or new'))} against {p1(g(B,'Existing'))} for FY2001 to 2004 approvals, and {p1(g(G,'Startup or new'))} against {p1(g(G,'Existing'))} for FY2005 to 2008. From FY2018 there are too few charge-offs to compare.")
fig("fig3_size_stage", "Share of 504 loans charged off within ten years, by loan size and business stage, for two approval periods. Lines are 95% intervals.", 6.2)
H2("Loan characteristics")
P(f"Equipment-length loans of ten years or less were charged off at {p1(ad('term_class','10 years or less'))} within ten years after adjusting for approval year, against {p1(ad('term_class','Over 10 to 20 years'))} for 20-year loans. Loans over 20 years are too recent for a ten-year rate. Tables by approval method, business type and region are in the data package.")
H2("Cancellations and losses")
cn = st["cancelled"]; sv = st["severity"]
P(f"Of {cn['approved']:,} loans approved in FY2001 to 2022, {p1(cn['rate_pct'])} were cancelled and never funded. A rate per approval and a rate per funded loan are different numbers, and reports should say which they use.")
P(f"When a loan was charged off, the median amount written off was {sv['median']*100:.0f}% of the amount approved ({sv['n']:,} loans). This is a gross figure, and it exceeds the approved amount for {sv['over_100']:,} loans.")

H1("6. Comparison with 7(a) loans")
a, b = TI["7(a) term loans", "charged off"], TI["7(a) term loans", "paid in full"]
P(f"A tempting shortcut is to pick out real estate loans in the 7(a) file by keeping terms of 20 years or more. It can mislead. Among 7(a) term loans, {a['whole_year_term_pct']:.0f}% of charged-off loans have a term in whole years, against {b['whole_year_term_pct']:.0f}% of paid-off loans, and only {a['term_240_plus_pct']:.0f}% of charged-off loans show 20 years or more. One possible explanation is that the term is updated after a loan defaults. The files cannot establish this: they show each loan once, with no history of changes, and SBA's data dictionary does not mention it. The 504 file does not show the pattern.")
X = {(r["program"], r["recorded_term"][:3]): r for r in st["term_shortcut"]}; xr = lambda p, t: X[p, t]["rate_pct"]
P("The shortcut is in published use. Li, Mickel and Taylor [4] class a loan as backed by real estate when its term is 240 months or more, and report default rates of 1.64% for those loans and 21.16% for the rest. They explain the gap by the value of the land. Table 3 applies the same split to SBA's current files, for finished loans approved in FY1991 to 2014, after this report's industry exclusions.")
cap_t("Share of finished loans that were charged off, split by recorded term")
table(["File", "240 months or more", "Under 240 months"], [[f"{p}", *(f"{p1(xr(p, t))} of {X[p, t]['loans']:,}" for t in ("240", "Und"))] for p in ("7(a)", "504")], [1.2, 2.0, 2.0])
gap()
P(f"In the 7(a) file, long-term loans look {xr('7(a)', 'Und')/xr('7(a)', '240'):.1f} times safer. In the 504 file the two groups are almost the same. Real estate loans may well be safer, and the two programs differ, so this does not show how much of the gap is false. It does mean that the 7(a) gap should not be read as the protective effect of real estate alone. If terms are updated after default, a loan that started with a long term and then failed would be counted in the short-term group. Anyone using that dataset or this file should check the term field first.")
P("This report therefore uses no 7(a) term data. The comparison group is standard, non-revolving 7(a) loans, reweighted to match 504 loans on approval year, size class and sector.")
cap_t("Share charged off, 504 loans and matched 7(a) term loans")
table(["Approved", "Within", "504", "Matched 7(a)"], [[k.replace("-", " to ") if k != "All" else "All from FY2001", f"{h} years", p2(r["p504"]), p2(r["p7a"])] for (k, h), r in S.items()], [1.9, 1.1, 1.1, 1.4])
gap()
P("Matched 7(a) loans were charged off more often in every period (Table 4). This is a description and not evidence that one program works better. The 7(a) group includes working capital loans, which the public file does not separate. Lender position, collateral, borrower equity and eligibility also differ, and none of these is adjusted for.")

H1("7. Robustness")
v = {r["variant"].split()[0]: r["rate_pct"] for r in st["sensitivity"] if r["horizon_years"] == 10}
lo_, hi_ = rb("Missing industry codes: if none"), rb("Missing industry codes: if every")
cap_t("Ten-year charge-off rate under other rules")
table(["Rule", "Rate"], [["Main result", p1(co["10"]["rate_pct"])], ["Clock starts at approval", p1(v["Clock"])], ["Refinancing loans added back", p1(v["Refinancing"])], ["Weighted by loan dollars", p1(v["Weighted"])],
 ["Exact duplicate rows kept", p1(rb("Exact")["rate_pct"])], ["Lodging left out", p1(rb("Leaving out lodging", "All other sectors")["rate_pct"])], ["FY2005 to 2008 left out", p1(rb("Leaving out FY2005", "All other years")["rate_pct"])],
 ["Loans with no industry code: none charged off, or all", f"{lo_['rate_pct']:.1f}% to {hi_['rate_pct']:.1f}%"]], [4.2, 1.5])
gap()
P("Most choices move the overall rate by less than one and a half points (Table 5). The approval years do not: leaving out FY2005 to 2008 cuts it by more than half. Any single number for the program is mainly a statement about which years it covers.")
P(f"The size pattern holds when loans are split into fifths, from {p1(rb('Size: fifths of the loan','1 smallest')['rate_pct'])} for the smallest to {p1(rb('Size: fifths of the loan','5 largest')['rate_pct'])} for the largest, and when the lender's loan is added to the 504 loan. It breaks at the top when dollars are not adjusted for inflation, because loans above $2 million at face value were mostly made in later, safer years. That is a reason to use constant dollars.")
P(f"Treating paid-off loans as if they could still fail, a common simplification, would raise the ten-year rate for FY2005 to 2008 approvals from {p1(CR[G]['competing_outcomes_pct'])} to {p1(CR[G]['payoffs_treated_as_censored_pct'])}.")

H1("8. Implications")
P("Use the lookup table as a starting point, then ask what makes this project different. Read the stress-period rate as well as the average. The table gives group rates and must not be used to score or refuse an applicant.", "List Bullet", "For CDCs and small business advisers.")
P("Compare a portfolio with national rates for the same approval years and sizes. Raw rates mostly reveal when a lender was active.", "List Bullet", "For oversight analysts.")
P("Test the 7(a) term field before using it, and treat payoff as a competing outcome.", "List Bullet", "For researchers.")
P("Plan the review when the project is approved. Without a recorded cost, date and expected benefit there is nothing to review against.", "List Bullet", "For post-investment review.")

H1("9. A proposed minimum data standard")
P("Repayment records cannot show whether a project worked. Some of the missing information already exists. SBA guidance has CDCs collect actual job counts at the two-year anniversary of funding and report them [16], yet the public file carries only the estimate from the application, which SBA says it does not review, audit or validate [12].")
P("The standard in Table 6 pairs each promise at approval with a result at years 1, 3 and 5, counted from first disbursement. It is a proposal for discussion. It has not been tested with lenders or borrowers, and the reporting burden is unknown.")
ds = pd.read_csv(C.ROOT/"standard/minimum_data_standard_v0.1.csv").fillna(""); short = {"Record": "Record", "Report": "Report", "If still open": "If open", "": ""}
cap_t("Proposed fields. The last column shows what SBA already publishes")
table(["Field", "Approval", "Year 1", "Year 3", "Year 5", "Public today?"], [[f"{r.number}. {r.field}", *(short[r[c]] for c in ("at_approval", "year_1", "year_3", "year_5")), r.in_sba_public_file] for _, r in ds.iterrows()], [2.75, .75, .7, .7, .7, .9], num=False, size=9)
gap()
P("Three of the twelve are partly public: approved cost by source, expected jobs and repayment status. The other nine are not in the file.")
H2("Reporting results")
P("Four measures follow directly: actual cost against approved cost, delay in months, realized benefit against expected benefit, and whether the asset is still in its approved use. They should be shown separately and not merged into one score, because a project can do well on one and badly on another. Changes to the baseline should be shown beside them.")
P("Results should be grouped, with small cells withheld and no borrower named. The share of projects that did not report should always be published.")

H1("10. Limitations")
for l, t in [("Loan outcomes only.", "Charge-off is not project failure and payoff is not project success."), ("Not the whole program.", "Four industry groups are excluded, including restaurants and retail."),
 ("Recent loans are flattered.", "Charge-offs lag funding by years, so low rates after FY2016 are likely to rise."), ("Early years are partial.", "Most FY1991 to 2000 rows lack an industry code, and those with one may not be typical."),
 ("Financing size is a proxy.", "It leaves out the borrower's contribution and, in the main results, the lender's loan."), ("Stage is coarse and has a gap.", "FY2009 to 2017 cannot be used."),
 ("Industry mapping is approximate.", "Some wholesalers under the 1997 edition were later classed as retail, so a few may remain despite the exclusion."), ("Descriptive only.", "Differences between groups, periods and programs are not causal effects. Intervals reflect chance and not errors in SBA's data."),
 ("Term finding is inferred.", "The pattern in the 7(a) term field is strong, but its cause is not established. SBA has not confirmed that terms are updated after default.")]: P(t, "List Bullet", l)

H1("11. Conclusion")
P(f"About {co['10']['rate_pct']:.0f} in 100 of these 504 loans were charged off within ten years, but the rate falls to {p1(calm)} without the FY2005 to 2008 approvals. The average hides a wide range. The year of approval moved the rate more than industry, size or stage. A planner who uses this reference class should therefore ask two questions: how do similar projects usually fare, and how did they fare in a bad period?")
P("The larger lesson concerns what is not recorded. Public support for capital projects produces a careful record of repayment and almost none of results. Twelve fields, many of them likely already known to the borrower and lender, would begin to change that.")

H1("Data and code availability")
P("The grouped results tables, code, tests, documentation and proposed standard are at https://github.com/Flavia-Abane-Ayolka/sba504-benchmark and are archived on Zenodo [17]. This report matches version "+st["version"]+", https://doi.org/"+VDOI+". All versions are at https://doi.org/10.5281/zenodo.25852446. A plain-language summary is at https://flavia-abane-ayolka.github.io/sba504-benchmark/.")
P("No loan-level records are released with this version. The code downloads SBA's public files and rebuilds every table from them. Code is under the MIT license and derived data under CC BY 4.0.")
H1("Declarations")
P("The work uses public data only. It does not name or assess any borrower, lender or employer, and names in the source file were not analyzed. The author undertook it independently and in a personal capacity.", None, "Independence.")
P("The author set the research question, chose the data sources, defined the exclusion rule and the required outputs, and decided that only grouped results are released. "+(STATEMENT if FINAL else "The author has not yet verified the results or text.")+" Claude, an AI by Anthropic, assisted with the code, analysis, checks of the numbers, source search and drafting; docs/CONTRIBUTIONS.md sets out who did what. Several cited sources were read only as abstracts, extracts or summaries; docs/REFERENCE_CHECK.md lists them.", None, "Author's role and use of AI.")
P("Comments from a review of version 1.0.3 led to corrections in this version.", None, "Acknowledgment.")
H1("References")
for i, t in enumerate(["Flyvbjerg B. From Nobel Prize to project management: getting risks right. Project Management Journal. 2006;37(3):5-15. https://doi.org/10.1177/875697280603700302",
 "Glennon D, Nigro P. Measuring the default risk of small business loans: a survival analysis approach. Journal of Money, Credit, and Banking. 2005;37(5):923-947. https://doi.org/10.1353/mcb.2005.0051",
 "Glennon D, Nigro P. An analysis of SBA loan defaults by maturity structure. Journal of Financial Services Research. 2005;28(1-3):77-111. https://doi.org/10.1007/s10693-005-4357-3",
 "Li M, Mickel A, Taylor S. \u201cShould this loan be approved or denied?\u201d: a large dataset with class assignment guidelines. Journal of Statistics Education. 2018;26(1):55-66. https://doi.org/10.1080/10691898.2018.1434342",
 "Brown JD, Earle JS. Finance and growth at the firm level: evidence from SBA loans. Journal of Finance. 2017;72(3):1039-1080. https://doi.org/10.1111/jofi.12492",
 "Congressional Research Service. Small Business Administration 504/CDC Loan Guaranty Program. R41184, November 2021. https://www.everycrsreport.com/files/2021-11-12_R41184_a78e6dc12277c5ce166b8b260efb4ee2230cf86f.html",
 "SBA. Development Company Loan Program: Job Creation and Retention Requirements. Docket SBA-2025-0135, September 2025. https://public-inspection.federalregister.gov/2025-19072.pdf",
 "GAO. Small Business Administration: 7(a) Loan Program Needs Additional Performance Measures. GAO-08-226T, November 2007. https://www.gao.gov/assets/a118445.html",
 "GAO. Small Business Administration: Additional Measures Needed to Assess 7(a) Loan Program's Performance. GAO-07-769, July 2007. https://www.gao.gov/assets/a263782.html",
 "GAO. Small Business Administration: Actions Needed to Ensure Planned Improvements Address Key Requirements of the Development Company (504) Loan Program. GAO-14-233, March 2014. https://www.gao.gov/products/gao-14-233",
 "SBA Office of Inspector General. Review of controls over job creation and retention statistics reported by SBA under the American Recovery and Reinvestment Act. ROM 10-04, December 2009. https://www.sba.gov/document/report-rom-10-04-rom-10-04-review-controls-over-job-creation-retention-statistics-reported-sba-under-american",
 "SBA. 7(a) and 504 FOIA data and data dictionary, as of 30 September 2026. https://data.sba.gov/dataset/7a-504-foia",
 "Fine JP, Gray RJ. A proportional hazards model for the subdistribution of a competing risk. Journal of the American Statistical Association. 1999;94(446):496-509. https://doi.org/10.1080/01621459.1999.10474144",
 "U.S. Bureau of Economic Analysis. Gross Domestic Product: Implicit Price Deflator (GDPDEF), via FRED. https://fred.stlouisfed.org/series/GDPDEF",
 "Wilson EB. Probable inference, the law of succession, and statistical inference. Journal of the American Statistical Association. 1927;22(158):209-212. https://doi.org/10.1080/01621459.1927.10502953",
 "SBA. CDC Best Practices Guidance: Jobs Created and Retained Reporting. Version 1.0, October 2017. https://www.sba.gov/document/support--cdc-best-practices-guidance-jobs-created-and-retained-reporting",
 "Ayolka FA. SBA 504 Capital Project Outcomes Benchmark. Version "+st["version"]+". Zenodo. 2026. https://doi.org/"+VDOI], 1):
    TX.ref(i, t); q = D.add_paragraph(f"[{i}] {t}"); q.paragraph_format.left_indent = Inches(.35); q.paragraph_format.first_line_indent = Inches(-.35); q.paragraph_format.space_after = Pt(4)
    for r in q.runs: r.font.size = Pt(9.5)
D.core_properties.author = A["name"]; D.core_properties.title = "A Reference Class for Publicly Supported Capital Projects"
D.save(C.REP/"SBA_504_Benchmark_Technical_Report.docx")
if FINAL: TX.write(C.REP/"paper/SBA_504_Benchmark_Technical_Report.tex", A, st["version"])
print("report written")

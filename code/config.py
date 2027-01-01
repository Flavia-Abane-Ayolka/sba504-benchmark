"""Every rule in the benchmark that a person could disagree with lives here."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
RAW, OUT, REP = ROOT/"data/raw", ROOT/"data/processed", ROOT/"report"
LOCAL = ROOT/"data/local"       # loan-level working file. Git-ignored and never released
VERSION, ASOF, STAMP = "1.0.4", "2026-09-30", "260930"

# Industries excluded under the author's research independence rule. Matching rows are dropped as the file is read.
# 4224 is grocery wholesale in the 1997 code edition; it became 4244 in 2002.
RULE2 = ("44", "45", "4244", "4224", "311", "722")

HEADLINE_FY = 2001            # first year with near-complete industry codes
PAYOFF_FLOOR = "2005-05-31"   # placeholder date SBA's file carries for older payoffs
HORIZONS = (1, 3, 5, 10, 15)
MIN_CELL = 30                 # smallest number of loans a published cell may hold
FEW_EVENTS = 10               # rates built on fewer charge-offs are flagged
BASE_FY = 2025                # constant dollars
SIZE_EDGES = [0, 250e3, 500e3, 1e6, 2e6, float("inf")]
SIZE_LABELS = ["Under $250k", "$250k to $500k", "$500k to $1M", "$1M to $2M", "$2M and over"]
COHORTS = [(2001, 2004), (2005, 2008), (2009, 2012), (2013, 2016), (2017, 2020), (2021, 2026)]
REFI = {"504 Refinancing Program", "504 Commercial Real Estate Refinance Program",
        "ALP Express Debt Refi", "PCLP Debt Refinance"}
# 7(a) comparison group: ordinary (non-Express, non-revolving) term loans
STD_7A = {"Preferred Lenders Program", "7a General", "Certified Lenders Program"}
# sectors too small to publish separately at loan level
SMALL_SECTORS = {"21", "22", "55", "92"}
# From FY2009 to FY2017 the 504 file stops using a "new business" label.
STAGE_YEARS = [(2001, 2008), (2018, 2026)]

SECTORS = {"11": "Agriculture and forestry", "21": "Mining, oil and gas", "22": "Utilities",
 "23": "Construction", "31-33": "Manufacturing (excl. food)", "42": "Wholesale (excl. grocery)",
 "48-49": "Transportation and warehousing", "51": "Information", "52": "Finance and insurance",
 "53": "Real estate and rental", "54": "Professional services", "55": "Management of companies",
 "56": "Administrative and waste services", "61": "Education", "62": "Health care and social assistance",
 "71": "Arts, entertainment and recreation", "72": "Accommodation (excl. food services)",
 "81": "Other services", "92": "Public administration"}
DIVISIONS = {"New England": "CT ME MA NH RI VT", "Middle Atlantic": "NJ NY PA",
 "East North Central": "IL IN MI OH WI", "West North Central": "IA KS MN MO NE ND SD",
 "South Atlantic": "DE DC FL GA MD NC SC VA WV", "East South Central": "AL KY MS TN",
 "West South Central": "AR LA OK TX", "Mountain": "AZ CO ID MT NV NM UT WY",
 "Pacific": "AK CA HI OR WA"}
STATE_DIV = {s: d for d, v in DIVISIONS.items() for s in v.split()}

BASE_URL = "https://data.sba.gov/sites/default/files/uploaded_resources/"
F504 = [f"FOIA_504_FY1991_FY2009_asof_{STAMP}.csv", f"FOIA_504_FY2010_Present_asof_{STAMP}.csv"]
F7A = [f"FOIA_7a_FY1991_FY1999_asof_{STAMP}.csv", f"FOIA_7a_FY2000_FY2009_asof_{STAMP}.csv",
       f"FOIA_7a_FY2010_FY2019_asof_{STAMP}.csv", f"FOIA_7a_FY2020_Present_asof_{STAMP}.csv"]
DICT = "7a_504_foia_data_dictionary.xlsx"
DEFL_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=GDPDEF"

# Release details recorded on 31 December 2026 from the web server's Last-Modified header
RELEASED = {DICT: "2026-07-21", **{f: "2026-10-30" for f in F504+F7A}}
COVERAGE = {DICT: "Field definitions", **dict(zip(F504+F7A, ["FY1991-FY2009", "FY2010-30 September 2026", "FY1991-FY1999",
            "FY2000-FY2009", "FY2010-FY2019", "FY2020-30 September 2026"]))}
MIN_K = 5            # traits are coarsened in the local loan file until fewer rows are this rare
# Alternative rules used only in the robustness checks
ALT_COHORTS = [(2001, 2003), (2004, 2007), (2008, 2010), (2011, 2016)]
ALT_SECTOR = {"11": "Goods", "21": "Goods", "22": "Goods", "23": "Goods", "31-33": "Goods", "42": "Trade and transport",
              "48-49": "Trade and transport", "62": "Health and education", "61": "Health and education",
              "71": "Leisure and lodging", "72": "Leisure and lodging"}      # everything else: "Business and other services"
LOOKUP_SIZES = {"Under $250k": "Under $500k", "$250k to $500k": "Under $500k", "$500k to $1M": "$500k to $2M",
                "$1M to $2M": "$500k to $2M", "$2M and over": "$2M and over"}

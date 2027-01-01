"""Step 1. Download the public source files and log a checksum for each.
SBA renames these files every quarter. To refresh, open
https://data.sba.gov/dataset/7a-504-foia, read the new date stamp, and change
STAMP and ASOF in config.py."""
import subprocess, sys, urllib.request
from pathlib import Path
import config as C

def get(url, dest):
    if dest.exists():
        print("have", dest.name); return
    req = urllib.request.Request(url, headers={"User-Agent": "sba504-benchmark/1.0"})
    part = dest.with_suffix(".part")                 # a broken download never looks complete
    with urllib.request.urlopen(req, timeout=600) as r, open(part, "wb") as f:
        while chunk := r.read(1 << 20): f.write(chunk)
    part.rename(dest)
    print("got", dest.name)

C.RAW.mkdir(parents=True, exist_ok=True)
log = C.RAW/"PROVENANCE.txt"
if log.exists(): log.unlink()
for f in [C.DICT, *C.F504, *C.F7A]: get(C.BASE_URL+f, C.RAW/f)
# The price series is revised over time, so the exact file used is kept in the project.
if not (C.RAW/"GDPDEF.csv").exists(): sys.exit(f"data/raw/GDPDEF.csv is missing. Save {C.DEFL_URL} there from a browser.")
note = "URL read from https://data.sba.gov/dataset/7a-504-foia"
for f in [C.DICT, *C.F504, *C.F7A, "GDPDEF.csv"]:
    url, n = (C.DEFL_URL, "BEA GDP deflator via FRED") if f == "GDPDEF.csv" else (C.BASE_URL+f, note)
    subprocess.run([sys.executable, str(Path(__file__).with_name("provenance.py")), str(C.RAW/f), url,
                    "--log", str(log), "--note", n], check=True)

# Requires: pip install astroquery pandas
import os
import pandas as pd
from astroquery.ipac.nexsci.nasa_exoplanet_archive import NasaExoplanetArchive  # [web:207]

here = os.path.dirname(os.path.abspath(__file__))
tce_path = os.path.join(here, "dr24_tce.csv")

# 1) Read the DR24 TCE CSV, skipping metadata/comment lines that start with '#'
tce = pd.read_csv(
    tce_path,
    comment="#",        # skip Archive metadata lines [web:267][web:256]
    engine="python",    # tolerate odd quoting if present [web:260][web:275]
    on_bad_lines="skip" # skip any malformed data lines gracefully [web:260]
)

# Normalize kepid column if casing differs
if "kepid" not in tce.columns:
    matches = [c for c in tce.columns if c.lower() == "kepid"]
    if matches:
        tce = tce.rename(columns={matches[0]: "kepid"})
    else:
        raise RuntimeError(f"'kepid' column not found after skipping comments; columns: {list(tce.columns)}")

# 2) Collect unique kepids
kepids = sorted(set(pd.to_numeric(tce["kepid"], errors="coerce").dropna().astype(int).tolist()))
print(f"Found {len(kepids)} unique kepids in DR24 TCE CSV")

# 3) Query DR24 KOI dispositions in chunks of ≤1000 to avoid IN-list limit [web:216][web:210]
def fetch_koi_chunk(ids):
    s = ",".join(map(str, ids))
    tab = NasaExoplanetArchive.query_criteria(
        table="q1_q17_dr24_koi",
        select="kepid,koi_pdisposition",
        where=f"kepid in ({s}) AND koi_pdisposition in ('CONFIRMED','CANDIDATE','FALSE POSITIVE')"
    )
    return tab.to_pandas()

parts = []
for i in range(0, len(kepids), 1000):
    chunk = kepids[i:i+1000]
    if not chunk:
        continue
    parts.append(fetch_koi_chunk(chunk))

koi = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["kepid","koi_pdisposition"])
koi["koi_pdisposition"] = koi["koi_pdisposition"].astype(str).str.upper()
koi = koi.drop_duplicates(subset=["kepid"])

# 4) Count and print
num_cand = (koi["koi_pdisposition"] == "CANDIDATE").sum()
num_fp   = (koi["koi_pdisposition"] == "FALSE POSITIVE").sum()
num_conf = (koi["koi_pdisposition"] == "CONFIRMED").sum()

print("DR24 KOI dispositions for kepids in your TCE file:")
print(f"  CANDIDATE: {num_cand}")
print(f"  FALSE POSITIVE: {num_fp}")
print(f"  CONFIRMED: {num_conf}")
print(f"  Total labeled by DR24 KOI: {len(koi)} of {len(kepids)} kepids")

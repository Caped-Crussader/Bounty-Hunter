#takes dr24_csv and creates a smaller csv with a balanced number of candidates and false positives for testing with kepid and label columns in random order 

# Requires: pip install astroquery pandas
from astroquery.ipac.nexsci.nasa_exoplanet_archive import NasaExoplanetArchive  # [web:207]
import pandas as pd  # [web:232]
import numpy as np

# 1) Fetch DR24 KOI table with dispositions (Project disposition is canonical for DR24) [web:213][web:240]
tbl = NasaExoplanetArchive.query_criteria(
    table="q1_q17_dr24_koi",
    select="kepid,koi_pdisposition",
    where="koi_pdisposition in ('CONFIRMED','CANDIDATE','FALSE POSITIVE')"
)
df = tbl.to_pandas()  # [web:207][web:232]

# 2) Normalize column names and collapse to unique targets by kepid [web:213]
df = df.rename(columns={"koi_pdisposition": "disposition"})[["kepid","disposition"]]
dfu = df.drop_duplicates(subset=["kepid"])

# 3) (Optional) Downsample to ~4k total with a balanced mix; make it reproducible [web:231][web:232]
want_total = 3000
pos = dfu[dfu["disposition"].isin(["CONFIRMED","CANDIDATE"])]
neg = dfu[dfu["disposition"].isin(["FALSE POSITIVE"])]

n_pos = min(len(pos), want_total // 2)
n_neg = min(len(neg), want_total - n_pos)
pos_s = pos.sample(n=n_pos, random_state=42) if n_pos < len(pos) else pos
neg_s = neg.sample(n=n_neg, random_state=42) if n_neg < len(neg) else neg
sel = pd.concat([pos_s, neg_s], ignore_index=True)

# 4) Write exactly the two requested columns, no header extras [web:232]
sel = sel[["kepid","disposition"]].sort_values("kepid").reset_index(drop=True)
sel.to_csv("sorting/dr24_subset_kepids_with_disposition.csv", index=False)
print(f"Wrote {len(sel)} rows to dr24_subset_kepids_with_disposition.csv")

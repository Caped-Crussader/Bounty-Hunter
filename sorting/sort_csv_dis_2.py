#takes dr24_csv and creates a smaller csv with a balanced number of candidates and false positives for testing with kepid and label columns in order 

from astroquery.ipac.nexsci.nasa_exoplanet_archive import NasaExoplanetArchive
import pandas as pd, numpy as np

# 1) Pull DR24 KOI with dispositions
tbl = NasaExoplanetArchive.query_criteria(
    table="q1_q17_dr24_koi",
    select="kepid,kepoi_name,koi_pdisposition,koi_disposition",
    where="koi_pdisposition in ('CANDIDATE','CONFIRMED','FALSE POSITIVE')"
)
df = tbl.to_pandas()

# 2) Map to binary labels (positives: CONFIRMED or CANDIDATE; negatives: FALSE POSITIVE)
df["label"] = np.where(df["koi_pdisposition"].isin(["CONFIRMED","CANDIDATE"]), 1, 0)

# 3) Deduplicate by kepid so each target appears once
dfu = df.drop_duplicates(subset=["kepid"])

# 4) Sample ~2k positives and ~2k negatives (adjust as needed)
pos = dfu[dfu["label"]==1].sample(n=min(2000, (dfu["label"]==1).sum()), random_state=42)
neg = dfu[dfu["label"]==0].sample(n=min(2000, (dfu["label"]==0).sum()), random_state=42)
sel = pd.concat([pos, neg]).drop_duplicates(subset=["kepid"])

# 5) Keep kepid + disposition in CSV
sel_out = sel[["kepid", "koi_pdisposition"]].rename(
    columns={"koi_pdisposition": "disposition"}
)

sel_out.to_csv("sorting/dr24_subset_kepids_2.csv", index=False)
print("Selected", len(sel_out), "unique targets")

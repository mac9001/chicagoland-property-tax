# Will County region (site/r/will)

Built 2026-12-11. Scratch paths in the scripts (/home/user/raw/will, /tmp/appeal_will) are from the build container; adjust before re-running.

## Sources (all public, plain HTTP)
- Parcels, building footprints, address points: Will County GIS shapefiles (webapp.willcountyillinois.com/WebsiteDataStore/...). PINs are 16 digits; the first 2 are the township.
- Parcel attributes incl. `Equalized_Value` (= 2025 NET equalized value, after exemptions; verified 8,775/8,775 against the Treasurer): Parcels_LY_V MapServer (`gis_attrs.py`).
- Sales 2019-2026: willcountysoa.com SalesSearch, month by month (`scrape_sales.py`, `pb.py`).
- Board of Review final decisions 2017-2025: willcountysoa.com/Content/pdf/<YEAR>_BOR_PUBLICATION_ELECTRONIC.pdf (`bor_parse.py`).
- 2025 tax rates by tax code: County Clerk PDF (`rates_parse.py`).
- Treasurer per-PIN 5-year tables (willtax.willcounty.gov CCALM11, `scrape_tr.py`): Cloudflare challenges after ~9k requests, so only ~9k PINs (7.7k homes) have exact AV/exemptions/land. Do not try to get around the challenge.
- Supervisor of Assessments PRC pages (`prc.py` builds the URL code): too slow to bulk-scrape (whole server ~1 req/s).

## Pipeline
w1_base (parcels, footprints, GIS attrs, munis) -> w2_homes (homes, sales) -> w3_avm (LightGBM value model) -> w4_bor (BOR odds model) -> w5_export (homes_site.parquet) -> w6_site (lot.parquet) -> regions/gen_site.py + map_layer.py (PIN length 16) -> w6_detail (a/ land AV where known).
Appeal form: mkform.py trims the county's residential complaint PDF to pages 1-6 -> site/ap/willform.txt.
edit_index.py / edit_ap.py are the one-off patches that added Will to index.html and ap_src.js (already applied).

## Caveats shown in the app
- AV before exemptions = GIS net value + assumed $8,000 homestead where the Treasurer record is missing (55% of sampled homes had exactly $8,000).
- Sizes are building footprints, not living area; no age, beds or baths.
- Equity appeals compare total AV per footprint sq ft (land/building split unknown for most homes).
- Model: 65,243 sales, MdAPE 9.2%. BOR odds: 17,872 complaints 2017-2025, AUC 0.73 on 2025.

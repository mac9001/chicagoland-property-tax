# Suburban Cook appeal finder (2026 assessments)
Artifact: https://claude.ai/artifact/Seu4GapGMNmedaHR7cCFV6 (built 2026-12-11)

Scripts in scripts/ (run in order; work DB /tmp/appeal/work.duckdb; reads local copies of parcels/*.parquet in /tmp/w/):
1. s1_base.py: per PIN-year residential base (class 2xx): chars (res cards summed / condo unit), AV by stage.
2. s2_avm.py: LightGBM market-value model on clean sales (405k), 5-fold grouped by PIN, out-of-fold EMV at Jan 1 for every PIN-year. Held-out MdAPE ~12%.
3. s3_feat.py: appeal outcomes (BOR 2015-2025, Assessor 2021-2026), prior appeal history, last sale.
4. s4_model.py: appeal-success models with township x condo x year base rate as offset (board leniency swings 17-86% by year); 2026 uses 2023-25 avg rate. Held out: BOR houses AUC 0.79 (2025); Assessor AUC 0.74 (2026). BOR condos not predictable per unit (AUC 0.50) -> township condo rate.
5. s5_export.py -> homes_2026.parquet (fair AV = lower of ratio- and AV/sqft-benchmarks vs neighborhood median; savings at 2025 rate x 3.03 eq).
6. s6_site.py -> site/d/*.txt (gzip+base64: idx + one shard per township). Publish needs 2 calls (64 MB limit per call).
appeal_candidates_2026.csv: homes with BOR odds >= 65% and est. savings >= $250, ranked by odds x savings.
Caveat: largest "savings" are often luxury/unusual homes where the value model is weakest; check comps.
Tabs: #candidates, #towns (d/summary.json, built inline on 2026-12-11 from homes_2026.parquet + spine.jurisdiction short_name; unincorporated grouped by township), #p<PIN>.
Each home page links to the public tax map at #p<PIN>, and draws a half-mile mini map from the township shard.
2026-12-11 (later): merged with the tax map into this one private app (Maciej chose the private link). Views: #map (default) / #m<PIN> centers map, #p<PIN> home, #candidates, #towns. Map data in site/m/ (copies of tax_map/site lots/pins/appeal.txt). The public tax map artifact is left unchanged.
2026-12-11: shards gained columns exe ('type:eav,...' 2025 exemptions), billg (2025 bill before exemptions = EAV x rate), pc_billg, pc_billg_sf (county pct).

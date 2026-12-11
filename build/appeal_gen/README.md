# Appeal paperwork generator (added 2026-12-11)

Lives in the public app (artifact Seu4GapGMNmedaHR7cCFV6). "Prepare my appeal paperwork" button on every home page.

Files served by the app (site/):
- ap/ap.js: built from ap_src.js by replacing __DUPROWS__ with dupgrid_rows.json (DuPage grid field names). Hooked from index.html: `<div id="apSlot">` in show() and `AP.mount({h,g,S,RG,RC,LV,T,RB,esc,usd,num,dpin})` after the home renders; `<script src="ap/ap.js">` before the last script.
- ap/deadlines.json: 2026 filing windows per township (Cook Assessor + BOR, Lake BOR, DuPage BOR). deadlines.py rebuilds it. A scheduled task (twice a month) updates it when 2027 dates appear.
- ap/dupgrid.txt, ap/ptab1a.txt: official blank fillable PDFs (DuPage Residential Comparison Grid, PTAB-1A), gzip+base64.
- a/t<grp>.txt and r/<region>/a/t<grp>.txt: per-shard detail, same row order as d/t<grp>.txt (no PINs): land AV (building = shown AV - land), exterior, basement, finish, A/C, fireplaces, garage, full/half baths, style. build_detail.py then compact_detail.py (needs raw Chicago CSVs from Cook SODA uzyt-m557 + x54s-btds, year 2026, township_code>=70).

Uses pdf-lib 1.17.1 from unpkg, and the artifact's `downloads` capability (declared). Outsiders with the public link get no downloads: they get Copy-as-text and links to blank forms.
Size cap: one artifact version may hold 256 MiB; the app is at ~267 MB of 268.4, so new data must be tiny or something must be removed.
Test: t_ap.py (Playwright, mocks the downloads capability, writes filled PDFs).

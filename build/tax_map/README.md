# Suburban Cook property tax map (tax year 2025)
Artifact: https://claude.ai/artifact/BXVvFUYrWCSmV1NPxzTQYC
1. `python3 build.py` -> lot.parquet: PTAXSIM bills summed by pin10, joined to parcel polygon (area in EPSG:3435 sq ft).
2. `python3 encode.py` (needs a read-only copy of chicagoland.duckdb at /tmp/c.duckdb for muni names) -> lots.bin, pins.bin, meta.json.
3. `gzip -9 -c X.bin | base64 -w0 > site/X.txt` (artifact host does not serve .bin), and replace `__META__` in index.html with meta.json.
lots.bin layout, column-wise, N rows: lon u16, lat u16 (scaled to meta bbox), tax u32 dollars, land sqft u32, muni idx u8, major class u8.

2026-12-11: appeal layers. `python3 appeal_layer.py` (after build.py + encode.py; needs appeal_finder/homes_2026.parquet) -> appeal.bin, per lot in pins.bin order:
u8 Board odds %, u8 Assessor odds %, u8 over-assessed %, u32 est savings, u8 county pct AV/sqft (255 = no home), u16 homes on lot, u16 PIN suffix of best unit.
site/ holds the published files (index.html already has META inlined). Map URL accepts #p<14-digit PIN> to center on a lot.

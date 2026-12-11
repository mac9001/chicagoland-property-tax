# Chicagoland property tax and appeals

Static web app covering Suburban Cook, the City of Chicago, Lake County and DuPage County: a parcel map coloured by 2025 tax bills and appeal signals, a home lookup with fairness and appeal-odds estimates, appeal candidate lists, town summaries, and an appeal paperwork generator (evidence PDF, filled DuPage grid and PTAB-1A).

Hosted on Netlify from this repo (`netlify.toml`: publish `site/`, no build step). Every push to `main` redeploys.

## Layout
- `site/` – everything that is served.
  - `index.html` – the app (all UI code). Region config is `window.RCS` inside it.
  - `d/`, `m/`, `a/` – Suburban Cook data: `d/idx.txt` search index, `d/t<township>.txt` home shards, `d/summary.json` towns; `m/` map layers (lots, pins, appeal); `a/` per-shard home detail.
  - `r/chi`, `r/lake`, `r/dup` – the same layout for the other regions.
  - `ap/` – paperwork generator (`ap.js`, `deadlines.json`, blank official PDFs).
  - Data files are gzip+base64 `.txt` (a leftover of the old artifact host; Netlify compresses them in transit).
- `build/` – scripts that produce the data (they read the project's DuckDB/parquet files, which are not in git).
  - `suburban/` s1–s6 (value model, appeal models, export, site shards), `chicago_models/`, `regions/` (Chicago, Lake, DuPage + `make_html.py`), `appeal_gen/` (`ap_src.js` is the source of `site/ap/ap.js`), `tax_map/`.

## How data is loaded
Each region's files sit in their own folder and are only fetched when that region is open. The map fetches the region's `m/` layers; home pages fetch one township shard at a time.

## Basemap
Street map tiles from OpenFreeMap (no key), drawn with MapLibre under the deck.gl dots; the "Streets" button toggles it.

## Updating
Edit files under `site/` (or rebuild data with `build/`), commit, push. `site/ap/ap.js` is generated from `build/appeal_gen/ap_src.js` (replace `__DUPROWS__` with `dupgrid_rows.json`); keep both in step.

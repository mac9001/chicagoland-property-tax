"""Download PIN-level datasets from the Cook County open data portal (Socrata) for suburban Cook.

Each dataset is pulled year by year through the SODA API as CSV (all columns kept as text),
then written once as Parquet under raw/assessor/<name>/<year>.parquet (the raw staging copy).
Suburban filter: township_code < '70' (CCAO township codes 70-77 are the City of Chicago).
Datasets without a township column are pulled countywide and filtered later by joining to the
suburban parcel universe (load_pins.py).

  python3 fetch_assessor.py [--only universe,values] [--since 2015] [--workdir /tmp/assessor_csv] [--jobs 4]
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import subprocess
import time
import urllib.parse
from pathlib import Path

import duckdb

from common import RAW_DIR

BASE = "https://datacatalog.cookcountyil.gov/resource/{id}.csv"
SUB = "township_code >= '70'"

# Universe: drop Chicago-only, ACS-duplicate, projected x/y and *_data_year columns.
UNIVERSE_DROP_PREFIX = ("chicago_", "ward_", "census_acs5_", "x_3435", "y_3435")

DATASETS = {
    # name: (socrata id, year column, where clause, select or None)
    "universe": ("nj4t-kc8j", "year", SUB, "UNIVERSE"),
    "values": ("uzyt-m557", "year", SUB, None),
    "res_chars": ("x54s-btds", "year", SUB, None),
    "condo_chars": ("3r7i-mrz4", "year", SUB, None),
    "sales": ("wvhk-k5uv", "year", SUB, None),
    "addresses": ("3723-97qp", "year", None, None),          # countywide, filtered at load
    "exempt_parcels": ("vgzx-68gb", "year", SUB, None),
    "appeals": ("y282-6ig3", "year", SUB, None),
    "permits": ("6yjf-dfxs", "year", None, None),            # countywide, filtered at load
    "bor_appeals": ("7pny-nedm", "tax_year", SUB, None),
    "commercial_valuation": ("csik-bsws", None, None, None),  # all years in one file
    "treasurer_annual_tax_sale": ("55ju-2fs9", None, None, None),
    "treasurer_scavenger_sale": ("ydgz-vkrp", None, None, None),
    "proximity": ("ydue-e5u3", "year", None, None),          # pin10, countywide
}
PAGE = 1_000_000


def universe_columns() -> str:
    import json
    import urllib.request
    meta = json.load(urllib.request.urlopen("https://datacatalog.cookcountyil.gov/api/views/nj4t-kc8j.json"))
    cols = [c["fieldName"] for c in meta["columns"] if not c["fieldName"].startswith(":")]
    keep = [c for c in cols if not c.startswith(UNIVERSE_DROP_PREFIX)
            and not (c.endswith("_data_year") and c != "census_data_year") and c != "row_id"]
    return ",".join(keep)


def years_of(sid: str, ycol: str, where: str | None, since: int) -> list[str]:
    w = f"{ycol} >= '{since}'" + (f" AND {where}" if where else "")
    q = urllib.parse.urlencode({"$select": f"distinct {ycol}", "$where": w, "$limit": 100})
    out = subprocess.run(["curl", "-sS", "--retry", "5", f"https://datacatalog.cookcountyil.gov/resource/{sid}.csv?{q}"],
                         capture_output=True, text=True, check=True).stdout.splitlines()[1:]
    return sorted({str(int(float(y.strip('"')))) for y in out if y.strip('"')})


def pull(name: str, sid: str, where: str | None, select: str | None, tag: str, workdir: Path) -> Path:
    """Page through one slice to CSV files, then write raw/assessor/<name>/<tag>.parquet."""
    dest = RAW_DIR / "assessor" / name / f"{tag}.parquet"
    if dest.exists():
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    parts = []
    offset = 0
    while True:
        params = {"$limit": PAGE, "$offset": offset, "$order": ":id"}
        if where:
            params["$where"] = where
        if select:
            params["$select"] = select
        f = workdir / f"{name}_{tag}_{offset}.csv"
        url = BASE.format(id=sid) + "?" + urllib.parse.urlencode(params)
        for attempt in range(6):
            r = subprocess.run(["curl", "-sS", "--compressed", "--fail", "--retry", "5", "--max-time", "3600",
                                "-o", str(f), url], capture_output=True, text=True)
            if r.returncode == 0:
                break
            time.sleep(10 * (attempt + 1))
        else:
            raise RuntimeError(f"{name} {tag} offset {offset}: {r.stderr}")
        n = sum(1 for _ in f.open("rb")) - 1   # rows can't contain raw newlines in practice; checked below
        parts.append(f)
        if n < PAGE:
            break
        offset += PAGE
    con = duckdb.connect()
    files = ",".join(f"'{p}'" for p in parts)
    con.execute(f"""COPY (SELECT * FROM read_csv([{files}], all_varchar=true, header=true, union_by_name=true))
                    TO '{dest}.tmp' (FORMAT parquet, COMPRESSION zstd, ROW_GROUP_SIZE 250000)""")
    Path(f"{dest}.tmp").rename(dest)
    rows = con.execute(f"SELECT count(*) FROM '{dest}'").fetchone()[0]
    for p in parts:
        p.unlink()
    print(f"{name} {tag}: {rows} rows -> {dest}", flush=True)
    return dest


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=",".join(DATASETS))
    ap.add_argument("--since", type=int, default=2015)
    ap.add_argument("--workdir", type=Path, default=Path("/tmp/assessor_csv"))
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    a.workdir.mkdir(parents=True, exist_ok=True)
    jobs = []
    for name in a.only.split(","):
        sid, ycol, where, select = DATASETS[name]
        if select == "UNIVERSE":
            select = universe_columns()
        if ycol is None:
            jobs.append((name, sid, where, select, "all"))
            continue
        for y in years_of(sid, ycol, where, a.since):
            w = f"{ycol} = '{y}'" if name not in ("sales",) else f"year = '{y}'"
            jobs.append((name, sid, w + (f" AND {where}" if where else ""), select, y))
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        futs = {ex.submit(pull, *j, a.workdir): j for j in jobs}
        for f in cf.as_completed(futs):
            try:
                f.result()
            except Exception as e:  # noqa: BLE001
                print("FAILED", futs[f][0], futs[f][4], e, flush=True)


if __name__ == "__main__":
    main()

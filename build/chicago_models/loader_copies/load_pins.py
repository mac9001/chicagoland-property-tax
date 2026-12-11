"""Build the PIN-level layer for suburban Cook (tax years 2015+) and publish it next to the shared database.

Inputs (raw staging copies on the project mount):
  raw/assessor/<dataset>/<year>.parquet   from fetch_assessor.py (county open data portal, all text)
  raw/ptaxsim/pin/, pin_tif_distribution/, pin_geometry/   from --ptaxsim-db (written by this script)

Step 1 (build): writes every table into a local DuckDB file (--work, default /tmp/pins.duckdb),
reading spine tables (jurisdictions, tax-code agencies) from a snapshot copy of the shared DB.
Step 2 (--publish): writes each table to parcels/<schema>.<table>.parquet and, holding
chicagoland.duckdb.lock, creates views over those files in the shared DB (plus v_parcel_* views).

  python3 load_pins.py --ptaxsim-db /tmp/ptaxsim/ptaxsim-2025.0.0.db      # build
  python3 load_pins.py --publish                                           # Parquet + views in shared DB
"""
from __future__ import annotations

import argparse
import re
import os
import shutil
import socket
import time
from pathlib import Path

import duckdb

from common import DB_PATH, RAW_DIR, SQL_DIR

A = RAW_DIR / "assessor"
P = RAW_DIR / "ptaxsim"
PTAXSIM_URL = "https://ccao-data-public-us-east-1.s3.amazonaws.com/ptaxsim/ptaxsim-2025.0.0.db.bz2"
SOCRATA = "https://datacatalog.cookcountyil.gov/resource/{}"
SINCE = 2015
CHICAGO = "substr(tax_code_num, 1, 1) = '7'"

# Columns that stay text even when every value looks numeric (identifiers and codes).
TEXT_EXACT = {"pin", "pin10", "keypin", "pins", "pin_dash", "class", "row_id", "rowid", "doc_no", "case_no", "nbhd",
              "vol", "subkey", "sheet", "taxdist", "taxcode", "buyer", "appealtrk", "appealid", "permit_number",
              "local_permit_number", "tieback_key_pin", "class_es", "subclass2", "majorclass", "attorneycode"}
TEXT_PATTERN = re.compile(r"(_code|_num|_geoid|_id|pin10|zipcode|_zip)(_\d)?$|code\d$|^zip")


def is_text_col(c: str) -> bool:
    return c in TEXT_EXACT or bool(TEXT_PATTERN.search(c))


def src(name: str) -> str:
    return f"read_parquet('{A / name}/*.parquet', union_by_name=true)"


def norm_pin(col: str = "pin") -> str:
    return f"lpad(regexp_replace({col}, '[^0-9]', '', 'g'), 14, '0')"


def typed_select(con, relation: str, rename: dict | None = None) -> str:
    """SELECT list that casts all-numeric text columns to BIGINT/DOUBLE and 'true'/'false' to BOOLEAN."""
    cols = [r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {relation}").fetchall()]
    checks = []
    for c in cols:
        q = f'"{c}"'
        checks.append(f"count({q}) FILTER (WHERE TRY_CAST({q} AS DOUBLE) IS NULL)")
        checks.append(f"count({q}) FILTER (WHERE {q} NOT IN ('true','false'))")
        checks.append(f"count({q}) FILTER (WHERE TRY_CAST({q} AS DOUBLE) IS NOT NULL AND TRY_CAST({q} AS DOUBLE) <> floor(TRY_CAST({q} AS DOUBLE)))")
        checks.append(f"count({q}) FILTER (WHERE TRY_CAST({q} AS TIMESTAMP) IS NULL)")
        checks.append(f"count({q})")
    res = con.execute(f"SELECT {', '.join(checks)} FROM {relation}").fetchone()
    out = []
    for i, c in enumerate(cols):
        nonnum, nonbool, nonint, nonts, n = res[5 * i: 5 * i + 5]
        q = f'"{c}"'
        alias = (rename or {}).get(c, c)
        low = c.lower()
        if n == 0 or is_text_col(low):
            expr = q
        elif low in ("year", "tax_year", "tax_sale_year"):
            expr = f"CAST(CAST({q} AS DOUBLE) AS SMALLINT)"
        elif nonbool == 0:
            expr = f"CAST({q} AS BOOLEAN)"
        elif nonnum == 0:
            expr = f"CAST({q} AS DOUBLE)" if nonint else f"CAST(CAST({q} AS DOUBLE) AS BIGINT)"
        elif nonts == 0 and ("date" in low or "_dt" in low):
            expr = f"CAST({q} AS TIMESTAMP)"
        else:
            expr = q
        out.append(f'{expr} AS "{alias}"')
    return ", ".join(out)


def build(ptaxsim_db: Path | None, work: Path) -> None:
    snap = work.with_name("chi_snapshot.duckdb")
    shutil.copy(DB_PATH, snap)
    if work.exists():
        work.unlink()
    con = duckdb.connect(str(work))
    con.execute("SET preserve_insertion_order=false; SET memory_limit='10GB'; SET threads=4")
    con.execute("INSTALL spatial; LOAD spatial; INSTALL sqlite; LOAD sqlite")
    con.execute(f"ATTACH '{snap}' AS s (READ_ONLY)")
    for sch in ("staging", "spine", "fact", "meta"):
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {sch}")

    # ---------------- PTAXSIM parcel tables -> raw/ptaxsim/*.parquet (suburban tax codes, 2015+)
    if ptaxsim_db:  # taxable EAV x composite rate reproduces tax_bill_total within $1 for 99.4-99.7% of PINs
        con.execute(f"ATTACH '{ptaxsim_db}' AS p (TYPE sqlite, READ_ONLY)")
        (P / "pin").mkdir(parents=True, exist_ok=True)
        con.execute(f"""COPY (SELECT * FROM p.pin WHERE year >= {SINCE} AND ({CHICAGO}))
                        TO '{P}/pin' (FORMAT parquet, COMPRESSION zstd, PARTITION_BY (year), OVERWRITE_OR_IGNORE)""")
        con.execute(f"""COPY (SELECT * FROM p.pin_tif_distribution WHERE year >= {SINCE} AND ({CHICAGO}))
                        TO '{P}/pin_tif_distribution.parquet' (FORMAT parquet, COMPRESSION zstd)""")
        con.execute(f"""COPY (SELECT g.* FROM p.pin_geometry_raw g
                              WHERE g.end_year >= {SINCE}
                                AND g.pin10 IN (SELECT DISTINCT substr(pin, 1, 10) FROM p.pin
                                                WHERE year >= {SINCE} AND ({CHICAGO})))
                        TO '{P}/pin_geometry.parquet' (FORMAT parquet, COMPRESSION zstd)""")
        con.execute("DETACH p")
    ppin = f"read_parquet('{P}/pin/*/*.parquet', hive_partitioning=true)"

    # ---------------- spine.parcel: one row per PIN and tax year
    con.execute(f"""CREATE TABLE spine.parcel AS
        WITH u AS (
            SELECT pin, CAST(CAST(year AS DOUBLE) AS SMALLINT) AS tax_year, pin10, class, township_code, nbhd_code,
                   tax_code, zip_code, TRY_CAST(lon AS DOUBLE) lon, TRY_CAST(lat AS DOUBLE) lat,
                   census_tract_geoid, census_place_geoid, census_block_group_geoid, census_county_subdivision_geoid
            FROM {src('universe')}),
        t AS (SELECT pin, CAST(year AS SMALLINT) AS tax_year, class, tax_code_num FROM {ppin})
        SELECT coalesce(u.pin, t.pin) AS pin, coalesce(u.tax_year, t.tax_year) AS tax_year,
               coalesce(t.tax_code_num, u.tax_code) AS tax_code, coalesce(u.class, t.class) AS class,
               coalesce(u.township_code, substr(coalesce(t.tax_code_num, u.tax_code), 1, 2)) AS township_code,
               u.census_tract_geoid AS tract_geo_id, u.census_place_geoid AS place_geo_id,
               left(u.zip_code, 5) AS zip, NULL::INTEGER AS load_id,
               coalesce(u.pin10, substr(t.pin, 1, 10)) AS pin10, u.nbhd_code, u.lon, u.lat,
               u.census_block_group_geoid AS block_group_geo_id, u.census_county_subdivision_geoid AS cousub_geo_id,
               NULL::INTEGER AS muni_jur_id, NULL::INTEGER AS township_jur_id,
               CASE WHEN u.pin IS NULL THEN 'ptaxsim' WHEN t.pin IS NULL THEN 'universe' ELSE 'both' END AS source
        FROM u FULL JOIN t ON u.pin = t.pin AND u.tax_year = t.tax_year""")
    # municipality / township that levies on the PIN's tax code (latest PTAXSIM year for 2026)
    con.execute("""CREATE TEMP TABLE tca AS
        SELECT tax_code, tax_year, max(jur_id) FILTER (WHERE jur_type='municipality') AS muni,
               max(jur_id) FILTER (WHERE jur_type='township') AS twp
        FROM s.spine.tax_code_agency JOIN s.spine.jurisdiction USING (jur_id) GROUP BY ALL""")
    con.execute("""UPDATE spine.parcel p SET muni_jur_id = tca.muni, township_jur_id = tca.twp FROM tca
                   WHERE tca.tax_code = p.tax_code
                     AND tca.tax_year = least(p.tax_year, (SELECT max(tax_year) FROM tca))""")

    # ---------------- assessments: three CCAO/BOR stages + Clerk's final AV from PTAXSIM
    con.execute(f"""CREATE TABLE fact.parcel_assessment AS
        WITH v AS (SELECT pin, CAST(CAST(year AS DOUBLE) AS SMALLINT) y, * EXCLUDE (pin, year) FROM {src('values')})
        SELECT pin, y AS tax_year, 'mailed' AS stage, TRY_CAST(mailed_land AS DOUBLE) land_av,
               TRY_CAST(mailed_bldg AS DOUBLE) bldg_av, TRY_CAST(mailed_tot AS DOUBLE) total_av, NULL::INTEGER load_id
        FROM v WHERE mailed_tot IS NOT NULL
        UNION ALL SELECT pin, y, 'assessor_certified', TRY_CAST(certified_land AS DOUBLE), TRY_CAST(certified_bldg AS DOUBLE),
               TRY_CAST(certified_tot AS DOUBLE), NULL FROM v WHERE certified_tot IS NOT NULL
        UNION ALL SELECT pin, y, 'bor_certified', TRY_CAST(board_land AS DOUBLE), TRY_CAST(board_bldg AS DOUBLE),
               TRY_CAST(board_tot AS DOUBLE), NULL FROM v WHERE board_tot IS NOT NULL
        UNION ALL SELECT pin, CAST(year AS SMALLINT), 'clerk', NULL, NULL, av_clerk, NULL FROM {ppin}""")

    # ---------------- tax bills and exemptions (PTAXSIM)
    exe = [r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {ppin}").fetchall() if r[0].startswith("exe_")]
    con.execute(f"""CREATE TABLE fact.parcel_tax_bill AS
        SELECT p.pin, CAST(p.year AS SMALLINT) AS tax_year, p.tax_code_num AS tax_code, p.class,
               p.av_mailed, p.av_certified, p.av_board, p.av_clerk, e.eq_factor_final AS eq_factor,
               round(p.av_clerk * e.eq_factor_final) AS eav,
               {' + '.join(exe)} AS exe_total,
               greatest(round(p.av_clerk * e.eq_factor_final) - ({' + '.join(exe)}), 0) AS taxable_eav,
               p.tax_bill_total,
               (SELECT max(tax_code_rate) FROM s.staging.ptaxsim_tax_code tc
                 WHERE tc.year = p.year AND tc.tax_code_num = p.tax_code_num) AS tax_code_rate,
               EXISTS (SELECT 1 FROM s.staging.ptaxsim_tif_distribution d
                       WHERE d.year = p.year AND d.tax_code_num = p.tax_code_num) AS in_tif
        FROM {ppin} p JOIN s.staging.ptaxsim_eq_factor e ON e.year = p.year""")
    con.execute(f"""CREATE TABLE fact.parcel_exemption AS
        SELECT pin, CAST(year AS SMALLINT) AS tax_year, replace(exemption_type, 'exe_', '') AS exemption_type,
               eav_amount
        FROM (UNPIVOT (SELECT pin, year, {', '.join(exe)} FROM {ppin})
              ON {', '.join(exe)} INTO NAME exemption_type VALUE eav_amount)
        WHERE eav_amount > 0""")
    con.execute(f"""CREATE TABLE fact.parcel_tif_distribution AS
        SELECT pin, CAST(year AS SMALLINT) AS tax_year, * EXCLUDE (pin, year)
        FROM read_parquet('{P}/pin_tif_distribution.parquet')""")
    con.execute(f"""CREATE TABLE spine.parcel_geometry AS
        SELECT pin10, start_year, end_year, longitude AS lon, latitude AS lat,
               ST_AsWKB(ST_GeomFromText(geometry)) AS geom_wkb
        FROM read_parquet('{P}/pin_geometry.parquet')""")

    # ---------------- other Assessor / BOR / Treasurer tables (typed copies of the raw files)
    sub = "pin IN (SELECT DISTINCT pin FROM spine.parcel)"
    simple = {  # table: (raw dataset, extra where)
        "fact.parcel_sale": ("sales", None),
        "fact.parcel_res_characteristics": ("res_chars", None),
        "fact.parcel_condo_characteristics": ("condo_chars", None),
        "fact.parcel_exempt_owner": ("exempt_parcels", None),
        "fact.parcel_appeal": ("appeals", None),
        "fact.parcel_bor_appeal": ("bor_appeals", f"tax_year >= '{SINCE}'"),
        "fact.parcel_address": ("addresses", sub),
        "fact.parcel_permit": ("permits", sub),
        "fact.parcel_proximity": ("proximity", "pin10 IN (SELECT DISTINCT pin10 FROM spine.parcel)"),
        "fact.parcel_commercial_valuation": ("commercial_valuation", None),
    }
    for table, (ds, where) in simple.items():
        if not (A / ds).exists():
            print("skip (not downloaded):", ds)
            continue
        con.execute(f"CREATE OR REPLACE TEMP VIEW raw_v AS SELECT * FROM {src(ds)}" + (f" WHERE {where}" if where else ""))
        con.execute(f"CREATE TABLE {table} AS SELECT {typed_select(con, 'raw_v')} FROM raw_v")
        print(table, con.execute(f"SELECT count(*) FROM {table}").fetchone()[0], flush=True)

    # Treasurer annual and scavenger tax sales (bulk files stop at the 2015/2016 sales)
    con.execute(f"""CREATE TABLE fact.parcel_tax_sale AS
        SELECT {norm_pin()} AS pin, CAST(tax_sale_year AS SMALLINT) AS tax_sale_year, 'annual' AS sale_type,
               NULL::SMALLINT AS from_year, NULL::SMALLINT AS to_year, classification AS class, township_name,
               sold_at_sale::BOOLEAN AS sold, TRY_CAST(total_tax_and_penalty_amount_offered AS DOUBLE) AS amount_offered,
               TRY_CAST(total_amount_paid AS DOUBLE) AS amount_paid, TRY_CAST(winning_bid_percent AS DOUBLE) AS winning_bid_pct,
               buyer_name
        FROM {src('treasurer_annual_tax_sale')}
        UNION ALL
        SELECT {norm_pin()}, CAST(tax_sale_year AS SMALLINT), 'scavenger', TRY_CAST(from_year AS SMALLINT),
               TRY_CAST(to_year AS SMALLINT), NULL, township, sold_at_sale::BOOLEAN, NULL,
               TRY_CAST(total_amount_paid AS DOUBLE), NULL, buyer_name
        FROM {src('treasurer_scavenger_sale')}""")
    con.execute(f"DELETE FROM fact.parcel_tax_sale WHERE pin NOT IN (SELECT DISTINCT pin FROM spine.parcel)")

    # ---------------- provenance rows (written to the shared meta.source_load at publish)
    con.execute("CREATE TABLE meta.pending_load (dataset VARCHAR, publisher VARCHAR, url VARCHAR, row_count BIGINT, staging_table VARCHAR, notes VARCHAR)")
    loads = [
        ("ccao_parcel_universe", "Cook County Assessor", SOCRATA.format("nj4t-kc8j"), "spine.parcel"),
        ("ccao_assessed_values", "Cook County Assessor", SOCRATA.format("uzyt-m557"), "fact.parcel_assessment"),
        ("ptaxsim_pin_2025.0.0", "Cook County Assessor (PTAXSIM)", PTAXSIM_URL, "fact.parcel_tax_bill"),
        ("ptaxsim_pin_geometry_2025.0.0", "Cook County Assessor (PTAXSIM)", PTAXSIM_URL, "spine.parcel_geometry"),
        ("ccao_parcel_sales", "Cook County Assessor", SOCRATA.format("wvhk-k5uv"), "fact.parcel_sale"),
        ("ccao_res_characteristics", "Cook County Assessor", SOCRATA.format("x54s-btds"), "fact.parcel_res_characteristics"),
        ("ccao_condo_characteristics", "Cook County Assessor", SOCRATA.format("3r7i-mrz4"), "fact.parcel_condo_characteristics"),
        ("ccao_parcel_addresses", "Cook County Assessor", SOCRATA.format("3723-97qp"), "fact.parcel_address"),
        ("ccao_exempt_parcels", "Cook County Assessor", SOCRATA.format("vgzx-68gb"), "fact.parcel_exempt_owner"),
        ("ccao_appeals", "Cook County Assessor", SOCRATA.format("y282-6ig3"), "fact.parcel_appeal"),
        ("ccao_permits", "Cook County Assessor", SOCRATA.format("6yjf-dfxs"), "fact.parcel_permit"),
        ("ccao_parcel_proximity", "Cook County Assessor", SOCRATA.format("ydue-e5u3"), "fact.parcel_proximity"),
        ("ccao_commercial_valuation", "Cook County Assessor", SOCRATA.format("csik-bsws"), "fact.parcel_commercial_valuation"),
        ("bor_appeal_decisions", "Cook County Board of Review", SOCRATA.format("7pny-nedm"), "fact.parcel_bor_appeal"),
        ("treasurer_tax_sales", "Cook County Treasurer", SOCRATA.format("55ju-2fs9") + " ; " + SOCRATA.format("ydgz-vkrp"), "fact.parcel_tax_sale"),
    ]
    for ds, pub, url, tbl in loads:
        if con.execute(f"SELECT count(*) FROM duckdb_tables() WHERE schema_name||'.'||table_name = '{tbl}'").fetchone()[0]:
            n = con.execute(f"SELECT count(*) FROM {tbl}").fetchone()[0]
            con.execute("INSERT INTO meta.pending_load VALUES (?,?,?,?,?,?)",
                        [ds, pub, url, n, tbl, f"suburban Cook (township codes < 70), tax years {SINCE}+"])
    for r in con.execute("SELECT staging_table, row_count FROM meta.pending_load").fetchall():
        print(r)
    con.close()


LOCK = DB_PATH.with_suffix(".duckdb.lock")


def acquire_lock(wait_s: int = 1800) -> None:
    t0 = time.time()
    while True:
        try:
            fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, f"load_pins.py {socket.gethostname()} {time.ctime()}\n".encode())
            os.close(fd)
            return
        except FileExistsError:
            if time.time() - t0 > wait_s:
                raise RuntimeError(f"{LOCK} held: {LOCK.read_text()}") from None
            time.sleep(15)


VIEWS = """
-- Each PIN's bill split by taxing agency: taxable EAV x agency rate; in TIF tax codes the TIF's
-- distribution share of every agency's extension goes to the TIF instead (PTAXSIM's method).
-- PTAXSIM leaves tax_code_distribution_pct empty from 2024; it equals revenue / extension (checked 2015-2023).
CREATE OR REPLACE VIEW fact.v_parcel_bill_agency AS
WITH tif AS (
    SELECT year, tax_code_num, agency_num AS tif_agency_num,
           coalesce(tax_code_distribution_pct,
                    100.0 * tax_code_revenue / nullif(tax_code_eav * tax_code_rate / 100, 0),
                    greatest(0, least(100, 100.0 * (tax_code_eav - tax_code_frozen_eav) / nullif(tax_code_eav, 0)))) AS pct
    FROM staging.ptaxsim_tif_distribution)
SELECT b.pin, b.tax_year, b.tax_code, tc.agency_num, ji.jur_id,
       b.taxable_eav * tc.agency_rate / 100 AS agency_tax_gross,
       b.taxable_eav * tc.agency_rate / 100 * (1 - coalesce(t.pct, 0) / 100) AS agency_tax_final,
       b.taxable_eav * tc.agency_rate / 100 * coalesce(t.pct, 0) / 100 AS to_tif,
       t.tif_agency_num
FROM fact.parcel_tax_bill b
JOIN staging.ptaxsim_tax_code tc ON tc.year = b.tax_year AND tc.tax_code_num = b.tax_code
LEFT JOIN tif t ON t.year = b.tax_year AND t.tax_code_num = b.tax_code
LEFT JOIN spine.jurisdiction_identifier ji ON ji.id_system = 'clerk_agency' AND ji.id_value = tc.agency_num;

-- One row per PIN-year with the main facts side by side.
CREATE OR REPLACE VIEW fact.v_parcel_year AS
SELECT p.pin, p.tax_year, p.class, p.tax_code, p.township_code, p.nbhd_code, j.name AS municipality,
       p.place_geo_id, p.tract_geo_id, p.zip, p.lon, p.lat,
       a.total_av AS av_bor, b.av_clerk, b.eav, b.exe_total, b.taxable_eav, b.tax_bill_total, b.tax_code_rate, b.in_tif,
       ad.prop_address_full AS address, ad.prop_address_city_name AS city, ad.mail_address_name AS taxpayer_name
FROM spine.parcel p
LEFT JOIN spine.jurisdiction j ON j.jur_id = p.muni_jur_id
LEFT JOIN fact.parcel_assessment a ON a.pin = p.pin AND a.tax_year = p.tax_year AND a.stage = 'bor_certified'
LEFT JOIN fact.parcel_tax_bill b ON b.pin = p.pin AND b.tax_year = p.tax_year
LEFT JOIN fact.parcel_address ad ON ad.pin = p.pin AND ad.year = p.tax_year;
"""


PARCELS = DB_PATH.parent / "parcels"
SORT = {"fact.parcel_proximity": "pin10, year", "spine.parcel_geometry": "pin10, start_year",
        "fact.parcel_commercial_valuation": "keypin, year", "fact.parcel_tax_sale": "pin, tax_sale_year"}


def publish(work: Path, only: set[str] | None = None) -> None:
    """Write each built table to parcels/<schema>.<table>.parquet, then (holding the lock) point views
    in the shared DB at them. Parquet keeps the shared DB small (~5 GB as DuckDB tables vs ~1 GB here)."""
    src_con = duckdb.connect(str(work), read_only=True)
    src_con.execute("SET threads=4")
    tables = [f"{s}.{t}" for s, t in src_con.execute(
        "SELECT schema_name, table_name FROM duckdb_tables() WHERE schema_name <> 'meta'").fetchall()]
    if only:
        tables = [t for t in tables if t in only]
    PARCELS.mkdir(exist_ok=True)
    for t in tables:
        cols = [r[0] for r in src_con.execute(f"DESCRIBE {t}").fetchall()]
        order = SORT.get(t) or ("pin, " + ("tax_year" if "tax_year" in cols else "year" if "year" in cols else "pin"))
        sel = "* EXCLUDE (load_id)" if "load_id" in cols else "*"
        dest = PARCELS / f"{t}.parquet"
        src_con.execute(f"""COPY (SELECT {sel} FROM {t} ORDER BY {order}) TO '{dest}.tmp'
                            (FORMAT parquet, COMPRESSION zstd, COMPRESSION_LEVEL 9, ROW_GROUP_SIZE 500000)""")
        os.replace(f"{dest}.tmp", dest)
        print("wrote", dest.name, round(dest.stat().st_size / 1e6), "MB", flush=True)
    pending = src_con.execute("SELECT * FROM meta.pending_load").fetchall()
    src_con.close()

    acquire_lock()
    try:
        con = duckdb.connect(str(DB_PATH))
        for f in sorted(SQL_DIR.glob("*.sql")):
            con.execute(f.read_text())
        con.execute("BEGIN")
        for t in tables:
            kind = con.execute("SELECT table_name FROM duckdb_tables() WHERE schema_name||'.'||table_name = ?", [t]).fetchone()
            if kind:  # the empty placeholder tables from 001_schema.sql
                con.execute(f"DROP TABLE {t}")
            con.execute(f"CREATE OR REPLACE VIEW {t} AS SELECT * FROM read_parquet('{PARCELS / (t + '.parquet')}')")
        for ds, pub, url, n, tbl, notes in pending:
            if only and tbl not in only:
                continue
            con.execute("""INSERT INTO meta.source_load (dataset, publisher, url, license, row_count, staging_table, notes)
                           VALUES (?,?,?,?,?,?,?)""", [ds, pub, url, "Public record", n, tbl,
                                                      notes + f"; stored as parcels/{tbl}.parquet (view)"])
        con.execute(VIEWS)
        con.execute("COMMIT")
        con.execute("CHECKPOINT")
        con.close()
    finally:
        LOCK.unlink(missing_ok=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ptaxsim-db", type=Path)
    ap.add_argument("--work", type=Path, default=Path("/tmp/pins.duckdb"))
    ap.add_argument("--publish", action="store_true")
    ap.add_argument("--tables", help="comma-separated schema.table list to publish (default: all built tables)")
    a = ap.parse_args()
    if a.publish:
        publish(a.work, set(a.tables.split(",")) if a.tables else None)
    else:
        build(a.ptaxsim_db, a.work)

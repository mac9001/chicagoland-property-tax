"""Shared helpers: database connection, polite downloads, staging copies, provenance rows."""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

import duckdb

ROOT = Path(os.environ.get("CHI_DATA_ROOT", Path(__file__).resolve().parent.parent))
# CHI_DB_PATH lets a thread build in a local copy and merge into the shared file in one short window.
DB_PATH = Path(os.environ.get("CHI_DB_PATH", ROOT / "chicagoland.duckdb"))
RAW_DIR = ROOT / "raw"
SQL_DIR = ROOT / "sql"
USER_AGENT = "chicagoland-public-data-loader/0.1"

CHICAGO_PLACE = "1714000"  # excluded from scope
COOK_GEOID = "17031"


def connect() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(str(DB_PATH))
    for f in sorted(SQL_DIR.glob("*.sql")):
        con.execute(f.read_text())
    return con


def fetch(url: str, params: dict | None = None, dest_name: str | None = None, retries: int = 4) -> Path:
    """Download url to raw/<dest_name>; returns path. Retries with backoff."""
    if params:
        url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(params, safe=":*,() ")
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    dest = RAW_DIR / (dest_name or re.sub(r"[^A-Za-z0-9._-]+", "_", url)[-150:])
    delay = 2
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=120) as r:
                dest.write_bytes(r.read())
            return dest
        except Exception as e:  # noqa: BLE001
            if attempt == retries - 1:
                raise RuntimeError(f"download failed: {url}: {e}") from e
            time.sleep(delay)
            delay *= 2
    raise AssertionError("unreachable")


def fetch_json(url: str, params: dict | None = None, dest_name: str | None = None):
    return json.loads(fetch(url, params, dest_name).read_text())


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def record_load(con, *, dataset, publisher, url, path: Path | None, staging_table, row_count,
                license=None, notes=None) -> int:
    return con.execute(
        """INSERT INTO meta.source_load
           (dataset, publisher, url, license, sha256, row_count, staging_table, notes)
           VALUES (?,?,?,?,?,?,?,?) RETURNING load_id""",
        [dataset, publisher, url, license, sha256(path) if path else None,
         row_count, staging_table, notes],
    ).fetchone()[0]


# ---------------------------------------------------------------- name matching
_PREFIX = re.compile(r"^(THE\s+)?(VILLAGE|CITY|TOWN|TOWNSHIP|TWP)\s+(OF\s+)?")
_SUFFIX = re.compile(
    r"\s+(VILLAGE|CITY|TOWN|TOWNSHIP|TWP|CDP|BORO|MUNICIPALITY|VLG)(\s*\(.*\))?$"
)


def short_name(name: str) -> str:
    """Normalize a government name for matching: 'Village of Oak Park' / 'Oak Park village' -> 'OAK PARK'."""
    s = name.upper().replace("&", " AND ").replace(".", "")
    s = re.sub(r",.*$", "", s)                    # drop ', Illinois' / ', Cook County'
    s = _PREFIX.sub("", s)
    s = _SUFFIX.sub("", s)
    s = re.sub(r"\bSAINT\b", "ST", s)
    s = re.sub(r"\bMOUNT\b", "MT", s)
    s = re.sub(r"\bHEIGHTS\b", "HTS", s)
    s = re.sub(r"[^A-Z0-9 ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


# ---------------------------------------------------------------- jurisdictions shared across sources
def find_or_create_jurisdiction(con, *, name: str, jur_type: str, id_system: str, id_value: str,
                                in_scope: bool = True, match_types: tuple[str, ...] | None = None) -> tuple[int, str]:
    """Return (jur_id, how) for a unit known to a source.

    Order: the source's own identifier; then one existing jurisdiction with the same short name
    and type (so the Clerk, Comptroller and IDOR all land on one row per municipality); else a new row.
    how is 'identifier', 'name' or 'created'.
    """
    row = con.execute("""SELECT jur_id FROM spine.jurisdiction_identifier
                         WHERE id_system=? AND id_value=?""", [id_system, id_value]).fetchone()
    if row:
        return row[0], "identifier"
    sn = short_name(name)
    types = list(match_types or (jur_type,))
    hits = con.execute(
        f"""SELECT jur_id FROM spine.jurisdiction
            WHERE replace(short_name, ' ', '')=replace(?, ' ', '') AND jur_type IN ({','.join('?' * len(types))})""",
        [sn, *types]).fetchall()   # space-blind: 'HAZELCREST' (Clerk) == 'HAZEL CREST' (Comptroller)
    if len(hits) == 1:
        jur_id, how = hits[0][0], "name"
    else:
        jur_id = con.execute("""INSERT INTO spine.jurisdiction (name, short_name, jur_type, in_scope)
                                VALUES (?,?,?,?) RETURNING jur_id""",
                             [name, sn, jur_type, in_scope]).fetchone()[0]
        how = "created"
    con.execute("""INSERT OR REPLACE INTO spine.jurisdiction_identifier
                   (jur_id, id_system, id_value, match_method, match_score)
                   VALUES (?,?,?,?,?)""",
                [jur_id, id_system, id_value, "exact" if how != "name" else "name_exact", 1.0])
    return jur_id, how

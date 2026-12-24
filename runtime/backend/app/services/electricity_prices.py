"""Provincial electricity prices are SQL rows, not vector hits.

The seed file holds no live unverified tariff. Callers insert rows that already
cite a source URL, an effective date and a retrieval date. Empty results stay empty.
Verified policy rows from data/verified_tariffs.json may be loaded for disclosure.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS electricity_prices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    province TEXT NOT NULL,
    year INTEGER NOT NULL,
    month INTEGER NOT NULL,
    price_yuan_per_kwh REAL NOT NULL,
    source_url TEXT NOT NULL,
    effective_date TEXT NOT NULL,
    retrieved_at TEXT NOT NULL,
    license_note TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS provincial_tou_policies (
    province TEXT PRIMARY KEY,
    verification_status TEXT NOT NULL,
    source_url TEXT NOT NULL,
    source_title TEXT NOT NULL,
    as_of TEXT,
    effective_date TEXT,
    tou_status TEXT NOT NULL,
    coal_benchmark_price REAL,
    peak_price REAL,
    flat_price REAL,
    valley_price REAL,
    deep_valley_price REAL,
    peaks_json TEXT,
    flats_json TEXT,
    valleys_json TEXT,
    deep_valleys_json TEXT,
    note TEXT
);
"""

SEED_PATH = Path(__file__).resolve().parents[2] / "data" / "verified_tariffs.json"


def connect(path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def insert_price(conn: sqlite3.Connection, row: dict) -> None:
    required = ("province", "year", "month", "price_yuan_per_kwh", "source_url", "effective_date", "retrieved_at", "license_note")
    missing = [key for key in required if row.get(key) in (None, "")]
    if missing:
        raise ValueError("missing " + ",".join(missing))
    conn.execute(
        """INSERT INTO electricity_prices
           (province, year, month, price_yuan_per_kwh, source_url, effective_date, retrieved_at, license_note)
           VALUES (:province, :year, :month, :price_yuan_per_kwh, :source_url, :effective_date, :retrieved_at, :license_note)""",
        row,
    )
    conn.commit()


def query_prices(conn: sqlite3.Connection, province: str, year: int, month: int) -> list[dict]:
    rows = conn.execute(
        """SELECT province, year, month, price_yuan_per_kwh, source_url, effective_date, retrieved_at, license_note
           FROM electricity_prices WHERE province = ? AND year = ? AND month = ? ORDER BY effective_date DESC""",
        (province, year, month),
    ).fetchall()
    return [dict(row) for row in rows]


def load_verified_tariff_seed(path: str | Path | None = None) -> dict:
    seed = Path(path) if path else SEED_PATH
    if not seed.exists():
        return {"loaded": False, "rows": [], "note": "尚未载入已核验电价库。"}
    payload = json.loads(seed.read_text(encoding="utf-8"))
    rows = payload.get("rows") if isinstance(payload, dict) else []
    return {
        "loaded": bool(payload.get("loaded")) and bool(rows),
        "note": payload.get("note") or "",
        "rows": rows if isinstance(rows, list) else [],
    }


def upsert_policy(conn: sqlite3.Connection, row: dict) -> None:
    status = str(row.get("verification_status") or row.get("verificationStatus") or "")
    source_url = str(row.get("source_url") or row.get("sourceUrl") or "")
    if status == "verified" and not source_url.startswith(("http://", "https://")):
        raise ValueError("已核验条目必须带官方来源链接")
    conn.execute(
        """INSERT INTO provincial_tou_policies (
               province, verification_status, source_url, source_title, as_of, effective_date, tou_status,
               coal_benchmark_price, peak_price, flat_price, valley_price, deep_valley_price,
               peaks_json, flats_json, valleys_json, deep_valleys_json, note
           ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(province) DO UPDATE SET
               verification_status=excluded.verification_status,
               source_url=excluded.source_url,
               source_title=excluded.source_title,
               as_of=excluded.as_of,
               effective_date=excluded.effective_date,
               tou_status=excluded.tou_status,
               coal_benchmark_price=excluded.coal_benchmark_price,
               peak_price=excluded.peak_price,
               flat_price=excluded.flat_price,
               valley_price=excluded.valley_price,
               deep_valley_price=excluded.deep_valley_price,
               peaks_json=excluded.peaks_json,
               flats_json=excluded.flats_json,
               valleys_json=excluded.valleys_json,
               deep_valleys_json=excluded.deep_valleys_json,
               note=excluded.note
        """,
        (
            row.get("province"),
            status or "待审核",
            source_url,
            str(row.get("source_title") or row.get("sourceTitle") or ""),
            row.get("as_of") or row.get("asOf"),
            row.get("effective_date") or row.get("effectiveDate"),
            row.get("tou_status") or row.get("touStatus") or "fixed",
            row.get("coal_benchmark_price") if row.get("coal_benchmark_price") is not None else row.get("coalBenchmarkPrice"),
            row.get("peak_price") if row.get("peak_price") is not None else row.get("peak"),
            row.get("flat_price") if row.get("flat_price") is not None else row.get("flat"),
            row.get("valley_price") if row.get("valley_price") is not None else row.get("valley"),
            row.get("deep_valley_price") if row.get("deep_valley_price") is not None else row.get("deepValley"),
            json.dumps(row.get("peaks") or [], ensure_ascii=False),
            json.dumps(row.get("flats") or [], ensure_ascii=False),
            json.dumps(row.get("valleys") or [], ensure_ascii=False),
            json.dumps(row.get("deep_valleys") or row.get("deepValleys") or [], ensure_ascii=False),
            row.get("note"),
        ),
    )
    conn.commit()


def load_seed_into_db(conn: sqlite3.Connection, path: str | Path | None = None) -> int:
    payload = load_verified_tariff_seed(path)
    count = 0
    for row in payload["rows"]:
        upsert_policy(conn, row)
        count += 1
    return count


def query_policy(conn: sqlite3.Connection, province: str) -> dict | None:
    row = conn.execute("SELECT * FROM provincial_tou_policies WHERE province = ?", (province,)).fetchone()
    if not row:
        return None
    item = dict(row)
    for key in ("peaks_json", "flats_json", "valleys_json", "deep_valleys_json"):
        item[key.replace("_json", "")] = json.loads(item.pop(key) or "[]")
    item["usable_as_default"] = (
        item.get("verification_status") == "verified"
        and bool(item.get("source_url"))
        and item.get("peak_price") is not None
        and item.get("flat_price") is not None
        and item.get("valley_price") is not None
    )
    return item


def list_policies(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute("SELECT province FROM provincial_tou_policies ORDER BY province").fetchall()
    return [query_policy(conn, row["province"]) for row in rows]

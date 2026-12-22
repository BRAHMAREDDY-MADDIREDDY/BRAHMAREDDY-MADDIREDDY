"""Load synthetic fleet snapshots and issue a deterministic SQL anomaly report."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re
import sqlite3

BASE = Path(__file__).resolve().parent
MONTH = re.compile(r"[0-9]{4}-(0[1-9]|1[0-2])")
COLUMNS = {
    "customers": ("customer_id",),
    "assets": ("device_id", "sim_id", "customer_id"),
    "sims": ("sim_id", "customer_id", "active"),
    "invoices": ("invoice_line_id", "billing_month", "device_id", "customer_id", "amount_cents"),
}


def read_table(path, table):
    with path.open(encoding="utf-8", newline="") as stream:
        rows = csv.DictReader(stream)
        if tuple(rows.fieldnames or ()) != COLUMNS[table]:
            raise ValueError(f"{path.name}: expected CSV columns {', '.join(COLUMNS[table])}")
        keys = set()
        for row in rows:
            if None in row or any(cell is None or not cell.strip() for cell in row.values()):
                raise ValueError(f"{path.name}:{rows.line_num}: missing or extra field")
            clean = [row[name].strip() for name in COLUMNS[table]]
            if clean[0] in keys:
                raise ValueError(f"{path.name}:{rows.line_num}: duplicate source identifier {clean[0]}")
            keys.add(clean[0])
            if table == "sims":
                if clean[2] not in {"0", "1"}:
                    raise ValueError(f"{path.name}:{rows.line_num}: active must be 0 or 1")
                clean[2] = int(clean[2])
            if table == "invoices":
                if not MONTH.fullmatch(clean[1]):
                    raise ValueError(f"{path.name}:{rows.line_num}: invalid billing month")
                if not re.fullmatch(r"[0-9]{1,12}", clean[4]):
                    raise ValueError(f"{path.name}:{rows.line_num}: expected integer cents")
                clean[4] = int(clean[4])
            yield tuple(clean)


def reconcile(data_dir, month):
    if not MONTH.fullmatch(month):
        raise ValueError("billing month must be YYYY-MM")
    # Table names and counts are fixed by local program code, not user input.
    with sqlite3.connect(":memory:") as db:
        db.row_factory = sqlite3.Row
        db.executescript((BASE / "schema.sql").read_text(encoding="utf-8"))
        for table, columns in COLUMNS.items():
            placeholders = ",".join("?" for _ in columns)
            db.executemany(f"INSERT INTO {table} VALUES ({placeholders})",
                           read_table(data_dir / f"{table}.csv", table))
        query = (BASE / "anomalies.sql").read_text(encoding="utf-8")
        rows = [dict(row) for row in db.execute(query, {"month": month})]
        totals = dict(sorted(Counter(row["rule"] for row in rows).items()))
        clean_count = db.execute("SELECT COUNT(*) FROM assets").fetchone()[0]
        invoices = db.execute("SELECT COUNT(*) FROM invoices WHERE billing_month=?", (month,)).fetchone()[0]
    return {"billing_month": month, "asset_rows": clean_count, "invoice_lines_in_month": invoices,
            "anomaly_count": len(rows), "by_rule": totals, "anomalies": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--month", default="2027-01")
    parser.add_argument("--data-dir", type=Path, default=BASE / "data")
    args = parser.parse_args()
    try:
        report = reconcile(args.data_dir, args.month)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(2, f"validation error: {exc}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

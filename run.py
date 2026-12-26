"""Rebuild the SQL analysis, aggregate CSVs and figure. No network access."""
import csv
import sqlite3
from pathlib import Path

import workbook
from chart import draw

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "results"


def analyze(records):
    db = sqlite3.connect(":memory:")
    db.execute("PRAGMA temp_store=MEMORY")
    db.execute("""CREATE TABLE lines (
        invoice TEXT NOT NULL, sku TEXT NOT NULL, quantity INTEGER NOT NULL,
        day TEXT NOT NULL, price REAL NOT NULL, customer TEXT, country TEXT NOT NULL
    )""")
    db.executemany("INSERT INTO lines VALUES (?,?,?,?,?,?,?)", records)
    db.executescript((ROOT / "analysis.sql").read_text(encoding="utf-8"))
    return db


def report(db):
    """Only export summaries. Customer IDs and invoice numbers stay in memory."""
    db.row_factory = sqlite3.Row
    grouped = db.execute("""
        SELECT cohort, cohort_status, customers, day14, day30, invoice30,
               round(100.0 * day14 / customers, 2) AS day14_pct,
               round(100.0 * day30 / customers, 2) AS day30_pct,
               round(100.0 * invoice30 / customers, 2) AS invoice30_pct,
               invoice30 - day30 AS additional_same_day_only
        FROM summary ORDER BY cohort""").fetchall()
    audit = db.execute("""
        SELECT reason, count(*) AS lines
        FROM classified GROUP BY reason ORDER BY reason""").fetchall()
    stages = db.execute("""
        SELECT 'input_lines' AS stage, count(*) AS n FROM lines
        UNION ALL SELECT 'input_lines_missing_id', count(*) FROM lines WHERE customer IS NULL
        UNION ALL SELECT 'qualifying_lines', count(*) FROM classified WHERE reason='6_included'
        UNION ALL SELECT 'customer_invoices', count(*) FROM orders
        UNION ALL SELECT 'customer_dates', count(*) FROM days
        UNION ALL SELECT 'customer_ids', count(*) FROM customers
        UNION ALL SELECT 'included_customers', count(*) FROM customers WHERE cohort_status='included'
        UNION ALL SELECT 'included_day30_repeats', sum(repeat30) FROM customers WHERE cohort_status='included'
        UNION ALL SELECT 'multiple_invoices_day0', count(*) FROM customers
            WHERE cohort_status='included' AND first_day_invoices > 1
        UNION ALL SELECT 'multiple_invoices_day0_and_later_day30', count(*) FROM customers
            WHERE cohort_status='included' AND first_day_invoices > 1 AND repeat30=1
        """).fetchall()
    gaps = db.execute("""
        SELECT CASE WHEN repeat30 = 1 THEN gap END AS gap_days,
               count(*) AS customers
        FROM customers WHERE cohort_status = 'included'
        GROUP BY gap_days ORDER BY gap_days IS NULL, gap_days""").fetchall()
    return {"cohorts": grouped, "line_audit": audit, "stages": stages, "gaps": gaps}


def check(db, tables):
    def require(condition, message):
        if not condition:
            raise ValueError(message)

    stage = dict(tables["stages"])
    span = db.execute("SELECT min(day), max(day) FROM lines").fetchone()
    require(tuple(span) == ("2010-12-01", "2011-12-09"), "Unexpected date range")
    require(stage["input_lines"] == 541909, "Unexpected row count")
    require(sum(row["lines"] for row in tables["line_audit"]) == stage["input_lines"],
            "Line counts do not reconcile")
    cohorts = tables["cohorts"]
    require(sum(row["customers"] for row in cohorts[:-1]) == stage["customer_ids"],
            "Customer counts do not reconcile")
    included = [r for r in cohorts[:-1] if r["cohort_status"] == "included"]
    require([r["cohort"] for r in included] == [f"2011-{i:02d}" for i in range(1, 11)],
            "Unexpected eligible months")
    for row in included:
        require(0 <= row["day14"] <= row["day30"] <= row["invoice30"] <= row["customers"],
                f"Inconsistent counts in {row['cohort']}")
    for field in ["customers", "day14", "day30", "invoice30"]:
        require(sum(r[field] for r in included) == cohorts[-1][field],
                f"Pooled {field} does not reconcile")
    extra = stage["multiple_invoices_day0"] - stage["multiple_invoices_day0_and_later_day30"]
    require(extra == cohorts[-1]["additional_same_day_only"], "Invoice overlap does not reconcile")
    gaps = tables["gaps"]
    require(sum(r["customers"] for r in gaps) == cohorts[-1]["customers"] and
            sum(r["customers"] for r in gaps if r["gap_days"] is not None) == cohorts[-1]["day30"],
            "Gap counts do not reconcile")
    # Second calculation: match each first date directly to all qualifying
    # dates in the window. This does not rely on LEAD or the flag columns.
    check_count = db.execute("""
        WITH entry AS (
            SELECT customer, min(purchase_day) AS start FROM orders
            GROUP BY customer HAVING start BETWEEN '2011-01-01' AND '2011-10-31'
        )
        SELECT count(DISTINCT entry.customer)
        FROM entry JOIN orders USING (customer)
        WHERE purchase_day > start AND purchase_day <= date(start,'+30 days')
    """).fetchone()[0]
    require(check_count == stage["included_day30_repeats"], "Date join disagrees with LEAD")


def main():
    workbook.verify()
    db = analyze(workbook.rows())
    tables = report(db)
    check(db, tables)
    db.close()
    OUTPUT.mkdir(exist_ok=True)
    for name, rows in tables.items():
        with (OUTPUT / f"{name}.csv").open("w", newline="", encoding="utf-8") as out:
            writer = csv.writer(out, lineterminator="\n")
            writer.writerow(rows[0].keys())
            writer.writerows(rows)
    draw(tables["cohorts"], OUTPUT / "repeat.svg")
    print("PASS: workbook, date span, row counts, eligible months, pooled totals and date join")
    print(dict(tables["cohorts"][-1]))


if __name__ == "__main__":
    main()

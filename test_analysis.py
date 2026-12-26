"""Small invented records for exercising SQL boundaries. No real customer rows."""
import unittest

from run import analyze


def line(customer, invoice, day, sku="111A", quantity=1, price=1, country="United Kingdom"):
    return (invoice, sku, quantity, day, price, customer, country)


class RetailRules(unittest.TestCase):
    def evaluate(self, lines):
        # Synthetic boundaries reproduce the observation window.
        data = [line("old", "start", "2010-12-01"), *lines,
                line("last", "end", "2011-12-09")]
        db = analyze(data)
        self.addCleanup(db.close)
        return db

    def test_same_invoice_lines_do_not_count_twice(self):
        db = self.evaluate([line("a", "A", "2011-01-01"),
                            line("a", "A", "2011-01-01", sku="222B")])
        self.assertEqual(db.execute("SELECT * FROM summary WHERE cohort='Pooled'").fetchone(),
                         ("Pooled", "included", 1, 0, 0, 0))

    def test_two_invoices_same_day_and_overlap(self):
        db = self.evaluate([line("a", "A", "2011-01-01"),
                            line("a", "B", "2011-01-01"),
                            line("b", "D", "2011-01-01"),
                            line("b", "E", "2011-01-01"),
                            line("b", "F", "2011-01-02")])
        self.assertEqual(db.execute("SELECT * FROM summary WHERE cohort='Pooled'").fetchone(),
                         ("Pooled", "included", 2, 1, 1, 2))

    def test_inclusive_day_limits_and_out_of_order_rows(self):
        data = []
        for key, date in [("a", "2011-01-02"), ("b", "2011-01-15"),
                          ("c", "2011-01-31"), ("d", "2011-02-01")]:
            data.extend([line(key, "B" + key, date), line(key, "A" + key, "2011-01-01")])
        db = self.evaluate(data)
        self.assertEqual(db.execute("SELECT * FROM summary WHERE cohort='Pooled'").fetchone(),
                         ("Pooled", "included", 4, 2, 3, 3))

    def test_excluded_rows_cannot_create_first_visit(self):
        d = "2011-01-01"
        db = self.evaluate([line("a", "A", d, country="France"),
                            line("a", "c1", d), line("a", "B", d, quantity=-1),
                            line("a", "D", d, price=0), line("a", "E", d, sku="POST"),
                            line(None, "F", d), line("a", "G", "2011-01-02")])
        self.assertEqual(db.execute("SELECT first_day FROM customers WHERE customer='a'").fetchone(),
                         ("2011-01-02",))
        self.assertEqual(db.execute("SELECT count(*) FROM customers").fetchone(), (3,))

    def test_opening_month_and_incomplete_follow_up(self):
        db = self.evaluate([line("old", "A", "2011-01-10"),
                            line("a", "B", "2011-10-31"),
                            line("a", "D", "2011-11-30"),
                            line("b", "E", "2011-11-01")])
        rows = db.execute("SELECT cohort, cohort_status, customers, day30 FROM summary ORDER BY cohort")
        self.assertEqual(rows.fetchall(), [
            ("2010-12", "opening", 1, 0), ("2011-10", "included", 1, 1),
            ("2011-11", "incomplete", 1, None), ("2011-12", "incomplete", 1, None),
            ("Pooled", "included", 1, 1)])


if __name__ == "__main__":
    unittest.main()

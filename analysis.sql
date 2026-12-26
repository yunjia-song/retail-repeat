-- Each raw row describes one invoice line. Assign one reason per exclusion,
-- in this order, so the audit totals add back to the source workbook.
CREATE TEMP TABLE classified AS
SELECT *,
       CASE
         WHEN country <> 'United Kingdom' THEN '1_outside_uk'
         WHEN upper(invoice) LIKE 'C%'    THEN '2_cancellation'
         WHEN quantity <= 0 OR price <= 0 THEN '3_nonpositive'
         WHEN sku NOT GLOB '[0-9]*'      THEN '4_non_numeric_start'
         WHEN customer IS NULL           THEN '5_no_customer_id'
         ELSE '6_included'
       END AS reason
FROM lines;

-- Keep one row per UK customer and invoice, using the earliest qualifying line date.
-- Two invoices on a customer's first purchase day remain two separate rows here.
CREATE TEMP TABLE orders AS
SELECT customer, invoice, min(day) AS purchase_day
FROM classified
WHERE reason = '6_included'
GROUP BY customer, invoice;

-- Two invoices on one date may represent a split order. Preserve their
-- count for the sensitivity check, but count this as one shopping day.
CREATE TEMP TABLE days AS
SELECT customer, purchase_day, count(*) AS invoices
FROM orders
GROUP BY customer, purchase_day;

-- LEAD returns the next *different* date because the grain is now one day.
-- Compute first purchase over the whole file BEFORE choosing cohort months.
CREATE TEMP TABLE first_visits AS
WITH sequenced AS (
    SELECT customer, purchase_day, invoices,
           row_number() OVER w AS sequence_no,
           lead(purchase_day) OVER w AS next_day
    FROM days
    WINDOW w AS (PARTITION BY customer ORDER BY purchase_day)
)
SELECT customer, purchase_day AS first_day, invoices AS first_day_invoices,
       substr(purchase_day, 1, 7) AS cohort,
       CAST(julianday(next_day) - julianday(purchase_day) AS INTEGER) AS gap
FROM sequenced
WHERE sequence_no = 1;

-- The final date may be partial. A full month qualifies only if even a
-- month-end buyer had 30 complete calendar days of possible follow-up.
CREATE TEMP TABLE customers AS
WITH bounds AS (
    SELECT min(day) AS file_start, max(day) AS file_end FROM lines
)
SELECT cohort, customer, first_day, gap, first_day_invoices,
       CASE
         WHEN date(first_day, 'start of month', '+1 month', '-1 day', '+30 days')
              >= file_end THEN 'incomplete'
         WHEN cohort = substr(file_start, 1, 7) THEN 'opening'
         ELSE 'included'
       END AS cohort_status,
       CASE WHEN gap BETWEEN 1 AND 14 THEN 1 ELSE 0 END AS repeat14,
       CASE WHEN gap BETWEEN 1 AND 30 THEN 1 ELSE 0 END AS repeat30,
       CASE WHEN first_day_invoices > 1 OR gap BETWEEN 1 AND 30
            THEN 1 ELSE 0 END AS second_invoice30
FROM first_visits CROSS JOIN bounds;

-- The pooled result uses one vote per customer, not an average of percentages.
-- Keep excluded cohort sizes visible but suppress censored estimates.
CREATE TEMP TABLE summary AS
WITH expanded AS (
    SELECT cohort, cohort_status, repeat14, repeat30, second_invoice30
    FROM customers
    UNION ALL
    SELECT 'Pooled', 'included', repeat14, repeat30, second_invoice30
    FROM customers WHERE cohort_status = 'included'
)
SELECT cohort, cohort_status, count(*) AS customers,
       CASE WHEN cohort_status <> 'incomplete' THEN sum(repeat14) END AS day14,
       CASE WHEN cohort_status <> 'incomplete' THEN sum(repeat30) END AS day30,
       CASE WHEN cohort_status <> 'incomplete' THEN sum(second_invoice30) END AS invoice30
FROM expanded
GROUP BY cohort, cohort_status;

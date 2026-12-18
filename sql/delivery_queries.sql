-- Supplier Lead Time and Delivery Performance: SQL checks
-- Database: SQLite (data/shipments.db, created by src/lead_time_analysis.py)
-- Table: shipments (one row per cleaned shipment line)
--
-- Run:  sqlite3 data/shipments.db < sql/delivery_queries.sql
-- or open the .db file in DB Browser for SQLite and run each query.
-- OnTime, Late and HasLeadTime are stored as 1 (true) or 0 (false).


-- 1. Lines, vendors and countries
SELECT
    COUNT(*) AS lines,
    COUNT(DISTINCT Vendor) AS vendor_names,
    COUNT(DISTINCT Country) AS countries
FROM shipments;


-- 2. Overall on time percent
SELECT
    COUNT(*) AS lines,
    SUM(Late) AS late_lines,
    ROUND(100.0 * SUM(OnTime) / COUNT(*), 2) AS on_time_pct
FROM shipments;


-- 3. On time by how the line was fulfilled (direct from vendor or from SCMS warehouse)
SELECT
    "Fulfill Via",
    COUNT(*) AS lines,
    SUM(Late) AS late_lines,
    ROUND(100.0 * SUM(OnTime) / COUNT(*), 2) AS on_time_pct
FROM shipments
GROUP BY "Fulfill Via";


-- 4. Vendors that cause the most late lines (warehouse left out)
SELECT
    Vendor,
    COUNT(*) AS lines,
    SUM(Late) AS late_lines,
    ROUND(100.0 * SUM(Late) / COUNT(*), 1) AS late_rate_pct
FROM shipments
WHERE Vendor <> 'SCMS from RDC'
GROUP BY Vendor
ORDER BY late_lines DESC, lines DESC
LIMIT 10;


-- 5. Average lead time by shipment mode
-- (SQLite has no MEDIAN function, so the median and 90th percentile
--  are calculated in the Python script. This is just a quick check.)
SELECT
    "Shipment Mode",
    COUNT(*) AS lines,
    ROUND(AVG(LeadTimeDays), 1) AS avg_lead_time_days,
    MIN(LeadTimeDays) AS min_days,
    MAX(LeadTimeDays) AS max_days
FROM shipments
WHERE HasLeadTime = 1
GROUP BY "Shipment Mode"
ORDER BY lines DESC;

"""
EGX Automated Market Dashboards - Step 2: Clean
Rebuilds dbo.clean_prices from the raw prices in SQL Server and recreates
the analysis view dbo.v_prices_analysis.

Cleaning rules applied in SQL:
- Standardized types for prices (DECIMAL) and volume (BIGINT)
- Data-quality flags: high < low, open/close outside the high-low range,
  and single-day price jumps above 30%
- No-trade days (zero volume) flagged and excluded from the analysis view

Note: replace YOUR_SERVER below with your own SQL Server instance name.
Authentication is Windows Authentication (trusted connection) - no password in code.
"""

import sys

import pyodbc

SERVER_NAME = "YOUR_SERVER"  # replace with your SQL Server instance name
DATABASE_NAME = "EGX_Analytics"

BATCH_1 = """
DROP VIEW  IF EXISTS dbo.v_prices_analysis;
DROP TABLE IF EXISTS dbo.clean_prices;

WITH base AS (
    SELECT
        symbol,
        [Date]                              AS trade_date,
        CAST([Open]  AS DECIMAL(18,6))      AS open_price,
        CAST([High]  AS DECIMAL(18,6))      AS high_price,
        CAST([Low]   AS DECIMAL(18,6))      AS low_price,
        CAST([Close] AS DECIMAL(18,6))      AS close_price,
        CAST(Volume  AS BIGINT)             AS volume,
        CASE WHEN Volume = 0 THEN 1 ELSE 0 END AS is_no_trade
    FROM dbo.raw_prices
    WHERE [Close] IS NOT NULL
),
lagged AS (
    SELECT *,
           LAG(close_price) OVER (PARTITION BY symbol ORDER BY trade_date) AS prev_close,
           LAG(trade_date)  OVER (PARTITION BY symbol ORDER BY trade_date) AS prev_date
    FROM base
)
SELECT
    symbol,
    trade_date,
    open_price,
    high_price,
    low_price,
    close_price,
    volume,
    is_no_trade,
    CAST(CASE WHEN high_price < low_price THEN 1 ELSE 0 END AS BIT) AS flag_high_lt_low,
    CAST(CASE WHEN open_price  > high_price OR open_price  < low_price THEN 1 ELSE 0 END AS BIT) AS flag_open_suspect,
    CAST(CASE WHEN close_price > high_price OR close_price < low_price THEN 1 ELSE 0 END AS BIT) AS flag_close_suspect,
    CAST(CASE WHEN prev_close > 0
               AND is_no_trade = 0
               AND DATEDIFF(day, prev_date, trade_date) <= 10
               AND ABS(close_price / prev_close - 1) > 0.30
              THEN 1 ELSE 0 END AS BIT) AS flag_price_jump
INTO dbo.clean_prices
FROM lagged;
"""

BATCH_2 = """
CREATE VIEW dbo.v_prices_analysis AS
SELECT
    symbol,
    trade_date,
    open_price,
    high_price,
    low_price,
    close_price,
    volume,
    flag_open_suspect,
    flag_price_jump
FROM dbo.clean_prices
WHERE is_no_trade        = 0
  AND flag_high_lt_low   = 0
  AND flag_close_suspect = 0;
"""

drivers = [x for x in pyodbc.drivers() if "SQL Server" in x]
if not drivers:
    print("Error: No SQL Server ODBC driver found!")
    sys.exit(1)
driver = drivers[-1]

conn_str = (
    f"DRIVER={{{driver}}};SERVER={SERVER_NAME};DATABASE={DATABASE_NAME};"
    "Trusted_Connection=yes;TrustServerCertificate=yes;"
)

try:
    conn = pyodbc.connect(conn_str, autocommit=True)
    conn.timeout = 0  # no time limit, the rebuild can take a while
    cursor = conn.cursor()
    print("Connected to SQL Server.")

    print("Rebuilding clean_prices...")
    cursor.execute(BATCH_1)
    while cursor.nextset():
        pass

    print("Recreating view v_prices_analysis...")
    cursor.execute(BATCH_2)

    cursor.execute("SELECT COUNT(*), MAX(trade_date) FROM dbo.clean_prices")
    count, max_date = cursor.fetchone()
    print(f"Done. clean_prices rows: {count} | last trade date: {max_date}")

    cursor.close()
    conn.close()
except Exception as e:
    print(f"Cleaning failed: {e}")
    sys.exit(1)

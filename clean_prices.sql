-- ============================================================
-- EGX Automated Market Dashboards - Data Cleaning (T-SQL)
-- Database: EGX_Analytics (SQL Server)
--
-- Rebuilds dbo.clean_prices from dbo.raw_prices and recreates
-- the analysis view dbo.v_prices_analysis.
-- This is the same SQL that clean_data.py runs from Python.
--
-- Cleaning rules:
--   * Standardized types: prices as DECIMAL(18,6), volume as BIGINT
--   * Data-quality flags:
--       flag_high_lt_low   - high price lower than low price
--       flag_open_suspect  - open outside the high-low range
--       flag_close_suspect - close outside the high-low range
--       flag_price_jump    - single-day price move above 30%
--   * No-trade days (zero volume) flagged and excluded from the view
-- ============================================================

USE EGX_Analytics;
GO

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
GO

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
GO

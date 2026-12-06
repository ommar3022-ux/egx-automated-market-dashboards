"""
EGX Automated Market Dashboards - Step 3: Daily update (incremental)
Reads the tickers already stored in SQL Server, finds the last loaded date,
downloads only the new rows from Yahoo Finance (yfinance), and inserts them
into dbo.raw_prices - with per-row error reporting.

This is the script the daily scheduled run executes.

Note: replace YOUR_SERVER below with your own SQL Server instance name.
Authentication is Windows Authentication (trusted connection) - no password in code.
"""

import sys
from datetime import datetime, timedelta

import pandas as pd
import pyodbc
import yfinance as yf

SERVER_NAME = "YOUR_SERVER"  # replace with your SQL Server instance name
DATABASE_NAME = "EGX_Analytics"

# ---------------------------------------------------------------
# 1) Connect to SQL Server
# ---------------------------------------------------------------
drivers = [x for x in pyodbc.drivers() if "SQL Server" in x]
if not drivers:
    print("❌ Error: No SQL Server ODBC driver found!")
    sys.exit()
driver = drivers[-1]
print(f"using driver: {driver}")

conn_str = (
    f"DRIVER={{{driver}}};SERVER={SERVER_NAME};DATABASE={DATABASE_NAME};"
    "Trusted_Connection=yes;TrustServerCertificate=yes;"
)

try:
    conn = pyodbc.connect(conn_str)
    cursor = conn.cursor()
    print("✅ Connected to SQL Server successfully!")
except Exception as e:
    print(f"❌ Connection failed: {e}")
    sys.exit()

# ---------------------------------------------------------------
# 2) Get the list of tickers already in the database
# ---------------------------------------------------------------
try:
    cursor.execute(
        "SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS "
        "WHERE TABLE_NAME = 'raw_prices' "
        "AND COLUMN_NAME IN ('Ticker', 'ticker', 'Symbol', 'symbol')"
    )
    res = cursor.fetchone()
    if not res:
        print("❌ Error: Could not find ticker column name in raw_prices table.")
        sys.exit()

    col_name = res[0]
    query_tickers = f"SELECT DISTINCT {col_name} FROM raw_prices"
    tickers_df = pd.read_sql(query_tickers, conn)
    tickers = tickers_df[col_name].tolist()
    print(f"📊 Found {len(tickers)} tickers in database.")
except Exception as e:
    print(f"⚠️ Error getting tickers: {e}")
    sys.exit()

# ---------------------------------------------------------------
# 3) Find the last date in the table
# ---------------------------------------------------------------
try:
    cursor.execute("SELECT MAX(Date) FROM raw_prices")
    last_date = cursor.fetchone()[0]
    if last_date:
        start_date = (pd.to_datetime(last_date) + timedelta(days=1)).strftime(
            "%Y-%m-%d"
        )
    else:
        start_date = "2023-01-01"
    print(f"📅 Fetching new data starting from: {start_date}")
except Exception as e:
    print(f"⚠️ Error getting last date: {e}")
    start_date = "2023-01-01"

today = datetime.today().strftime("%Y-%m-%d")
tomorrow = (datetime.today() + timedelta(days=1)).strftime("%Y-%m-%d")

if start_date > today:
    print("✨ Data is already up to date! No new data to fetch.")
    conn.close()
    sys.exit()

# ---------------------------------------------------------------
# 4) Download new data from Yahoo Finance
# ---------------------------------------------------------------
print("⏳ Downloading new data from Yahoo Finance...")
all_data = []

for ticker in tickers:
    try:
        yf_ticker = f"{ticker}.CA"
        df = yf.download(
            yf_ticker, start=start_date, end=tomorrow, progress=False, timeout=10
        )

        if not df.empty:
            df = df.reset_index()
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.droplevel(1)

            df["Ticker"] = ticker
            df = df[["Date", "Open", "High", "Low", "Close", "Volume", "Ticker"]]
            all_data.append(df)
    except Exception as e:
        print(f"❌ Failed for {ticker}: {e}")

if not all_data:
    print("⚠️ No new data fetched for any ticker.")
    conn.close()
    sys.exit()

final_df = pd.concat(all_data, ignore_index=True)
final_df["Date"] = pd.to_datetime(final_df["Date"]).dt.strftime("%Y-%m-%d")

print(f"📥 Downloaded {len(final_df)} rows. Inserting into SQL Server...")

# ---------------------------------------------------------------
# 5) Insert rows (with real error reporting)
# ---------------------------------------------------------------
inserted = 0
errors = 0

for index, row in final_df.iterrows():
    try:
        volume = 0 if pd.isna(row["Volume"]) else int(row["Volume"])
        cursor.execute(
            f"""
            INSERT INTO raw_prices ([Date], [Open], [High], [Low], [Close], [Volume], [{col_name}])
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            row["Date"],
            float(row["Open"]),
            float(row["High"]),
            float(row["Low"]),
            float(row["Close"]),
            volume,
            str(row["Ticker"]),
        )
        inserted += 1
    except Exception as e:
        errors += 1
        if errors <= 3:
            print(f"❌ Insert failed for {row['Ticker']} {row['Date']}: {e}")

conn.commit()
cursor.close()
conn.close()

print(f"✅ Inserted: {inserted} | Failed: {errors}")
if inserted > 0:
    print("🎉 Pipeline executed successfully! New data added to raw_prices.")
else:
    print("⚠️ Nothing was saved. Check the error messages above.")

"""
EGX Automated Market Dashboards - Step 1: Pull
Pulls daily price history for 26 EGX tickers from Yahoo Finance (yfinance),
saves a local CSV backup, and loads the result into SQL Server
(database: EGX_Project, schema: raw, table: prices).

Note: replace YOUR_SERVER below with your own SQL Server instance name.
Authentication is Windows Authentication (trusted connection) - no password in code.
"""

import yfinance as yf
import pandas as pd

tickers = [
    "COMI.CA", "HRHO.CA", "TMGH.CA", "SWDY.CA", "EAST.CA", "ORAS.CA",
    "ABUK.CA", "MFPC.CA", "ESRS.CA", "ETEL.CA", "FWRY.CA", "PHDC.CA",
    "OCDI.CA", "ORHD.CA", "ADIB.CA", "CIEB.CA", "QNBE.CA", "HDBK.CA",
    "CCAP.CA", "AMOC.CA", "SKPC.CA", "JUFO.CA", "EFID.CA", "DOMT.CA",
    "CLHO.CA", "MNHD.CA"
]

frames, ok, failed = [], [], []

for t in tickers:
    try:
        df = yf.Ticker(t).history(start="2015-01-01", auto_adjust=False)
        if df.empty:
            failed.append(t)
            continue
        df = df.reset_index()
        df["Date"] = pd.to_datetime(df["Date"]).dt.tz_localize(None).dt.date
        df.insert(0, "Symbol", t.replace(".CA", ""))
        df.columns = [c.replace(" ", "_") for c in df.columns]
        frames.append(df)
        ok.append(t)
        print("OK", t, len(df), "rows")
    except Exception as e:
        failed.append(t)
        print("FAILED", t, e)

all_prices = pd.concat(frames, ignore_index=True)
all_prices.to_csv("raw_prices_backup.csv", index=False)
print("\nTotal rows:", len(all_prices))
print("Worked:", len(ok), "| Failed:", failed)

from sqlalchemy import create_engine

# Create the database connection locally via Windows Authentication
# Replace YOUR_SERVER with your SQL Server instance name
engine = create_engine(
    "mssql+pyodbc://@YOUR_SERVER/EGX_Project"
    "?driver=ODBC+Driver+18+for+SQL+Server"
    "&trusted_connection=yes&TrustServerCertificate=yes",
    fast_executemany=True,
)

# Load the data into the prices table under the raw schema
all_prices.to_sql("prices", engine, schema="raw", if_exists="replace", index=False)
print("Loaded into raw.prices successfully!")

# EGX Automated Market Dashboards

**Python · SQL · Power BI · Task Scheduler · Power BI Gateway**

An automated analytics pipeline that scrapes Egyptian Exchange (EGX) market data, cleans it in SQL, and feeds **two Power BI dashboards that refresh daily with zero manual work**.
## Dashboard

**Market Overview — 197 companies, market breadth 19.29%**

## How it works
1. **Python web scraping** collects the day's EGX market data
2. **SQL** cleans and prepares the data
3. **Task Scheduler** runs the pipeline daily
4. **Power BI Gateway** refreshes the dashboards automatically

## Key findings
- Market breadth was only **19.29%** — 38 advancers vs. 150 decliners
- Trading volume was **0.59x** its average
- ~**55%** of top-5 volume was concentrated in one stock (OIH)

## Recommendations
Use clear entry/exit signals:
- **Enter** when daily liquidity is above 1.5bn, volume is above average, and breadth is above 50%
- **Reduce** when breadth falls below 25%

## Tools
Python (Web Scraping), SQL (Data Cleaning), Power BI, Task Scheduler, Power BI Gateway

---
*Project by Omar Abdeen — Junior Data Analyst*
*LinkedIn: https://www.linkedin.com/in/omar-abdeen-195521291*


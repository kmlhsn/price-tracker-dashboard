# 📊 Price Tracker — Scheduled Scraper + Live Dashboard

A professional Python price tracking system that monitors product prices over time, detects price drops automatically, and displays everything in a **live Streamlit dashboard** with interactive charts.

## ✨ What Makes This Special
- **Stores history** in a local SQLite database — tracks changes over days/weeks
- **Detects price drops** automatically and alerts you
- **Live dashboard** with charts, filters, and a searchable data table
- **Fully schedulable** — run daily via cron (Linux/Mac) or Task Scheduler (Windows)

## 📸 Dashboard Features
| Widget | Description |
|---|---|
| KPI Cards | Total books, avg price, cheapest, most expensive |
| Price Distribution | Histogram of all prices |
| Ratings Breakdown | Bar chart of star ratings |
| Price History | Line chart showing price changes over time |
| Price Drop Alerts | Table of books that got cheaper since last run |
| Full Data Table | Searchable table of all tracked products |

## 🚀 How to Run

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the scraper (first data collection)
```bash
python scraper.py
```

### 3. Launch the dashboard
```bash
streamlit run dashboard.py
```
Then open your browser at: **http://localhost:8501**

### 4. Run the scraper again (to see price change history)
```bash
python scraper.py
```
Each run adds a new snapshot. Run it daily to build up history.

## ⏰ How to Schedule Daily Scraping

**Linux / Mac (cron):**
```bash
# Open crontab
crontab -e

# Add this line to run every day at 9am:
0 9 * * * /usr/bin/python3 /path/to/project3_price_tracker/scraper.py
```

**Windows (Task Scheduler):**
1. Open Task Scheduler
2. Create Basic Task → Daily → 9:00 AM
3. Action: Start a program → `python.exe`
4. Arguments: `C:\path\to\project3_price_tracker\scraper.py`

## 🛠️ Tech Stack
| Tool | Purpose |
|---|---|
| `requests` | HTTP page fetching |
| `BeautifulSoup4` | HTML parsing |
| `sqlite3` | Local database for price history |
| `pandas` | Data analysis and SQL queries |
| `streamlit` | Interactive web dashboard |
| `plotly` | Beautiful interactive charts |

## 📁 Project Structure
```
project3_price_tracker/
│
├── scraper.py          ← Scrapes prices + saves to DB + detects drops
├── dashboard.py        ← Streamlit dashboard (run with streamlit run)
├── requirements.txt    ← Dependencies
├── output/
│   └── prices.db       ← SQLite database (auto-created on first run)
└── README.md
```

## 💡 Business Use Cases
- **E-commerce businesses** — track competitor prices daily
- **Procurement teams** — monitor supplier pricing
- **Deal hunters** — get alerted when prices drop
- **Market researchers** — analyse pricing trends over time

## 👤 Author
**Your Name** — Python & AI Developer
- GitHub: github.com/yourname
- LinkedIn: linkedin.com/in/yourname
- Upwork: upwork.com/yourprofile

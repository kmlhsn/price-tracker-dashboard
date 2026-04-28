"""
========================================================
 📊 Price Tracker — Scheduled Scraper + Streamlit Dashboard
 Author  : Your Name
 Version : 1.0.0
 Purpose : Track product prices on books.toscrape.com
           over time, detect price drops, and display
           trends in a live Streamlit dashboard.
========================================================

 HOW IT WORKS:
  1. scraper.py  — scrapes prices and saves to SQLite DB
  2. dashboard.py — Streamlit app that reads DB and shows charts
  3. Run scraper manually or schedule it (cron / Task Scheduler)

 USAGE:
  pip install -r requirements.txt

  # Scrape prices now:
  python scraper.py

  # Launch dashboard:
  streamlit run dashboard.py
========================================================
"""

import sqlite3
import requests
import logging
import time
import pandas as pd
from bs4 import BeautifulSoup
from datetime import datetime
from pathlib import Path
from dataclasses import dataclass

# ── Logging ────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

# ── Config ─────────────────────────────────────────────
BASE_URL   = "https://books.toscrape.com/catalogue/"
START_URL  = "https://books.toscrape.com/catalogue/page-1.html"
DB_PATH    = Path("output/prices.db")
DELAY      = 1.0
MAX_PAGES  = 3          # scrape 3 pages per run (~60 books)
HEADERS    = {"User-Agent": "Mozilla/5.0 (PriceTracker/1.0)"}

RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


# ── Data Model ─────────────────────────────────────────
@dataclass
class PriceRecord:
    title      : str
    price      : float
    rating     : int
    availability: str
    url        : str
    scraped_at : str


# ── Database ────────────────────────────────────────────
def init_db() -> sqlite3.Connection:
    """Create SQLite database and prices table if not exists."""
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS prices (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            title         TEXT    NOT NULL,
            price         REAL    NOT NULL,
            rating        INTEGER,
            availability  TEXT,
            url           TEXT,
            scraped_at    TEXT    NOT NULL
        )
    """)
    conn.commit()
    log.info(f"Database ready → {DB_PATH}")
    return conn


def insert_records(conn: sqlite3.Connection, records: list[PriceRecord]) -> None:
    """Bulk insert price records into the database."""
    conn.executemany(
        "INSERT INTO prices (title, price, rating, availability, url, scraped_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        [(r.title, r.price, r.rating, r.availability, r.url, r.scraped_at)
         for r in records]
    )
    conn.commit()
    log.info(f"Inserted {len(records)} records into database")


# ── Scraper ────────────────────────────────────────────
def fetch_page(url: str):
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        return BeautifulSoup(resp.text, "html.parser")
    except requests.RequestException as e:
        log.error(f"Failed to fetch {url}: {e}")
        return None


def scrape_prices(max_pages: int = MAX_PAGES) -> list[PriceRecord]:
    """Scrape current prices and return as PriceRecord list."""
    records = []
    url     = START_URL
    page    = 1
    now     = datetime.now().isoformat(timespec="seconds")

    while url and page <= max_pages:
        log.info(f"Scraping page {page}: {url}")
        soup = fetch_page(url)
        if not soup:
            break

        for article in soup.select("article.product_pod"):
            title  = article.h3.a["title"]
            price  = float(
                article.select_one("p.price_color").text
                .replace("£", "").replace(",", "").strip()
            )
            rating = RATING_MAP.get(article.p["class"][1], 0)
            avail  = article.select_one("p.availability").text.strip()
            href   = article.h3.a["href"].replace("../", "")
            url_   = BASE_URL + href
            records.append(PriceRecord(title, price, rating, avail, url_, now))

        # Next page
        btn = soup.select_one("li.next a")
        url = (BASE_URL + btn["href"]) if btn else None
        page += 1
        time.sleep(DELAY)

    log.info(f"Collected {len(records)} price records")
    return records


# ── Price Drop Detection ────────────────────────────────
def detect_price_drops(conn: sqlite3.Connection) -> pd.DataFrame:
    """
    Compare latest prices with previous prices.
    Returns a DataFrame of books whose price dropped.
    """
    query = """
        WITH ranked AS (
            SELECT title, price, scraped_at,
                   ROW_NUMBER() OVER (PARTITION BY title ORDER BY scraped_at DESC) AS rn
            FROM prices
        ),
        latest  AS (SELECT title, price FROM ranked WHERE rn = 1),
        previous AS (SELECT title, price FROM ranked WHERE rn = 2)
        SELECT l.title,
               p.price AS old_price,
               l.price AS new_price,
               ROUND(p.price - l.price, 2)          AS drop_amount,
               ROUND((p.price - l.price)/p.price*100, 1) AS drop_pct
        FROM latest l
        JOIN previous p ON l.title = p.title
        WHERE l.price < p.price
        ORDER BY drop_pct DESC
    """
    df = pd.read_sql_query(query, conn)
    return df


# ── Entry Point ─────────────────────────────────────────
if __name__ == "__main__":
    conn    = init_db()
    records = scrape_prices(max_pages=MAX_PAGES)
    insert_records(conn, records)

    drops = detect_price_drops(conn)
    if not drops.empty:
        print("\n🔔 PRICE DROPS DETECTED:")
        print(drops.to_string(index=False))
    else:
        print("\nℹ️  No price drops detected yet (need 2+ runs to compare).")

    print(f"\n✅ Done. Run 'streamlit run dashboard.py' to view the dashboard.")
    conn.close()

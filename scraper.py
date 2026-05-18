import requests
import feedparser
import sqlite3
import time
from datetime import datetime, timezone

# ── Database setup ──────────────────────────────────────────────

DB_PATH = "/mnt/nas/metatracker.db"
APP_ID  = "1808500"  # Arc Raiders

conn   = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

cursor.executescript("""
    CREATE TABLE IF NOT EXISTS posts (
        id              TEXT PRIMARY KEY,
        source          TEXT,
        title           TEXT,
        body            TEXT,
        url             TEXT,
        author          TEXT,
        upvotes         INTEGER,
        scraped_at      TEXT,
        sentiment_label TEXT,
        sentiment_score REAL
    );

    CREATE TABLE IF NOT EXISTS summaries (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        date         TEXT,
        topic        TEXT,
        summary_text TEXT,
        generated_at TEXT
    );
""")
conn.commit()


# ── Helper ───────────────────────────────────────────────────────
def insert_post(post_id, source, title, body, url, author="", upvotes=0):
    existing = cursor.execute(
        "SELECT id FROM posts WHERE id=?", (post_id,)
    ).fetchone()
    if existing:
        return False
    cursor.execute("""
        INSERT INTO posts (id, source, title, body, url, author, upvotes, scraped_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (post_id, source, title, body[:2000], url, author, upvotes,
          datetime.now(timezone.utc).isoformat()))
    return True


# ── Source 1: Steam Reviews ──────────────────────────────────────
def scrape_steam_reviews():
    print("Scraping Steam reviews...")
    new_count = 0
    cursor_token = "*"  # Steam uses cursor-based pagination

    for page in range(5):  # 5 pages × 100 = 500 reviews max
        url = (
            f"https://store.steampowered.com/appreviews/{APP_ID}"
            f"?json=1&num_per_page=100&language=english"
            f"&review_type=all&purchase_type=all&cursor={cursor_token}"
        )
        resp = requests.get(url, headers={"User-Agent": "meta-tracker/0.1"})
        data = resp.json()

        reviews = data.get("reviews", [])
        if not reviews:
            break

        for r in reviews:
            post_id  = f"steam_review_{r['recommendationid']}"
            body     = r["review"]
            upvotes  = r["votes_up"]
            added = insert_post(
                post_id  = post_id,
                source   = "steam_review",
                title    = "👍 Recommended" if r["voted_up"] else "👎 Not Recommended",
                body     = body,
                url      = f"https://store.steampowered.com/app/{APP_ID}",
                author   = r["author"]["steamid"],
                upvotes  = upvotes
            )
            if added:
                new_count += 1

        cursor_token = data.get("cursor", "")
        time.sleep(1)  # be polite to Steam

    conn.commit()
    print(f"  → {new_count} new reviews added")


# ── Source 2: Steam Patch Notes (RSS) ───────────────────────────
def scrape_patch_notes():
    print("Scraping patch notes RSS...")
    new_count = 0

    feed = feedparser.parse(
        f"https://store.steampowered.com/feeds/news/app/{APP_ID}"
    )

    for entry in feed.entries:
        post_id = f"steam_news_{entry.id}"
        # Strip HTML tags from summary
        from bs4 import BeautifulSoup
        body = BeautifulSoup(entry.get("summary", ""), "html.parser").get_text()

        added = insert_post(
            post_id = post_id,
            source  = "patch_notes",
            title   = entry.title,
            body    = body,
            url     = entry.link,
        )
        if added:
            new_count += 1

    conn.commit()
    print(f"  → {new_count} new patch notes added")


# ── Run ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    scrape_steam_reviews()
    scrape_patch_notes()

    total = cursor.execute("SELECT COUNT(*) FROM posts").fetchone()[0]
    print(f"\nTotal posts in DB: {total}")
    
    # Preview a few
    print("\nSample data:")
    for row in cursor.execute("SELECT source, title, body FROM posts LIMIT 3"):
        print(f"  [{row[0]}] {row[1][:60]}")
        print(f"           {row[2][:100]}...")
        print()

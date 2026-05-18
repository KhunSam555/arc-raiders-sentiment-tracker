from fastapi import FastAPI
import sqlite3

app = FastAPI()
DB_PATH = "/mnt/nas/metatracker.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # lets us return results as dicts
    return conn

# Posts 

@app.get("/posts/recent")
def recent_posts():
    conn = get_db()
    rows = conn.execute("""
        SELECT title, body, source, sentiment_label, sentiment_score, upvotes, scraped_at
        FROM posts
        ORDER BY scraped_at DESC
        LIMIT 20
    """).fetchall()
    return [dict(r) for r in rows]

@app.get("/posts/sentiment")
def sentiment_breakdown():
    conn = get_db()
    rows = conn.execute("""
        SELECT sentiment_label, COUNT(*) as count, ROUND(AVG(sentiment_score), 3) as avg_confidence
        FROM posts
        GROUP BY sentiment_label
    """).fetchall()
    return [dict(r) for r in rows]

@app.get("/posts/trend")
def sentiment_trend():
    conn = get_db()
    rows = conn.execute("""
        SELECT DATE(scraped_at) as date,
               sentiment_label,
               COUNT(*) as count
        FROM posts
        GROUP BY DATE(scraped_at), sentiment_label
        ORDER BY date ASC
    """).fetchall()
    return [dict(r) for r in rows]

# Summaries 

@app.get("/summary/community")
def community_report():
    conn = get_db()
    row = conn.execute("""
        SELECT summary_text, date, generated_at
        FROM summaries
        WHERE topic = 'community_report'
        ORDER BY generated_at DESC
        LIMIT 1
    """).fetchone()
    return dict(row) if row else {"error": "No community report found"}

@app.get("/summary/meta")
def meta_report():
    conn = get_db()
    row = conn.execute("""
        SELECT summary_text, date, generated_at
        FROM summaries
        WHERE topic = 'meta_report'
        ORDER BY generated_at DESC
        LIMIT 1
    """).fetchone()
    return dict(row) if row else {"error": "No meta report found"}

@app.get("/summary/history")
def summary_history():
    conn = get_db()
    rows = conn.execute("""
        SELECT topic, date, summary_text, generated_at
        FROM summaries
        ORDER BY generated_at DESC
    """).fetchall()
    return [dict(r) for r in rows]

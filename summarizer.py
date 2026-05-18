import ollama
import sqlite3
from datetime import datetime, timedelta,timezone

DB_PATH = "/mnt/nas/metatracker.db"

conn   = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Grab last 24h of posts — or most recent 50 if not enough
yesterday = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()

posts = cursor.execute("""
    SELECT title, body, sentiment_label, source
    FROM posts
    WHERE scraped_at >= ?
    ORDER BY sentiment_label ASC
""", (yesterday,)).fetchall()

if len(posts) < 10:
    posts = cursor.execute("""
        SELECT title, body, sentiment_label, source
        FROM posts
        ORDER BY scraped_at DESC
        LIMIT 50
    """).fetchall()

print(f"Analyzing {len(posts)} posts...")

# Format posts for prompts
formatted = []
for title, body, sentiment, source in posts:
    tag = "REVIEW" if source == "steam_review" else "PATCH NOTE"
    mood = "👍" if sentiment == "POSITIVE" else "👎"
    formatted.append(f"[{tag}] {mood} {title}: {body[:300]}")

posts_text = "\n\n".join(formatted)

# Prompt 1: Community Report
community_prompt = f"""You are an ARC Raiders game analyst. Based on these recent Steam reviews and patch notes, write a concise community report with these exact sections:

## What's Currently Meta
What weapons, strategies, or playstyles players are praising or recommending.

## What Players Are Complaining About
The main frustrations, bugs, or balance issues mentioned.

## Patch Notes Summary
Key recent changes from the developers.

## Overall Community Mood
One sentence summarizing the general sentiment right now.

---
Posts to analyze:

{posts_text}
"""

print("Generating community report...\n")

community_response = ollama.chat(
    model="gemma4:26b",
    messages=[{"role": "user", "content": community_prompt}]
)

community_summary = community_response["message"]["content"]
print(community_summary)

cursor.execute("""
    INSERT INTO summaries (date, topic, summary_text, generated_at)
    VALUES (?, ?, ?, ?)
""", (
    datetime.now(timezone.utc).date().isoformat(),
    "community_report",
    community_summary,
    datetime.now(timezone.utc).isoformat()
))
conn.commit()
print("\n✅ Community report saved.\n")

# Prompt 2: Meta Report 
meta_prompt = f"""You are an ARC Raiders game analyst. Based on these Steam reviews, answer only:

## Current Meta Report
- Best weapons players are praising right now
- Best playstyle (aggressive/passive/solo/squad)
- What to avoid (nerfed/underpowered gear)
- Any broken or overpowered mechanics mentioned

Be specific. Only mention things players actually brought up.

---
Posts:

{posts_text}
"""

print("Generating meta report...\n")

meta_response = ollama.chat(
    model="gemma4:26b",
    messages=[{"role": "user", "content": meta_prompt}]
)

meta_summary = meta_response["message"]["content"]
print(meta_summary)

cursor.execute("""
    INSERT INTO summaries (date, topic, summary_text, generated_at)
    VALUES (?, ?, ?, ?)
""", (
    datetime.now(timezone.utc).date().isoformat(),
    "meta_report",
    meta_summary,
    datetime.now(timezone.utc).isoformat()
))
conn.commit()
print("\n✅ Meta report saved.")

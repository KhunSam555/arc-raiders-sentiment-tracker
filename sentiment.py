from transformers import pipeline
import sqlite3
from datetime import datetime, timezone
import torch

DB_PATH = "/mnt/nas/metatracker.db"  # NAS path 

# Detect GPU — on Linux+ROCm this will say "cuda" (ROCm uses CUDA compatibility layer)
device = 0 if torch.cuda.is_available() else -1
print(f"Using: {'GPU' if device == 0 else 'CPU'}")

# Load DistilBERT sentiment model
# First run: downloads the model (~250MB), cached after that
print("Loading DistilBERT model...")
sentiment_model = pipeline(
    "sentiment-analysis",
    model="distilbert-base-uncased-finetuned-sst-2-english"
)
print("Model loaded.")

conn   = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Grab all posts that haven't been analyzed yet
posts = cursor.execute("""
    SELECT id, title, body FROM posts
    WHERE sentiment_label IS NULL
""").fetchall()

print(f"Analyzing {len(posts)} posts...")

for i, (post_id, title, body) in enumerate(posts):
    # Combine title + body for better context, cap at 512 chars
    # (DistilBERT has a 512 token limit)
    text = f"{title}. {body}"[:400]

    try:
        result = sentiment_model(text)[0]
        label = result["label"]   # "POSITIVE" or "NEGATIVE"
        score = result["score"]   # confidence 0.0 to 1.0

        cursor.execute("""
            UPDATE posts
            SET sentiment_label = ?, sentiment_score = ?
            WHERE id = ?
        """, (label, score, post_id))

    except Exception as e:
        print(f"  Error on post {post_id}: {e}")

    # Progress update every 50 posts
    if (i + 1) % 50 == 0:
        conn.commit()
        print(f"  {i + 1}/{len(posts)} done...")

conn.commit()
print("Done!")

# Quick summary
rows = cursor.execute("""
    SELECT sentiment_label, COUNT(*), ROUND(AVG(sentiment_score), 3)
    FROM posts
    GROUP BY sentiment_label
""").fetchall()

print("\nResults:")
for label, count, avg_score in rows:
    print(f"  {label}: {count} posts (avg confidence: {avg_score})")

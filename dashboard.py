import streamlit as st
import requests
import pandas as pd
import plotly.express as px

API = "http://localhost:8000"

st.set_page_config(
    page_title="ARC Raiders Sentiment Tracker",
    page_icon="🎮",
    layout="wide"
)

st.title("🎮 ARC Raiders Sentiment Tracker")
st.caption("Powered by DistilBERT + Gemma 4 26B")

# ── Row 1: Sentiment Overview ────────────────────────────────────
st.subheader("📊 Community Sentiment")

sentiment_data = requests.get(f"{API}/posts/sentiment").json()
df_sentiment = pd.DataFrame(sentiment_data)

col1, col2, col3 = st.columns(3)

total = df_sentiment["count"].sum()
negative = df_sentiment[df_sentiment["sentiment_label"] == "NEGATIVE"]["count"].values[0]
positive = df_sentiment[df_sentiment["sentiment_label"] == "POSITIVE"]["count"].values[0]

col1.metric("Total Posts Analyzed", total)
col2.metric("Negative Reviews", f"{negative} ({round(negative/total*100)}%)", delta="-bad", delta_color="inverse")
col3.metric("Positive Reviews", f"{positive} ({round(positive/total*100)}%)", delta="+good")

fig = px.pie(
    df_sentiment,
    values="count",
    names="sentiment_label",
    color="sentiment_label",
    color_discrete_map={"NEGATIVE": "#ef4444", "POSITIVE": "#22c55e"},
    title="Sentiment Distribution"
)
st.plotly_chart(fig, use_container_width=True)


# ── Row 2: Meta Report ───────────────────────────────────────────
st.subheader("⚔️ Current Meta Report")

meta = requests.get(f"{API}/summary/meta").json()
if "error" not in meta:
    st.markdown(meta["summary_text"])
    st.caption(f"Generated: {meta['generated_at']}")
else:
    st.warning("No meta report found. Run summarizer.py first.")

# ── Row 3: Community Report ──────────────────────────────────────
st.subheader("💬 Community Report")

community = requests.get(f"{API}/summary/community").json()
if "error" not in community:
    st.markdown(community["summary_text"])
    st.caption(f"Generated: {community['generated_at']}")
else:
    st.warning("No community report found. Run summarizer.py first.")

# ── Row 4: Recent Posts ──────────────────────────────────────────
st.subheader("📝 Recent Posts")

posts = requests.get(f"{API}/posts/recent").json()
df_posts = pd.DataFrame(posts)

# Color code sentiment
def color_sentiment(val):
    color = "red" if val == "NEGATIVE" else "green"
    return f"color: {color}"

st.dataframe(
    df_posts[["title", "source", "sentiment_label", "sentiment_score", "upvotes"]],
    use_container_width=True
)

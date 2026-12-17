import os

import requests
import streamlit as st


API_URL = os.getenv("MEDNEWS_API_URL", "http://localhost:8080").rstrip("/")

st.set_page_config(page_title="MedNews AI", page_icon="🩺", layout="wide")
st.title("MedNews AI")
st.caption("Medical research and safety updates — informational only, not medical advice.")

with st.sidebar:
    st.header("Browse articles")
    search_query = st.text_input("Search")
    refresh = st.button("Refresh feed")

if refresh:
    st.cache_data.clear()


@st.cache_data(ttl=60)
def get_articles() -> list[dict]:
    response = requests.get(f"{API_URL}/articles", params={"limit": 200}, timeout=15)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("The MedNews API returned an invalid articles response.")
    articles = payload.get("articles")
    if not isinstance(articles, list):
        raise ValueError("The MedNews API returned an invalid articles response.")
    return articles


try:
    articles = get_articles()
except (requests.RequestException, ValueError) as exc:
    st.error(f"Could not load articles from the API at {API_URL}: {exc}")
    st.info("Start the API with `uvicorn mednews.api.main:app --reload --port 8080`.")
    st.stop()

sources = sorted(
    {article.get("source") for article in articles if article.get("source")}
)
selected_source = st.sidebar.selectbox("Source", ["All sources", *sources])

if selected_source != "All sources":
    articles = [
        article for article in articles
        if article.get("source") == selected_source
    ]

if search_query:
    query = search_query.casefold()
    articles = [
        article for article in articles
        if query in " ".join(
            str(article.get(field) or "")
            for field in ("title", "summary", "abstract", "therapeutic_area")
        ).casefold()
    ]

st.subheader("Ask the research graph")
st.caption(
    "Answers are grounded in the indexed article feed and are not medical advice."
)
with st.form("graphrag_question"):
    question = st.text_input(
        "Ask about findings or relationships across the collected articles"
    )
    ask_submitted = st.form_submit_button("Ask")

if ask_submitted and question.strip():
    try:
        with st.spinner("Searching the article graph and preparing an answer..."):
            response = requests.post(
                f"{API_URL}/ask",
                json={"question": question.strip()},
                timeout=240,
            )
            response.raise_for_status()
            answer_data = response.json()
        if not isinstance(answer_data, dict) or not isinstance(
            answer_data.get("answer"), str
        ):
            raise ValueError("The MedNews API returned an invalid answer.")
        st.write(answer_data["answer"])
        for index, source in enumerate(answer_data.get("sources", [])):
            if not isinstance(source, dict):
                continue
            source_label = f"{source.get('title') or 'Untitled'} ({source.get('id', 'unknown')})"
            if source.get("source_url"):
                st.link_button(
                    source_label,
                    source["source_url"],
                    key=f"graphrag-source-{index}",
                )
            else:
                st.caption(source_label)
        if answer_data.get("relationships"):
            with st.expander("Graph relationships used"):
                st.dataframe(answer_data["relationships"], hide_index=True)
    except (requests.RequestException, ValueError) as exc:
        st.error(f"Could not answer the question: {exc}")

st.divider()
st.metric("Articles", len(articles))
if not articles:
    st.info("No matching articles found. Run an ingestion cycle to populate the feed.")

for article in articles:
    title = article.get("title") or "Untitled article"
    with st.container(border=True):
        st.subheader(title)
        metadata = [
            str(value)
            for value in (
                article.get("source"),
                article.get("published_at"),
                article.get("peer_review_status"),
            )
            if value
        ]
        if metadata:
            st.caption(" · ".join(metadata))
        if article.get("summary"):
            st.write(article["summary"])
        elif article.get("abstract"):
            st.write(article["abstract"])
        else:
            st.write("No summary is available yet.")

        with st.expander("Article details"):
            if article.get("key_findings"):
                st.markdown("**Key findings**")
                for finding in article["key_findings"]:
                    st.write(f"- {finding}")
            if article.get("limitations"):
                st.markdown("**Limitations**")
                for limitation in article["limitations"]:
                    st.write(f"- {limitation}")
            if article.get("evidence_note"):
                st.caption(article["evidence_note"])
            if article.get("source_url"):
                st.link_button("Open original source", article["source_url"])

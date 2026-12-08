"""
Build Your Own 2: Student Feedback Analyzer
Run from this folder:  streamlit run Lab2_Build_Your_Own_2_Feedback_Analyzer.py

Your task: write SYSTEM_PROMPT and build_prompt(). Everything else is ready.
"""

from typing import Literal

import pandas as pd
import streamlit as st
from pydantic import BaseModel

import json
import os

from dotenv import load_dotenv
from openai import OpenAI

# ---------- LLM setup ----------
# Gemini, Groq and OpenRouter all accept the OpenAI API format,
# so only the URL, the key and the model name change.
load_dotenv()  # reads the API keys from .env

PROVIDERS = {
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/", "GEMINI_API_KEY", "gemini-flash-latest"),
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY", "openai/gpt-oss-20b"),
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY", "openai/gpt-oss-20b:free"),
}


def available_providers():
    """Providers that have a key in .env"""
    return [name for name, (_, key_name, _) in PROVIDERS.items() if os.getenv(key_name)]


def get_model(provider):
    return os.getenv("LLM_MODEL") or PROVIDERS[provider][2]


def get_client(provider):
    base_url, key_name, _ = PROVIDERS[provider]
    return OpenAI(base_url=base_url, api_key=os.getenv(key_name))


def ask_structured(prompt, schema, system, provider, temperature=0.0):
    """Get a reply that matches a Pydantic schema, returned as a Pydantic object."""
    client, model = get_client(provider), get_model(provider)
    messages = [{"role": "system", "content": system}, {"role": "user", "content": prompt}]

    # 1. Structured output mode
    try:
        response = client.chat.completions.parse(
            model=model, messages=messages, response_format=schema, temperature=temperature
        )
        if response.choices[0].message.parsed is not None:
            return response.choices[0].message.parsed
    except Exception:
        pass  # some models do not support it: fall back to JSON mode

    # 2. Fallback: ask for JSON matching the schema, then validate it ourselves
    schema_text = json.dumps(schema.model_json_schema(), indent=2)
    messages[0]["content"] = f"{system}\n\nReply with only a JSON object that follows this schema:\n{schema_text}"
    response = client.chat.completions.create(
        model=model, messages=messages, response_format={"type": "json_object"}, temperature=temperature
    )
    text = response.choices[0].message.content.strip()
    text = text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    return schema.model_validate_json(text)


st.set_page_config(page_title="Feedback Analyzer", page_icon="📊")
st.title("📊 Student Feedback Analyzer")
st.caption("Paste feedback comments, one per line, and get sentiment, themes and action points.")

with st.sidebar:
    providers = available_providers()
    if not providers:
        st.error("No API key found. Add one to your .env file.")
        st.stop()
    provider = st.selectbox("Provider", providers)
    st.caption(f"Model: {get_model(provider)}")


# ---------- Output shape (ready) ----------
class Comment(BaseModel):
    comment: str
    sentiment: Literal["positive", "negative", "neutral", "suggestion"]
    theme: str


class FeedbackAnalysis(BaseModel):
    comments: list[Comment]
    top_strengths: list[str]
    top_concerns: list[str]
    action_points: list[str]


# ---------- Inputs (ready) ----------
SAMPLE = """Sir explains every concept with real examples
Lab sessions start too late in the evening
Please share the slides before the lecture
Too many assignments in the same week as the exams
The mini project helped me understand the subject
Projector in room 204 is very dim, cannot read the slides
Classes are interesting but the pace is too fast
More practice problems before the internal test would help"""

course = st.text_input("Course / subject", "Python Programming")
feedback = st.text_area("Feedback (one comment per line)", SAMPLE, height=220)
themes = st.text_input("Themes to use (optional, comma separated)", "teaching, pace, assignments, lab, infrastructure, resources")

# ---------- YOUR PART: write the prompts ----------
SYSTEM_PROMPT = "TODO: who is analysing the feedback, and what must they base it on?"


def build_prompt():
    # Available inputs: course, feedback, themes
    # Think about:
    #   - when is a comment a "suggestion" rather than "negative"?
    #   - themes: use the teacher's list if given, otherwise let the model choose
    #   - how many strengths, concerns and action points? Should action points be practical?
    return f"""TODO"""
# ---------- END OF YOUR PART ----------


# ---------- Generate and display (ready) ----------
if st.button("Analyse", type="primary"):
    prompt = build_prompt()
    if "TODO" in SYSTEM_PROMPT + prompt:
        st.warning("Write SYSTEM_PROMPT and build_prompt() first. Look for TODO in the code.")
        st.stop()

    with st.spinner("Reading the feedback..."):
        result = ask_structured(prompt, FeedbackAnalysis, system=SYSTEM_PROMPT, provider=provider)

    df = pd.DataFrame([c.model_dump() for c in result.comments])

    col1, col2 = st.columns(2)
    col1.subheader("Sentiment")
    col1.bar_chart(df["sentiment"].value_counts())
    col2.subheader("Themes")
    col2.bar_chart(df["theme"].value_counts())

    st.dataframe(df)

    for title, items in [("Strengths", result.top_strengths), ("Concerns", result.top_concerns),
                         ("Action points", result.action_points)]:
        st.subheader(title)
        for item in items:
            st.markdown(f"- {item}")

    st.download_button("Download table as CSV", df.to_csv(index=False), file_name="feedback_analysis.csv")

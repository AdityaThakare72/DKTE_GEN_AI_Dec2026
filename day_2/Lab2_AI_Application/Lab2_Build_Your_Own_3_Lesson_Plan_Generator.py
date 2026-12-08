"""
Build Your Own 3: Lesson Plan Generator
Run from this folder:  streamlit run Lab2_Build_Your_Own_3_Lesson_Plan_Generator.py

Your task: write SYSTEM_PROMPT and build_prompt(). Everything else is ready.
"""

import os

import streamlit as st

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


def ask_stream(prompt, system, provider, temperature=0.3):
    """Send a prompt and yield the reply piece by piece (for st.write_stream)."""
    stream = get_client(provider).chat.completions.create(
        model=get_model(provider),
        messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        temperature=temperature,
        stream=True,
    )
    for chunk in stream:
        if chunk.choices and chunk.choices[0].delta.content:
            yield chunk.choices[0].delta.content


st.set_page_config(page_title="Lesson Plan Generator", page_icon="📚")
st.title("📚 Lesson Plan Generator")
st.caption("Plan a lecture: objectives, flow, activities and assessment.")

with st.sidebar:
    providers = available_providers()
    if not providers:
        st.error("No API key found. Add one to your .env file.")
        st.stop()
    provider = st.selectbox("Provider", providers)
    st.caption(f"Model: {get_model(provider)}")


# ---------- Inputs (ready) ----------
col1, col2 = st.columns(2)
subject = col1.text_input("Subject", "Database Management Systems")
topic = col2.text_input("Topic", "Normalization (1NF, 2NF, 3NF)")

col3, col4 = st.columns(2)
duration = col3.selectbox("Duration", ["50 minutes", "1 hour", "2 hours (lab)"])
audience = col4.selectbox("Students", ["First-year UG", "Second-year UG", "Third-year UG", "Final-year UG", "PG"])

approach = st.multiselect(
    "Teaching approach",
    ["Real-life analogy", "Worked example", "Think-pair-share", "Quiz", "Hands-on activity", "Case study"],
    default=["Real-life analogy", "Worked example", "Quiz"],
)
prior_knowledge = st.text_input("What students already know", "Tables, primary keys, basic SQL")

# ---------- YOUR PART: write the prompts ----------
SYSTEM_PROMPT = "TODO: who writes the lesson plan, and for whom?"


def build_prompt():
    # Available inputs: subject, topic, duration, audience, approach (a list), prior_knowledge
    # Think about:
    #   - which sections should every lesson plan have?
    #   - should the time split add up to the duration?
    #   - a table for the lesson flow is easier to follow in class
    return f"""TODO"""
# ---------- END OF YOUR PART ----------


# ---------- Generate and display (ready) ----------
if st.button("Generate lesson plan", type="primary"):
    prompt = build_prompt()
    if "TODO" in SYSTEM_PROMPT + prompt:
        st.warning("Write SYSTEM_PROMPT and build_prompt() first. Look for TODO in the code.")
        st.stop()

    result = st.write_stream(ask_stream(prompt, system=SYSTEM_PROMPT, provider=provider))
    st.download_button("Download (Markdown)", result, file_name="lesson_plan.md")

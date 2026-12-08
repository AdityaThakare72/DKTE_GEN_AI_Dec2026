"""
Build Your Own 4: Email and Circular Drafter
Run from this folder:  streamlit run Lab2_Build_Your_Own_4_Email_Circular_Drafter.py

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


st.set_page_config(page_title="Email and Circular Drafter", page_icon="✉️")
st.title("✉️ Email and Circular Drafter")
st.caption("Draft official emails, notices and circulars in the right tone.")

with st.sidebar:
    providers = available_providers()
    if not providers:
        st.error("No API key found. Add one to your .env file.")
        st.stop()
    provider = st.selectbox("Provider", providers)
    st.caption(f"Model: {get_model(provider)}")


# ---------- Inputs (ready) ----------
col1, col2 = st.columns(2)
doc_type = col1.selectbox("Type", ["Email", "Notice", "Circular", "Letter"])
recipient = col2.text_input("To", "All second-year students")

purpose = st.text_input("Purpose", "Industrial visit to a manufacturing plant")
details = st.text_area(
    "Key details (dates, venue, deadlines, instructions)",
    "Date: 9 January 2026\nReporting time: 7:30 AM at the main gate\nFee: Rs. 500, pay to class coordinator by 5 January\n"
    "Carry college ID card, wear formal shoes",
    height=130,
)

col3, col4, col5 = st.columns(3)
tone = col3.selectbox("Tone", ["Formal", "Polite", "Friendly", "Firm"])
length = col4.selectbox("Length", ["Short", "Medium"])
language = col5.selectbox("Language", ["English", "Hindi", "Marathi"])
sender = st.text_input("From (name and designation)", "Prof. A. Kulkarni, Class Coordinator")

# ---------- YOUR PART: write the prompts ----------
SYSTEM_PROMPT = "TODO: who is drafting, and what must they never invent?"


def build_prompt():
    # Available inputs: doc_type, recipient, purpose, details, tone, length, language, sender
    # Think about:
    #   - an email needs a subject line; a notice or circular needs a heading
    #   - how to make dates and deadlines easy to spot
    #   - a word limit for "Short" and "Medium"
    return f"""TODO"""
# ---------- END OF YOUR PART ----------


# ---------- Generate and display (ready) ----------
if st.button("Draft", type="primary"):
    prompt = build_prompt()
    if "TODO" in SYSTEM_PROMPT + prompt:
        st.warning("Write SYSTEM_PROMPT and build_prompt() first. Look for TODO in the code.")
        st.stop()

    result = st.write_stream(ask_stream(prompt, system=SYSTEM_PROMPT, provider=provider))
    st.download_button("Download", result, file_name=f"{doc_type.lower()}.txt")

"""
Build Your Own 1: MCQ Generator
Run from this folder:  streamlit run Lab2_Build_Your_Own_1_MCQ_Generator.py

Your task: write SYSTEM_PROMPT and build_prompt(). Everything else is ready.
"""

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


st.set_page_config(page_title="MCQ Generator", page_icon="📝")
st.title("📝 MCQ Generator")
st.caption("Generate multiple-choice questions from a topic or your own notes.")

with st.sidebar:
    providers = available_providers()
    if not providers:
        st.error("No API key found. Add one to your .env file.")
        st.stop()
    provider = st.selectbox("Provider", providers)
    st.caption(f"Model: {get_model(provider)}")


# ---------- Output shape (ready) ----------
class MCQ(BaseModel):
    question: str
    options: list[str]
    correct_option: str
    explanation: str


class QuestionSet(BaseModel):
    questions: list[MCQ]


# ---------- Inputs (ready) ----------
subject = st.text_input("Subject", "Data Structures")
topic = st.text_input("Topic", "Stacks and Queues")
notes = st.text_area("Paste your notes (optional). If given, questions must come only from these notes.", height=150)

col1, col2, col3 = st.columns(3)
num_questions = col1.number_input("Number of questions", 1, 20, 5)
difficulty = col2.selectbox("Difficulty", ["Easy", "Medium", "Hard"])
bloom_level = col3.selectbox("Bloom's level", ["Remember", "Understand", "Apply", "Analyze"])
audience = st.selectbox("Students", ["First-year UG", "Second/Third-year UG", "Final-year UG", "PG"])

# ---------- YOUR PART: write the prompts ----------
SYSTEM_PROMPT = "TODO: who is writing these questions, and what rules must every question follow?"


def build_prompt():
    # Available inputs: subject, topic, notes, num_questions, difficulty, bloom_level, audience
    # Think about:
    #   - if notes are given, questions must come only from the notes
    #   - the output has 4 options and correct_option must match one option exactly
    #   - what makes a bad MCQ? ("all of the above", two correct answers, ...)
    return f"""TODO"""
# ---------- END OF YOUR PART ----------


# ---------- Generate and display (ready) ----------
if st.button("Generate questions", type="primary"):
    prompt = build_prompt()
    if "TODO" in SYSTEM_PROMPT + prompt:
        st.warning("Write SYSTEM_PROMPT and build_prompt() first. Look for TODO in the code.")
        st.stop()

    with st.spinner("Writing questions..."):
        result = ask_structured(prompt, QuestionSet, system=SYSTEM_PROMPT, provider=provider)

    rows = []
    for i, q in enumerate(result.questions, 1):
        st.markdown(f"**Q{i}. {q.question}**")
        for letter, option in zip("ABCD", q.options):
            mark = " ✅" if option == q.correct_option else ""
            st.write(f"{letter}. {option}{mark}")
        st.caption(q.explanation)
        rows.append({"question": q.question, **{f"option_{l}": o for l, o in zip("ABCD", q.options)},
                     "answer": q.correct_option, "explanation": q.explanation})

    st.download_button("Download as CSV", pd.DataFrame(rows).to_csv(index=False), file_name="mcqs.csv")

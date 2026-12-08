"""
Build Your Own 5: Answer Evaluator with Rubric
Run from this folder:  streamlit run Lab2_Build_Your_Own_5_Answer_Evaluator.py

Your task: write SYSTEM_PROMPT and build_prompt(). Everything else is ready.
The AI suggests marks. The teacher always makes the final decision.
"""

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


st.set_page_config(page_title="Answer Evaluator", page_icon="✔️")
st.title("✔️ Answer Evaluator")
st.caption("Suggests marks and feedback using your rubric. The final decision stays with the teacher.")

with st.sidebar:
    providers = available_providers()
    if not providers:
        st.error("No API key found. Add one to your .env file.")
        st.stop()
    provider = st.selectbox("Provider", providers)
    st.caption(f"Model: {get_model(provider)}")


# ---------- Output shape (ready) ----------
class CriterionScore(BaseModel):
    criterion: str
    marks_awarded: float
    max_marks: float
    comment: str


class Evaluation(BaseModel):
    scores: list[CriterionScore]
    total_marks: float
    strengths: list[str]
    missing_points: list[str]
    feedback_to_student: str


# ---------- Inputs (ready) ----------
question = st.text_area("Question", "Explain the difference between a stack and a queue with one real-life example of each.", height=70)
rubric = st.text_area(
    "Rubric (criterion: marks)",
    "Definition of stack (LIFO): 1\nDefinition of queue (FIFO): 1\nCorrect real-life example of each: 2\nClarity of explanation: 1",
    height=110,
)
model_answer = st.text_area(
    "Model answer (optional)",
    "A stack follows Last In First Out; the last element added is removed first, like a pile of plates. "
    "A queue follows First In First Out; the first element added is removed first, like a ticket counter line.",
    height=90,
)
student_answer = st.text_area(
    "Student answer",
    "Stack is LIFO and queue is FIFO. Stack example is undo in MS Word. Queue is like people standing in line.",
    height=90,
)

# ---------- YOUR PART: write the prompts ----------
SYSTEM_PROMPT = "TODO: how should a fair examiner behave? (rubric, partial credit, limits)"


def build_prompt():
    # Available inputs: question, rubric, model_answer (may be empty), student_answer
    # Think about:
    #   - one score per rubric criterion, never above its maximum
    #   - credit for correct ideas written in different words
    #   - feedback the student can act on, in a kind tone
    return f"""TODO"""
# ---------- END OF YOUR PART ----------


# ---------- Generate and display (ready) ----------
if st.button("Evaluate", type="primary"):
    prompt = build_prompt()
    if "TODO" in SYSTEM_PROMPT + prompt:
        st.warning("Write SYSTEM_PROMPT and build_prompt() first. Look for TODO in the code.")
        st.stop()

    with st.spinner("Evaluating..."):
        result = ask_structured(prompt, Evaluation, system=SYSTEM_PROMPT, provider=provider)

    max_total = sum(s.max_marks for s in result.scores)
    st.metric("Suggested marks", f"{result.total_marks:g} / {max_total:g}")

    st.table([s.model_dump() for s in result.scores])

    col1, col2 = st.columns(2)
    col1.subheader("Strengths")
    for s in result.strengths:
        col1.markdown(f"- {s}")
    col2.subheader("Missing")
    for m in result.missing_points:
        col2.markdown(f"- {m}")

    st.subheader("Feedback to student")
    st.info(result.feedback_to_student)

"""
Research Paper Explainer
Run from this folder:  streamlit run Lab2_Paper_Explainer_App.py
"""

import os

import streamlit as st
from pypdf import PdfReader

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


MAX_CHARS = 40000  # about 10,000 tokens; keeps long papers inside free-tier limits

st.set_page_config(page_title="Paper Explainer", page_icon="📄")
st.title("📄 Research Paper Explainer")
st.caption("Upload a paper and get a summary or explanation in the style you need.")


# ---------- Sidebar: model and options ----------
with st.sidebar:
    st.header("Model")
    providers = available_providers()
    if not providers:
        st.error("No API key found. Add one to your .env file.")
        st.stop()
    provider = st.selectbox("Provider", providers)
    st.caption(f"Model: {get_model(provider)}")

    st.header("Options")
    mode = st.radio(
        "What do you want?",
        ["Summary", "Explain in simple terms", "Methodology walkthrough", "Strengths and limitations"],
    )
    audience = st.selectbox(
        "Audience",
        ["Undergraduate students", "Postgraduate students", "Faculty / researchers", "Non-technical reader"],
    )
    length = st.select_slider("Length", ["Short", "Medium", "Detailed"], value="Medium")
    style = st.selectbox("Style", ["Bullet points", "Paragraphs", "Table where useful"])
    language = st.selectbox("Language", ["English", "Hindi", "Marathi"])


# ---------- Read the PDF ----------
def read_pdf(file):
    reader = PdfReader(file)
    return "\n".join(page.extract_text() or "" for page in reader.pages)


uploaded = st.file_uploader("Upload a research paper (PDF)", type="pdf")
use_sample = st.checkbox("Or use the sample paper", value=uploaded is None)

if uploaded:
    paper_text = read_pdf(uploaded)
elif use_sample:
    paper_text = read_pdf("data/sample_paper.pdf")
else:
    st.info("Upload a PDF to begin.")
    st.stop()

if not paper_text.strip():
    st.error("No text found. This PDF is probably scanned images, which need OCR first.")
    st.stop()

words = len(paper_text.split())
st.write(f"Extracted **{words:,} words** (about {len(paper_text) // 4:,} tokens).")
if len(paper_text) > MAX_CHARS:
    st.warning("Long paper: only the first part is sent to the model to stay within free-tier limits.")
    paper_text = paper_text[:MAX_CHARS]

with st.expander("See extracted text"):
    st.text(paper_text[:3000] + ("..." if len(paper_text) > 3000 else ""))


# ---------- Prompts ----------
SYSTEM_PROMPT = (
    "You are an expert research mentor who explains academic papers clearly. "
    "Use only the content of the paper. If something is not in the paper, say so. "
    "Never invent results, numbers or references."
)

TASKS = {
    "Summary": "Summarise the paper: problem, method, data, key results (with numbers) and conclusion.",
    "Explain in simple terms": (
        "Explain what this paper is about and why it matters, as if to someone new to the field. "
        "Use one everyday analogy. Explain any technical term the first time it appears."
    ),
    "Methodology walkthrough": (
        "Walk through the methodology step by step: data, preprocessing, models or techniques, "
        "evaluation metrics and why each choice was made."
    ),
    "Strengths and limitations": (
        "List the strengths of the paper, its limitations (stated and ones you notice), "
        "and 3 ideas for future work."
    ),
}

LENGTHS = {"Short": "about 100 words", "Medium": "about 250 words", "Detailed": "about 500 words"}


def build_prompt(text):
    return f"""{TASKS[mode]}

Audience: {audience}
Length: {LENGTHS[length]}
Format: {style}
Write the answer in {language}.

Paper:
{text}"""


# ---------- Generate ----------
if st.button("Generate", type="primary"):
    with st.spinner("Reading the paper..."):
        result = st.write_stream(ask_stream(build_prompt(paper_text), system=SYSTEM_PROMPT, provider=provider))

    st.download_button("Download as text", result, file_name="paper_explanation.md")

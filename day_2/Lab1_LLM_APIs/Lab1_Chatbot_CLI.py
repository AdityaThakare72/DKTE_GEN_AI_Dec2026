"""
Terminal chatbot. Run from this folder:  python Lab1_Chatbot_CLI.py
Type 'quit' to stop.
"""

import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

PROVIDER = os.getenv("LLM_PROVIDER", "gemini")

PROVIDERS = {
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/", "GEMINI_API_KEY", "gemini-flash-latest"),
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY", "openai/gpt-oss-20b"),
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY", "openai/gpt-4o-mini"),
}

base_url, key_name, model = PROVIDERS[PROVIDER]
client = OpenAI(base_url=base_url, api_key=os.getenv(key_name))

history = [
    {"role": "system", "content": "You are a friendly teaching assistant for college faculty. Keep replies short."}
]

print(f"Chatbot using {model}. Type 'quit' to stop.\n")

while True:
    user_input = input("You: ").strip()
    if user_input.lower() in ("quit", "exit"):
        break
    if not user_input:
        continue

    history.append({"role": "user", "content": user_input})

    stream = client.chat.completions.create(model=model, messages=history, stream=True)

    print("Bot: ", end="")
    reply = ""
    for chunk in stream:
        if chunk.choices and chunk.choices[0].delta.content:
            piece = chunk.choices[0].delta.content
            print(piece, end="", flush=True)
            reply += piece
    print("\n")

    history.append({"role": "assistant", "content": reply})

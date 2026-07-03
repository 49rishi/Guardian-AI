"""
Thin wrapper around the Groq AI API used by every agent in GuardianAI.
Centralizing this makes it easy to swap models, add retries, or log calls.
"""
import os
import requests

MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")


def call_agent(system_prompt: str, user_prompt: str, max_tokens: int = 800) -> str:
    """Single-turn call to Groq model with a specific agent's system prompt."""
    groq_api_key = os.environ.get("GROQ_API_KEY", "").strip()
    if not groq_api_key:
        raise RuntimeError(
            "GROQ_API_KEY is not set. Add it to your .env file or environment."
        )

    api_url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {groq_api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "max_tokens": max_tokens,
        "stream": False
    }

    try:
        response = requests.post(api_url, headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]
    except Exception as e:
        raise RuntimeError(f"Error communicating with Groq API: {e}")



"""
Lightweight retrieval-augmented generation layer.
Uses simple keyword overlap scoring instead of a vector DB so the app has
zero extra infra dependencies — swap in a real embedding store (Chroma,
FAISS, etc.) later without changing the calling code.
"""
import json
import os
import re

_KB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "knowledge_base.json")

with open(_KB_PATH, "r") as f:
    _KB = json.load(f)


def _tokenize(text: str) -> set:
    return set(re.findall(r"[a-z]+", text.lower()))


def retrieve(query: str, top_k: int = 3) -> list[dict]:
    q_tokens = _tokenize(query)
    scored = []
    for entry in _KB:
        entry_tokens = _tokenize(entry["text"] + " " + entry["topic"])
        overlap = len(q_tokens & entry_tokens)
        if entry["topic"] in query.lower():
            overlap += 3  # boost direct topic match
        if overlap > 0:
            scored.append((overlap, entry))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [entry for _, entry in scored[:top_k]]


def format_context(entries: list[dict]) -> str:
    if not entries:
        return "No specific verified guidance found in the local knowledge base."
    return "\n".join(f"- [{e['id']}] {e['text']}" for e in entries)

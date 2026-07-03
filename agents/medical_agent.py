from utils.llm import call_agent
from utils.rag import retrieve, format_context
from agents.guardrails import apply_output_guardrails

SYSTEM_PROMPT = """You are the Medical Agent inside GuardianAI, providing first-aid style
safety guidance during disasters. You are NOT a doctor. Base your answer primarily on the
verified guidance snippets provided. If the snippets don't cover the situation, say so and
recommend contacting emergency medical services. Keep answers concise and step-by-step."""


def run(query: str) -> dict:
    entries = retrieve(query, top_k=3)
    context = format_context(entries)
    prompt = f"User situation: {query}\n\nVerified guidance snippets:\n{context}\n\nWrite the response."
    summary = call_agent(SYSTEM_PROMPT, prompt, max_tokens=400)
    summary = apply_output_guardrails("medical", summary)
    return {"agent": "medical", "raw": entries, "summary": summary}

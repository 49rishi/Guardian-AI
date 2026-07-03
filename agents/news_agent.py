from utils.llm import call_agent
from utils.data_sources import get_news
from agents.guardrails import apply_output_guardrails

SYSTEM_PROMPT = """You are the News Verification Agent inside GuardianAI.
Given a list of news items with their sources, assess credibility (official agency vs
regional outlet vs social media repost) and summarize what's likely reliable vs what
needs independent confirmation. Be explicit about uncertainty."""


def run(query: str) -> dict:
    raw = get_news(query)
    prompt = f"Topic: {query}\nNews items: {raw}\n\nWrite the credibility assessment."
    summary = call_agent(SYSTEM_PROMPT, prompt, max_tokens=350)
    summary = apply_output_guardrails("news_verification", summary)
    return {"agent": "news_verification", "raw": raw, "summary": summary}

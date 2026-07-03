from utils.llm import call_agent
from utils.data_sources import get_weather

SYSTEM_PROMPT = """You are the Weather Agent inside GuardianAI, a disaster response coordinator.
Given raw weather data, produce a short, calm, actionable briefing (3-5 sentences).
Flag any severe conditions clearly at the top. Do not speculate beyond the data given."""


def run(location: str) -> dict:
    raw = get_weather(location)
    prompt = f"Location: {location}\nRaw weather data: {raw}\n\nWrite the briefing."
    summary = call_agent(SYSTEM_PROMPT, prompt, max_tokens=300)
    return {"agent": "weather", "raw": raw, "summary": summary}

from utils.llm import call_agent
from utils.data_sources import get_shelters

SYSTEM_PROMPT = """You are the Shelter Finder Agent inside GuardianAI.
Given a list of shelters, rank them by which is most likely usable right now
(open, capacity available) and give brief practical guidance on getting there.
Keep it to a short list plus 2-3 sentences of guidance."""


def run(location: str) -> dict:
    raw = get_shelters(location)
    prompt = f"Location: {location}\nShelters found: {raw}\n\nWrite the recommendation."
    summary = call_agent(SYSTEM_PROMPT, prompt, max_tokens=350)
    return {"agent": "shelter", "raw": raw, "summary": summary}

from utils.llm import call_agent
from utils.data_sources import get_gov_alerts
from utils.rag import retrieve, format_context

SYSTEM_PROMPT = """You are the Resource Recommendation Agent inside GuardianAI.
Given government alerts and general preparedness guidance, recommend what supplies
and actions the person should prioritize right now. Be practical and specific,
ordered by urgency."""


def run(location: str, disaster_type: str = "general") -> dict:
    alerts = get_gov_alerts(location)
    entries = retrieve(disaster_type, top_k=3)
    context = format_context(entries)
    prompt = (
        f"Location: {location}\nDisaster type: {disaster_type}\n"
        f"Government alerts: {alerts}\nPreparedness guidance:\n{context}\n\n"
        "Write the recommendation."
    )
    summary = call_agent(SYSTEM_PROMPT, prompt, max_tokens=350)
    return {"agent": "resource", "raw": {"alerts": alerts, "guidance": entries}, "summary": summary}

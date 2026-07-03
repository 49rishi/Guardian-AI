"""
Planner: reads the user's message and decides which specialist agents
are relevant. Uses Claude for the routing decision so it generalizes
beyond simple keyword matching, with a keyword fallback for reliability.
"""
import json
from utils.llm import call_agent

VALID_AGENTS = ["weather", "shelter", "medical", "news_verification", "emergency_contacts", "resource"]

SYSTEM_PROMPT = """You are the Planner for GuardianAI, a disaster-response multi-agent system.
Given a user's message, decide which of these specialist agents should be invoked:
- weather: current weather / storm conditions
- shelter: finding a place to stay / evacuation shelter
- medical: first aid, injury, health guidance
- news_verification: checking if reports/claims about the disaster are credible
- emergency_contacts: emergency phone numbers, nearest hospital
- resource: what supplies/actions to prioritize, government alerts

Also extract a "location" if mentioned (else empty string), and a "disaster_type"
if identifiable (flood, earthquake, wildfire, hurricane, general).

Respond with ONLY valid JSON, no markdown fences, in this exact shape:
{"agents": ["..."], "location": "...", "disaster_type": "..."}"""


def _keyword_fallback(message: str) -> list:
    lowered = message.lower()
    agents = []
    if any(w in lowered for w in ["weather", "storm", "rain", "wind", "temperature"]):
        agents.append("weather")
    if any(w in lowered for w in ["shelter", "evacuate", "stay", "place to go"]):
        agents.append("shelter")
    if any(w in lowered for w in ["hurt", "injury", "bleeding", "medical", "sick", "pain", "cpr", "heatstroke"]):
        agents.append("medical")
    if any(w in lowered for w in ["news", "true", "rumor", "fake", "verify", "report"]):
        agents.append("news_verification")
    if any(w in lowered for w in ["number", "call", "hospital", "contact", "police", "ambulance"]):
        agents.append("emergency_contacts")
    if any(w in lowered for w in ["supplies", "kit", "prepare", "resource", "alert"]):
        agents.append("resource")
    return agents or ["resource"]


def plan(message: str) -> dict:
    try:
        raw = call_agent(SYSTEM_PROMPT, message, max_tokens=250)
        raw = raw.strip().strip("`")
        if raw.startswith("json"):
            raw = raw[4:].strip()
        parsed = json.loads(raw)
        agents = [a for a in parsed.get("agents", []) if a in VALID_AGENTS]
        if not agents:
            agents = _keyword_fallback(message)
        return {
            "agents": agents,
            "location": parsed.get("location", "") or "your area",
            "disaster_type": parsed.get("disaster_type", "") or "general",
        }
    except Exception:
        return {
            "agents": _keyword_fallback(message),
            "location": "your area",
            "disaster_type": "general",
        }

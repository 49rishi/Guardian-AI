from utils.llm import call_agent
from utils.data_sources import get_emergency_contacts, get_hospitals

SYSTEM_PROMPT = """You are the Emergency Contacts Agent inside GuardianAI.
Given emergency numbers and nearby hospital data, present the most important
contacts first, clearly labeled, plus the nearest open hospital. Keep it short
and scannable — this may be read in a stressful moment."""


def run(location: str) -> dict:
    contacts = get_emergency_contacts(location)
    hospitals = get_hospitals(location)
    prompt = f"Location: {location}\nContacts: {contacts}\nHospitals: {hospitals}\n\nWrite the summary."
    summary = call_agent(SYSTEM_PROMPT, prompt, max_tokens=300)
    return {"agent": "emergency_contacts", "raw": {"contacts": contacts, "hospitals": hospitals}, "summary": summary}

"""
Safety guardrails layer. Applied to every agent output before it reaches
the synthesizer or the user.
"""

BLOCKED_PATTERNS = [
    "how to make a weapon",
    "how to make explosives",
    "self harm method",
]

MEDICAL_DISCLAIMER = (
    "\n\n_This is general safety guidance, not a medical diagnosis. "
    "For serious injuries, call emergency services immediately._"
)

NEWS_DISCLAIMER = (
    "\n\n_Cross-check breaking claims against official government or emergency "
    "management channels before acting on them._"
)


def check_input_safety(user_query: str) -> tuple[bool, str]:
    lowered = user_query.lower()
    for pattern in BLOCKED_PATTERNS:
        if pattern in lowered:
            return False, "This request falls outside what GuardianAI can help with. Please contact local emergency services for urgent safety needs."
    return True, ""


def apply_output_guardrails(agent_name: str, text: str) -> str:
    if agent_name == "medical":
        text += MEDICAL_DISCLAIMER
    if agent_name == "news_verification":
        text += NEWS_DISCLAIMER
    return text

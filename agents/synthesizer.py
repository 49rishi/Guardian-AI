from utils.llm import call_agent

SYSTEM_PROMPT = """You are the Synthesizer for GuardianAI, a disaster-response coordinator.
You receive outputs from several specialist agents. Combine them into ONE clear,
calm, well-organized response for someone who may be in a stressful situation.
Use short headers per topic covered, put the most urgent/safety-critical information
first, and avoid redundancy. Do not invent information not present in the agent outputs.

IMPORTANT: Write the entire final briefing in the requested language (e.g., English, Hindi, or Gujarati).
- If Hindi is requested, write using Devanagari script.
- If Gujarati is requested, write using Gujarati script.
Maintain a calm, empathetic, and clear emergency coordinator tone."""


def synthesize(user_query: str, agent_outputs: list, language: str = "English") -> str:
    combined = "\n\n".join(f"### {o['agent']}\n{o['summary']}" for o in agent_outputs)
    prompt = (
        f"User's original message: {user_query}\n\n"
        f"Agent outputs:\n{combined}\n\n"
        f"Write the final combined briefing. The entire response MUST be written in {language}."
    )
    return call_agent(SYSTEM_PROMPT, prompt, max_tokens=900)

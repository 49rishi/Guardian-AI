import json
from utils.llm import call_agent

SYSTEM_PROMPT = """You are the Analysis Agent for GuardianAI.
Given a location, weather conditions, active government alerts, news, and a user's emergency query, perform a structured disaster safety analysis.

Your response MUST be a valid JSON object. Do not include markdown formatting or backticks around the JSON.
Your JSON must strictly match this structure:
{
  "severity_score": "Low" | "Moderate" | "High" | "Critical",
  "severity_color": "🟢" | "🟡" | "🟠" | "🔴",
  "severity_reason": "Provide a brief 1-sentence reason for the score based on weather/alerts.",
  "secondary_risks": [
    {"risk": "Risk name (e.g. Landslides, Water Contamination)", "status": "High Risk" | "Moderate Risk" | "Low Risk", "action": "Brief actionable advice"},
    ...
  ],
  "checklist": [
    "Checklist item 1 tailored to the location/disaster (e.g. Move electronics upstairs)",
    "Checklist item 2...",
    ...
  ],
  "timeline": {
    "right_now": [
      "Immediate action item 1",
      "Immediate action item 2"
    ],
    "next_30_minutes": [
      "Preparation action item 1",
      "Preparation action item 2"
    ],
    "next_24_hours": [
      "Long term monitor/safety action item 1",
      "Long term monitor/safety action item 2"
    ]
  }
}
"""

def run(location: str, disaster_type: str, weather_summary: str, alerts: list, news: list, query: str) -> dict:
    prompt = (
        f"Location: {location}\n"
        f"Disaster Type: {disaster_type}\n"
        f"User Query: {query}\n"
        f"Weather Details: {weather_summary}\n"
        f"Government Alerts: {json.dumps(alerts)}\n"
        f"News Bulletins: {json.dumps(news)}\n\n"
        "Generate the structured disaster safety analysis."
    )
    
    try:
        raw = call_agent(SYSTEM_PROMPT, prompt, max_tokens=800)
        raw = raw.strip().strip("`")
        if raw.startswith("json"):
            raw = raw[4:].strip()
        parsed = json.loads(raw)
        
        # Validate critical keys are present
        for key in ["severity_score", "severity_color", "severity_reason", "secondary_risks", "checklist", "timeline"]:
            if key not in parsed:
                raise ValueError(f"Missing key in LLM output: {key}")
                
        return parsed
    except Exception as e:
        # Return fallback structure
        return {
            "severity_score": "Moderate",
            "severity_color": "🟡",
            "severity_reason": "Unable to calculate dynamic severity. Standard emergency warnings apply.",
            "secondary_risks": [
                {"risk": "Power Outages", "status": "Moderate Risk", "action": "Charge devices and locate flashlights."},
                {"risk": "Water Contamination", "status": "Moderate Risk", "action": "Drink bottled or boiled water only."}
            ],
            "checklist": [
                "Locate your emergency supply kit",
                "Ensure mobile phones and power banks are charged",
                "Monitor local emergency broadcasts and news reports",
                "Identify local shelters and evacuation routes"
            ],
            "timeline": {
                "right_now": ["Stay indoors and seek sturdy shelter.", "Confirm safety of immediate family members."],
                "next_30_minutes": ["Prepare your emergency go-bag.", "Check official channels for warning updates."],
                "next_24_hours": ["Avoid flooded roadways or downed power lines.", "Maintain contact with emergency coordinators."]
            }
        }

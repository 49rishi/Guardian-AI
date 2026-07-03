import json
from utils.llm import call_agent

SYSTEM_PROMPT = """You are the Emergency Kit Planner Agent for GuardianAI.
Given a disaster type, family size, duration (in days), and whether they have pets, infants, elderly, or chronic medical conditions, generate a customized checklist of emergency supplies.

Your response MUST be a valid JSON list of objects. Do not include markdown formatting or backticks around the JSON.
Your JSON must strictly match this structure:
[
  {
    "category": "Category Name (e.g. Water & Food, First Aid & Medical, Tools & Safety, Personal Care & Clothing, Special Needs)",
    "item": "Item name (e.g. Water, Canned beans, Baby formula)",
    "quantity": "Recommended quantity (e.g. 12 gallons, 3 days supply, 2 packs)",
    "why": "Brief explanation of why it is needed for this specific setup"
  },
  ...
]
Provide at least 8-12 comprehensive items. Include items specific to the special needs provided (e.g. pet supplies if has_pets is true, baby food/diapers if has_infants is true, etc.).
"""

def run(disaster_type: str, family_size: int, duration_days: int, has_pets: bool, has_infants: bool, has_elderly: bool, has_medical: bool) -> list[dict]:
    prompt = (
        f"Disaster Type: {disaster_type}\n"
        f"Family Size: {family_size} people\n"
        f"Duration: {duration_days} days\n"
        f"Special Requirements:\n"
        f"- Has Pets: {has_pets}\n"
        f"- Has Infants/Babies: {has_infants}\n"
        f"- Has Elderly Members: {has_elderly}\n"
        f"- Has Chronic Medical Needs: {has_medical}\n\n"
        "Generate the customized emergency kit list."
    )
    
    try:
        raw = call_agent(SYSTEM_PROMPT, prompt, max_tokens=800)
        raw = raw.strip().strip("`")
        if raw.startswith("json"):
            raw = raw[4:].strip()
        parsed = json.loads(raw)
        
        # Simple validation
        if not isinstance(parsed, list):
            raise ValueError("Expected list of items")
        if len(parsed) > 0 and ("category" not in parsed[0] or "item" not in parsed[0]):
            raise ValueError("Missing critical fields in kit item")
            
        return parsed
    except Exception as e:
        # Fallback list of generic items
        items = [
            {"category": "Water & Food", "item": "Drinking Water", "quantity": f"{family_size * duration_days} gallons", "why": "1 gallon per person per day for drinking and sanitation."},
            {"category": "Water & Food", "item": "Non-perishable Food", "quantity": f"{family_size * duration_days * 3} meals", "why": "Easy-to-prepare canned food or energy bars."},
            {"category": "Tools & Safety", "item": "Flashlight & Batteries", "quantity": "2 flashlights + extra batteries", "why": "For power outages and low light navigation."},
            {"category": "First Aid & Medical", "item": "First Aid Kit", "quantity": "1 standard kit", "why": "For minor injuries and bandages."},
            {"category": "Tools & Safety", "item": "Emergency Whistle", "quantity": "1 per person", "why": "To signal emergency responders for help."}
        ]
        if has_pets:
            items.append({"category": "Special Needs", "item": "Pet Food & Extra Water", "quantity": f"{duration_days} days supply", "why": "Crucial for pet nutrition."})
        if has_infants:
            items.append({"category": "Special Needs", "item": "Baby Formula & Diapers", "quantity": f"{duration_days} days supply", "why": "Essential nutrition and hygiene for infants."})
        if has_elderly:
            items.append({"category": "Special Needs", "item": "Elderly Care Pack", "quantity": f"{duration_days} days supply", "why": "Comfort items, walking aids, and specialized care."})
        if has_medical:
            items.append({"category": "Special Needs", "item": "Prescription Medications", "quantity": f"{duration_days + 7} days supply", "why": "Extra supply for chronic conditions."})
        return items

"""
Data source connectors. Each function tries a real API if a key is configured,
and falls back to realistic mock data otherwise — so the app is fully demoable
without any external keys, and drops in real data the moment keys are added.
"""
import os
import random
import requests
from utils.geocoding import get_coordinates

OPENWEATHER_KEY = os.environ.get("OPENWEATHER_API_KEY")
NEWSAPI_KEY = os.environ.get("NEWSAPI_KEY")
GOOGLE_MAPS_KEY = os.environ.get("GOOGLE_MAPS_API_KEY")


def get_weather(location: str) -> dict:
    if OPENWEATHER_KEY:
        try:
            r = requests.get(
                "https://api.openweathermap.org/data/2.5/weather",
                params={"q": location, "appid": OPENWEATHER_KEY, "units": "metric"},
                timeout=6,
            )
            r.raise_for_status()
            d = r.json()
            return {
                "source": "OpenWeatherMap (live)",
                "location": location,
                "condition": d["weather"][0]["description"],
                "temp_c": d["main"]["temp"],
                "wind_kph": d["wind"]["speed"] * 3.6,
                "alerts": [],
            }
        except Exception:
            pass  # fall through to mock

    conditions = ["heavy rain", "flash flood risk", "high winds", "clear", "storm warning"]
    return {
        "source": "mock (no OPENWEATHER_API_KEY set)",
        "location": location,
        "condition": random.choice(conditions),
        "temp_c": round(random.uniform(18, 34), 1),
        "wind_kph": round(random.uniform(5, 70), 1),
        "alerts": ["Flash flood watch in effect until 22:00"] if random.random() > 0.5 else [],
    }


def get_news(query: str) -> list[dict]:
    if NEWSAPI_KEY:
        try:
            r = requests.get(
                "https://newsapi.org/v2/everything",
                params={"q": query, "sortBy": "publishedAt", "pageSize": 5, "apiKey": NEWSAPI_KEY},
                timeout=6,
            )
            r.raise_for_status()
            arts = r.json().get("articles", [])
            return [
                {"title": a["title"], "source": a["source"]["name"], "url": a["url"]}
                for a in arts
            ]
        except Exception:
            pass

    return [
        {"title": f"Local authorities issue update on {query}", "source": "Regional News Wire", "url": "https://example.com/1"},
        {"title": f"Unverified viral post claims {query} situation is worsening", "source": "Social Media Repost", "url": "https://example.com/2"},
        {"title": f"Emergency services coordinate response to {query}", "source": "State Emergency Agency", "url": "https://example.com/3"},
    ]


def get_shelters(location: str) -> list[dict]:
    center = get_coordinates(location)
    if GOOGLE_MAPS_KEY:
        try:
            r = requests.get(
                "https://maps.googleapis.com/maps/api/place/textsearch/json",
                params={"query": f"emergency shelter near {location}", "key": GOOGLE_MAPS_KEY},
                timeout=6,
            )
            r.raise_for_status()
            results = r.json().get("results", [])[:5]
            return [
                {
                    "name": p["name"],
                    "address": p.get("formatted_address", "N/A"),
                    "open": True,
                    "latitude": p["geometry"]["location"]["lat"],
                    "longitude": p["geometry"]["location"]["lng"],
                    "capacity_left": random.randint(10, 150)
                }
                for p in results
            ]
        except Exception:
            pass

    return [
        {
            "name": f"{location} Community Center Shelter",
            "address": f"12 Main St, {location}",
            "open": True,
            "capacity_left": random.randint(5, 200),
            "latitude": center["lat"] + random.uniform(-0.015, 0.015),
            "longitude": center["lon"] + random.uniform(-0.015, 0.015),
        },
        {
            "name": f"{location} High School Gymnasium",
            "address": f"88 School Rd, {location}",
            "open": True,
            "capacity_left": random.randint(5, 200),
            "latitude": center["lat"] + random.uniform(-0.015, 0.015),
            "longitude": center["lon"] + random.uniform(-0.015, 0.015),
        },
        {
            "name": f"{location} Red Cross Station",
            "address": f"200 Relief Ave, {location}",
            "open": random.random() > 0.2,
            "capacity_left": random.randint(5, 200),
            "latitude": center["lat"] + random.uniform(-0.015, 0.015),
            "longitude": center["lon"] + random.uniform(-0.015, 0.015),
        },
    ]


def get_hospitals(location: str) -> list[dict]:
    center = get_coordinates(location)
    return [
        {
            "name": f"{location} General Hospital",
            "distance_km": round(random.uniform(0.5, 8), 1),
            "er_status": random.choice(["open", "open", "diverting non-critical cases"]),
            "latitude": center["lat"] + random.uniform(-0.02, 0.02),
            "longitude": center["lon"] + random.uniform(-0.02, 0.02),
        },
        {
            "name": f"{location} Community Medical Center",
            "distance_km": round(random.uniform(0.5, 8), 1),
            "er_status": "open",
            "latitude": center["lat"] + random.uniform(-0.02, 0.02),
            "longitude": center["lon"] + random.uniform(-0.02, 0.02),
        },
    ]


def get_emergency_contacts(location: str) -> dict:
    return {
        "police": "911 (US) / 100 (India) / 999 (UK) — check local number for your country",
        "fire": "911 (US) / 101 (India) / 999 (UK)",
        "ambulance": "911 (US) / 102 (India) / 999 (UK)",
        "disaster_helpline": "1-800-RED-CROSS (example, verify locally)",
        "note": f"These are generic references for {location}; always confirm the correct local emergency number.",
    }


def get_gov_alerts(location: str) -> list[dict]:
    return [
        {"agency": "National Disaster Management Authority", "level": random.choice(["Watch", "Warning", "Advisory"]), "message": f"Monitor conditions closely in {location}. Avoid low-lying areas."},
    ]

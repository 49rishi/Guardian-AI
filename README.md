# 🛡️ GuardianAI — AI Disaster Response Agent

A multi-agent emergency coordinator built with Streamlit and the Groq AI API.
A single user message (e.g. *"I'm in Ahmedabad and there's flooding, where can I shelter?"*)
is routed by a **planner agent** to the relevant specialists, each grounded in
tool data / a small verified-guidance knowledge base, and combined by a
**synthesizer agent** into one calm, actionable briefing.

## Architecture

```
User message
    │
    ▼
Planner Agent  ──► decides which specialists to call + extracts location/disaster type
    │
    ├─► Weather Agent              (weather data)
    ├─► Shelter Finder Agent       (shelter/maps data)
    ├─► Medical Agent              (RAG over safety knowledge base)
    ├─► News Verification Agent    (news data, credibility assessment)
    ├─► Emergency Contacts Agent   (hospital + emergency number data)
    └─► Resource Recommendation Agent (gov alerts + RAG)
    │
    ▼
Synthesizer Agent ──► one combined, prioritized briefing
    │
    ▼
Safety Guardrails ──► input filtering + disclaimers on medical/news output
```

Every "MCP tool" (weather, news, maps, hospital search, gov alerts) is implemented
in `utils/data_sources.py`. Each function tries a **real API if a key is configured**
and **falls back to realistic mock data** otherwise — so the whole app is demoable
with zero external keys, and upgrades to live data the moment you add keys.

## Setup

```bash
cd guardianai
python3 -m venv venv && source venv/bin/activate   # optional but recommended
pip install -r requirements.txt
cp .env.example .env
# edit .env and add your GROQ_API_KEY (required)
# OPENWEATHER_API_KEY / NEWSAPI_KEY / GOOGLE_MAPS_API_KEY are optional
streamlit run app.py
```

## Project structure

```
guardianai/
├── app.py                       # Streamlit UI + orchestration loop
├── agents/
│   ├── planner.py                # Routes query → relevant agents
│   ├── synthesizer.py            # Combines agent outputs into final briefing
│   ├── guardrails.py              # Input/output safety checks
│   ├── weather_agent.py
│   ├── shelter_agent.py
│   ├── medical_agent.py           # RAG-grounded
│   ├── news_agent.py              # Credibility assessment
│   ├── emergency_contacts_agent.py
│   └── resource_agent.py          # RAG-grounded
├── utils/
│   ├── llm.py                     # Groq AI API wrapper
│   ├── data_sources.py            # Weather/News/Maps/Hospital/Alerts (real-or-mock)
│   └── rag.py                     # Keyword-overlap retriever over knowledge_base.json
├── data/
│   └── knowledge_base.json        # Verified disaster/first-aid guidance snippets
├── requirements.txt
└── .env.example
```

## AI features implemented

- **Multi-agent reasoning** — planner dynamically selects which specialists run per query, synthesizer merges their outputs.
- **RAG** — medical and resource agents ground responses in `data/knowledge_base.json` via keyword-overlap retrieval (swap for a vector DB like Chroma/FAISS later without changing call sites).
- **Verified responses** — news agent explicitly separates official-agency sources from social-media reposts; disclaimers appended to medical/news output.
- **Safety guardrails** — input filtering blocks disallowed requests; medical output always carries a "not a diagnosis, call emergency services" disclaimer.

## Extending to real MCP tools

Swap any function body in `utils/data_sources.py` for a real MCP client call
(e.g. an MCP weather server, government alert feed, or hospital directory API) —
the agents that consume them don't need to change since they operate on the
same dict/list shapes.

## Notes / known limitations

- RAG here is intentionally lightweight (keyword overlap) to avoid heavy
  dependencies — good enough for demo, upgrade to embeddings for production scale.
- Emergency numbers in `get_emergency_contacts` are illustrative; always verify
  the correct local number for the user's actual country/region.
- This is a hackathon/portfolio-grade safety tool, not a certified emergency
  service — the UI and agent prompts make this explicit to end users.

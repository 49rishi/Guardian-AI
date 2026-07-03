import os
import streamlit as st
import pandas as pd
import json
from dotenv import load_dotenv

load_dotenv()

from agents.planner import plan
from agents.synthesizer import synthesize
from agents.guardrails import check_input_safety
from agents import (
    weather_agent, 
    shelter_agent, 
    medical_agent, 
    news_agent, 
    emergency_contacts_agent, 
    resource_agent,
    analysis_agent,
    kit_agent
)
from utils.data_sources import get_weather, get_gov_alerts, get_news
from utils.pdf_generator import generate_emergency_pdf
from utils.llm import call_agent

# --- Agent Configurations ---
AGENT_RUNNERS = {
    "weather": lambda p: weather_agent.run(p["location"]),
    "shelter": lambda p: shelter_agent.run(p["location"]),
    "medical": lambda p: medical_agent.run(p["message"]),
    "news_verification": lambda p: news_agent.run(p["disaster_type"] or p["location"]),
    "emergency_contacts": lambda p: emergency_contacts_agent.run(p["location"]),
    "resource": lambda p: resource_agent.run(p["location"], p["disaster_type"]),
}

AGENT_LABELS = {
    "weather": "⛅ Weather Agent",
    "shelter": "🏠 Shelter Finder Agent",
    "medical": "🩺 Medical Agent",
    "news_verification": "📰 News Verification Agent",
    "emergency_contacts": "☎️ Emergency Contacts Agent",
    "resource": "🎒 Resource Recommendation Agent",
}

st.set_page_config(page_title="GuardianAI — Disaster Response Coordinator", page_icon="🛡️", layout="wide")

# --- Premium dark emergency theme ---
st.markdown("""
<style>
.stApp { background-color: #0b0f14; color: #e6e6e6; }
section[data-testid="stSidebar"] { background-color: #10151b; }
.agent-card {
    background-color: #161c24;
    border-left: 4px solid #ff4b4b;
    border-radius: 6px;
    padding: 14px 18px;
    margin-bottom: 14px;
}
.badge {
    display:inline-block; padding:2px 10px; border-radius:12px;
    background:#ff4b4b22; color:#ff6b6b; font-size:0.8em; margin-bottom:6px;
}
</style>
""", unsafe_allow_html=True)

st.title("🛡️ GuardianAI")
st.caption("Multi-agent AI disaster response coordinator — weather, shelter, medical, news verification, contacts, and resources in one place.")

if not os.environ.get("GROQ_API_KEY"):
    st.warning("⚠️ GROQ_API_KEY is not set. Add it to a `.env` file before running queries.", icon="⚠️")

# --- Language Selection ---
LANG_LABELS = {
    "English": "English",
    "Hindi (हिन्दी)": "Hindi",
    "Gujarati (ગુજરાતી)": "Gujarati"
}

with st.sidebar:
    st.header("Settings")
    selected_lang_label = st.selectbox("Select Language / भाषा / ભાષા", list(LANG_LABELS.keys()))
    selected_lang = LANG_LABELS[selected_lang_label]
    
    st.divider()
    st.header("About")
    st.write(
        "GuardianAI routes your message to specialist agents (weather, shelter, "
        "medical, news verification, emergency contacts, resources), each grounded "
        "in tool data and a verified-guidance knowledge base, then synthesizes one "
        "combined briefing in your chosen language."
    )
    st.divider()
    st.subheader("Try an example")
    examples = [
        "I'm in Ahmedabad and there's flooding near my house, where can I shelter?",
        "My neighbor is bleeding badly from a fall, what do I do?",
        "Is it true a dam broke upstream? I saw it on social media.",
        "What supplies should I prepare for an incoming hurricane in Miami?",
    ]
    for ex in examples:
        if st.button(ex, use_container_width=True):
            st.session_state["pending_query"] = ex

# --- Initialize session states ---
if "history" not in st.session_state:
    st.session_state["history"] = []
if "emergency_kit" not in st.session_state:
    st.session_state["emergency_kit"] = None
if "missing_person_result" not in st.session_state:
    st.session_state["missing_person_result"] = None

# --- Define Tabs ---
tab_briefing, tab_kit, tab_missing, tab_guide = st.tabs([
    "🛡️ Emergency Coordinator", 
    "🎒 Emergency Kit Planner", 
    "📢 Missing Person Portal", 
    "📚 Offline Guide"
])

# ==========================================
# TAB 1: EMERGENCY COORDINATOR
# ==========================================
with tab_briefing:
    # Render chat history
    for msg in st.session_state["history"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if "analysis" in msg:
                # Display analysis elements
                analysis = msg["analysis"]
                
                # Severity Banner
                severity = analysis.get("severity_score", "Moderate")
                color_map = {"Critical": "#f44336", "High": "#ff9800", "Moderate": "#ffeb3b", "Low": "#4caf50"}
                text_color = "#000000" if severity == "Moderate" else "#ffffff"
                st.markdown(f"""
                <div style="background-color: #1a1e24; border-left: 5px solid {color_map.get(severity, 'yellow')}; padding: 12px; border-radius: 5px; margin-top: 10px; margin-bottom: 15px;">
                    <span style="font-size: 1.15em; font-weight: bold; color: {color_map.get(severity, 'yellow')}">{analysis.get('severity_color', '🟡')} {severity} Severity Level</span>
                    <p style="margin: 5px 0 0 0; font-size: 0.95em; color: #d0d0d0;">{analysis.get('severity_reason', '')}</p>
                </div>
                """, unsafe_allow_html=True)
                
                # Checklist and Risk Assessment
                col_check, col_risk = st.columns([1, 1])
                with col_check:
                    st.markdown("##### 📋 Personalized Safety Checklist")
                    for i, item in enumerate(analysis.get("checklist", [])):
                        st.checkbox(item, key=f"hist_check_{msg.get('id', 0)}_{i}", value=False)
                
                with col_risk:
                    st.markdown("##### ⚠️ Secondary Risk Assessment")
                    for risk in analysis.get("secondary_risks", []):
                        status = risk.get("status", "Moderate Risk")
                        status_color = "#4caf50" if "Low" in status else ("#ff9800" if "Moderate" in status else "#f44336")
                        st.markdown(f"""
                        <div style="background-color: #12161c; padding: 10px; border-radius: 4px; border-left: 3px solid {status_color}; margin-bottom: 8px;">
                            <strong style="color: #ffffff;">{risk.get('risk', 'Unknown Risk')}</strong> - <span style="color: {status_color}; font-weight: bold;">{status}</span><br/>
                            <span style="font-size: 0.85em; color: #b0b0b0;">Action: {risk.get('action', 'N/A')}</span>
                        </div>
                        """, unsafe_allow_html=True)
                
                # Timeline
                st.markdown("##### ⏱️ Critical Safety Timeline")
                t = analysis.get("timeline", {})
                t_col1, t_col2, t_col3 = st.columns(3)
                with t_col1:
                    st.markdown('<div style="background-color: #1e1313; padding: 12px; border-radius: 6px; border-top: 3px solid #f44336; height: 100%; min-height: 120px;">'
                                '<h6 style="color: #f44336; margin-top:0; font-weight: bold;">🚨 RIGHT NOW</h6>' + 
                                "".join(f"<p style='font-size:0.85em; margin-bottom:5px; color:#e0e0e0;'>• {a}</p>" for a in t.get("right_now", [])) + 
                                '</div>', unsafe_allow_html=True)
                with t_col2:
                    st.markdown('<div style="background-color: #1f1811; padding: 12px; border-radius: 6px; border-top: 3px solid #ff9800; height: 100%; min-height: 120px;">'
                                '<h6 style="color: #ff9800; margin-top:0; font-weight: bold;">⏱️ NEXT 30 MINUTES</h6>' + 
                                "".join(f"<p style='font-size:0.85em; margin-bottom:5px; color:#e0e0e0;'>• {a}</p>" for a in t.get("next_30_minutes", [])) + 
                                '</div>', unsafe_allow_html=True)
                with t_col3:
                    st.markdown('<div style="background-color: #111e14; padding: 12px; border-radius: 6px; border-top: 3px solid #4caf50; height: 100%; min-height: 120px;">'
                                '<h6 style="color: #4caf50; margin-top:0; font-weight: bold;">📅 NEXT 24 HOURS</h6>' + 
                                "".join(f"<p style='font-size:0.85em; margin-bottom:5px; color:#e0e0e0;'>• {a}</p>" for a in t.get("next_24_hours", [])) + 
                                '</div>', unsafe_allow_html=True)
                
                # Interactive Map
                if "map_df" in msg:
                    st.markdown("##### 🗺️ Resource & Evacuation Map")
                    map_df = pd.DataFrame(msg["map_df"])
                    st.map(map_df, latitude="lat", longitude="lon", color="color", size=20)
                    st.caption("🔵 Blue = Emergency Shelters | 🔴 Red = Hospitals")
                
                # PDF Download button
                if "pdf_bytes" in msg:
                    st.download_button(
                        label="📥 Download PDF Emergency Report",
                        data=msg["pdf_bytes"],
                        file_name=f"GuardianAI_Briefing_{msg.get('id', 0)}.pdf",
                        mime="application/pdf",
                        key=f"dl_pdf_{msg.get('id', 0)}"
                    )

    # Chat input
    query = st.chat_input("Describe your situation (e.g. location, hazard, what you need)...")
    if "pending_query" in st.session_state:
        query = st.session_state.pop("pending_query")

    if query:
        msg_id = len(st.session_state["history"])
        st.session_state["history"].append({"role": "user", "content": query, "id": msg_id})
        with st.chat_message("user"):
            st.markdown(query)

        safe, reason = check_input_safety(query)
        if not safe:
            with st.chat_message("assistant"):
                st.error(reason)
            st.session_state["history"].append({"role": "assistant", "content": reason, "id": msg_id + 1})
        elif not os.environ.get("GROQ_API_KEY"):
            st.error("Cannot process — GROQ_API_KEY is not configured.")
        else:
            with st.chat_message("assistant"):
                # 1. Routing and Planning
                with st.spinner("Planning response — deciding which agents to consult..."):
                    plan_result = plan(query)
                    plan_result["message"] = query

                st.markdown(f"**Agents consulted:** {', '.join(AGENT_LABELS[a] for a in plan_result['agents'])}")

                # 2. Run Specialist Agents
                outputs = []
                shelters_list = []
                hospitals_list = []
                for agent_name in plan_result["agents"]:
                    with st.spinner(f"Running {AGENT_LABELS[agent_name]}..."):
                        try:
                            result = AGENT_RUNNERS[agent_name](plan_result)
                            outputs.append(result)
                            
                            # Cache shelter/hospital results for mapping
                            if agent_name == "shelter":
                                shelters_list = result["raw"]
                            elif agent_name == "emergency_contacts":
                                hospitals_list = result["raw"].get("hospitals", [])
                        except Exception as e:
                            st.warning(f"{AGENT_LABELS[agent_name]} failed: {e}")

                # Display raw outputs in expander
                with st.expander("🔍 Individual agent outputs"):
                    for o in outputs:
                        st.markdown(f'<div class="agent-card"><span class="badge">{AGENT_LABELS[o["agent"]]}</span><br>{o["summary"]}</div>', unsafe_allow_html=True)

                # 3. Background Data Fetching & Safety Analysis
                with st.spinner("Analyzing hazard severity, risks, checklist, and timeline..."):
                    weather_data = get_weather(plan_result["location"])
                    alerts_data = get_gov_alerts(plan_result["location"])
                    news_data = get_news(plan_result["disaster_type"] or plan_result["location"])
                    
                    weather_summary = f"{weather_data.get('condition', 'unknown')}, {weather_data.get('temp_c', 20)}°C, wind {weather_data.get('wind_kph', 10)} km/h"
                    
                    # Run the analysis agent
                    analysis_res = analysis_agent.run(
                        plan_result["location"],
                        plan_result["disaster_type"],
                        weather_summary,
                        alerts_data,
                        news_data,
                        query
                    )

                # 4. Synthesizer (respecting chosen language)
                with st.spinner(f"Synthesizing final briefing in {selected_lang}..."):
                    final = synthesize(query, outputs, selected_lang) if outputs else "I couldn't determine how to help with that — could you add more detail (location, situation)?"

                st.markdown("---")
                st.markdown("### 🛡️ GuardianAI Briefing")
                st.markdown(final)

                # Display Severity Score
                severity = analysis_res.get("severity_score", "Moderate")
                color_map = {"Critical": "#f44336", "High": "#ff9800", "Moderate": "#ffeb3b", "Low": "#4caf50"}
                st.markdown(f"""
                <div style="background-color: #1a1e24; border-left: 5px solid {color_map.get(severity, 'yellow')}; padding: 12px; border-radius: 5px; margin-top: 10px; margin-bottom: 15px;">
                    <span style="font-size: 1.15em; font-weight: bold; color: {color_map.get(severity, 'yellow')}">{analysis_res.get('severity_color', '🟡')} {severity} Severity Level</span>
                    <p style="margin: 5px 0 0 0; font-size: 0.95em; color: #d0d0d0;">{analysis_res.get('severity_reason', '')}</p>
                </div>
                """, unsafe_allow_html=True)

                # Display Checklist & Risk Assessment Side-by-Side
                col_check, col_risk = st.columns([1, 1])
                with col_check:
                    st.markdown("##### 📋 Personalized Safety Checklist")
                    for i, item in enumerate(analysis_res.get("checklist", [])):
                        st.checkbox(item, key=f"current_check_{msg_id}_{i}", value=False)
                
                with col_risk:
                    st.markdown("##### ⚠️ Secondary Risk Assessment")
                    for risk in analysis_res.get("secondary_risks", []):
                        status = risk.get("status", "Moderate Risk")
                        status_color = "#4caf50" if "Low" in status else ("#ff9800" if "Moderate" in status else "#f44336")
                        st.markdown(f"""
                        <div style="background-color: #12161c; padding: 10px; border-radius: 4px; border-left: 3px solid {status_color}; margin-bottom: 8px;">
                            <strong style="color: #ffffff;">{risk.get('risk', 'Unknown Risk')}</strong> - <span style="color: {status_color}; font-weight: bold;">{status}</span><br/>
                            <span style="font-size: 0.85em; color: #b0b0b0;">Action: {risk.get('action', 'N/A')}</span>
                        </div>
                        """, unsafe_allow_html=True)

                # Display Action Timeline
                st.markdown("##### ⏱️ Critical Safety Timeline")
                t = analysis_res.get("timeline", {})
                t_col1, t_col2, t_col3 = st.columns(3)
                with t_col1:
                    st.markdown('<div style="background-color: #1e1313; padding: 12px; border-radius: 6px; border-top: 3px solid #f44336; height: 100%; min-height: 120px;">'
                                '<h6 style="color: #f44336; margin-top:0; font-weight: bold;">🚨 RIGHT NOW</h6>' + 
                                "".join(f"<p style='font-size:0.85em; margin-bottom:5px; color:#e0e0e0;'>• {a}</p>" for a in t.get("right_now", [])) + 
                                '</div>', unsafe_allow_html=True)
                with t_col2:
                    st.markdown('<div style="background-color: #1f1811; padding: 12px; border-radius: 6px; border-top: 3px solid #ff9800; height: 100%; min-height: 120px;">'
                                '<h6 style="color: #ff9800; margin-top:0; font-weight: bold;">⏱️ NEXT 30 MINUTES</h6>' + 
                                "".join(f"<p style='font-size:0.85em; margin-bottom:5px; color:#e0e0e0;'>• {a}</p>" for a in t.get("next_30_minutes", [])) + 
                                '</div>', unsafe_allow_html=True)
                with t_col3:
                    st.markdown('<div style="background-color: #111e14; padding: 12px; border-radius: 6px; border-top: 3px solid #4caf50; height: 100%; min-height: 120px;">'
                                '<h6 style="color: #4caf50; margin-top:0; font-weight: bold;">📅 NEXT 24 HOURS</h6>' + 
                                "".join(f"<p style='font-size:0.85em; margin-bottom:5px; color:#e0e0e0;'>• {a}</p>" for a in t.get("next_24_hours", [])) + 
                                '</div>', unsafe_allow_html=True)

                # Process and Plot Map Data
                map_df_data = []
                for sh in shelters_list:
                    if "latitude" in sh:
                        map_df_data.append({
                            "lat": sh["latitude"],
                            "lon": sh["longitude"],
                            "name": sh["name"],
                            "type": "Emergency Shelter",
                            "color": "#4169e1"  # Blue
                        })
                for ho in hospitals_list:
                    if "latitude" in ho:
                        map_df_data.append({
                            "lat": ho["latitude"],
                            "lon": ho["longitude"],
                            "name": ho["name"],
                            "type": "Hospital",
                            "color": "#ff4b4b"  # Red
                        })
                
                msg_map_df = None
                if map_df_data:
                    st.markdown("##### 🗺️ Resource & Evacuation Map")
                    msg_map_df = pd.DataFrame(map_df_data)
                    st.map(msg_map_df, latitude="lat", longitude="lon", color="color", size=20)
                    st.caption("🔵 Blue = Emergency Shelters | 🔴 Red = Hospitals")

                # Generate PDF Briefing
                pdf_payload = {
                    "location": plan_result["location"],
                    "disaster_type": plan_result["disaster_type"],
                    "severity": severity,
                    "briefing": final,
                    "weather": weather_data,
                    "shelters": shelters_list,
                    "hospitals": hospitals_list,
                    "checklist": analysis_res.get("checklist", []),
                    "timeline": t,
                    "language": selected_lang
                }
                
                pdf_bytes = None
                try:
                    pdf_bytes = generate_emergency_pdf(pdf_payload)
                    st.download_button(
                        label="📥 Download PDF Emergency Report",
                        data=pdf_bytes,
                        file_name=f"GuardianAI_Briefing_{msg_id + 1}.pdf",
                        mime="application/pdf",
                        key=f"dl_pdf_current_{msg_id + 1}"
                    )
                except Exception as pdf_ex:
                    st.warning(f"Could not generate PDF: {pdf_ex}")

                # Save assistant's response to history
                hist_entry = {
                    "role": "assistant",
                    "content": final,
                    "analysis": analysis_res,
                    "id": msg_id + 1
                }
                if msg_map_df is not None:
                    hist_entry["map_df"] = map_df_data
                if pdf_bytes is not None:
                    hist_entry["pdf_bytes"] = pdf_bytes
                st.session_state["history"].append(hist_entry)

# ==========================================
# TAB 2: EMERGENCY KIT PLANNER
# ==========================================
with tab_kit:
    st.header("🎒 Customized Emergency Kit Generator")
    st.write("Generate a custom checklist of items needed for safety based on household size, length of self-sufficiency, and medical profiles.")
    
    col_k1, col_k2 = st.columns([1, 1])
    with col_k1:
        kit_disaster = st.selectbox(
            "Disaster Scenario Context",
            ["General Emergency", "Flood", "Earthquake", "Wildfire", "Hurricane", "Severe Winter Storm / Blizzard", "Extreme Heatwave"]
        )
        kit_family = st.slider("Household Size (number of people)", 1, 10, value=2)
        kit_duration = st.slider("Self-Sufficiency Period (days)", 1, 14, value=3)
        
    with col_k2:
        st.write("Special Household Needs:")
        has_pets = st.checkbox("Include Pets (Dog, Cat, etc.)", value=False)
        has_infants = st.checkbox("Include Infants / Babies (under 2 years)", value=False)
        has_elderly = st.checkbox("Include Elderly Family Members", value=False)
        has_medical = st.checkbox("Include Chronic Illness / Medical Supplies", value=False)

    if st.button("🎒 Generate Customized Kit Checklist", use_container_width=True):
        with st.spinner("Generating custom emergency kit checklist..."):
            kit_result = kit_agent.run(
                kit_disaster, 
                kit_family, 
                kit_duration, 
                has_pets, 
                has_infants, 
                has_elderly, 
                has_medical
            )
            st.session_state["emergency_kit"] = kit_result

    # Display emergency kit if loaded
    if st.session_state["emergency_kit"]:
        st.subheader("Your Personalized Checklist")
        st.caption("Mark items as packed as you organize your kit:")
        
        # Group items by category
        categories = {}
        for item in st.session_state["emergency_kit"]:
            cat = item.get("category", "General Supplies")
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(item)
            
        # Draw checklists
        for cat_name, cat_items in categories.items():
            st.markdown(f"#### {cat_name}")
            for item in cat_items:
                lbl = f"**{item.get('item', 'Item')}** - *Qty: {item.get('quantity', 'N/A')}* — {item.get('why', '')}"
                st.checkbox(lbl, key=f"kit_{cat_name}_{item.get('item')}")
        
        # Clear button
        if st.button("Clear Kit Checklist"):
            st.session_state["emergency_kit"] = None
            st.rerun()

# ==========================================
# TAB 3: MISSING PERSON PORTAL
# ==========================================
with tab_missing:
    st.header("📢 Missing Person Bulletin & Share Portal")
    st.write("Generate a structured bulletin report and rapid-share social media post to coordinate rescue efforts with emergency teams or online networks.")

    col_m1, col_m2 = st.columns([1, 1])
    with col_m1:
        mp_name = st.text_input("Missing Person Full Name", placeholder="Jane Doe")
        mp_age = st.number_input("Age", 0, 110, value=25)
        mp_gender = st.selectbox("Gender", ["Female", "Male", "Other", "Prefer not to say"])
        mp_contact = st.text_input("Emergency Contact Number", placeholder="Police Emergency (100 / 911) or Family Contact")
        mp_photo = st.file_uploader("Upload Photograph (Optional)", type=["jpg", "png", "jpeg"])

    with col_m2:
        mp_last_seen = st.text_input("Last Seen Location", placeholder="Kalupur Train Station, Ahmedabad, Gujarat")
        mp_time = st.text_input("Last Seen Date & Time", placeholder="July 3rd, around 10:30 AM")
        mp_desc = st.text_area("Physical Description & Clothing Details", placeholder="Height 5'6\", slim build, wearing a blue cotton shirt and white sneakers. Scar on right forehead.")

    if st.button("📢 Generate Missing Person Bulletin", use_container_width=True):
        if not mp_name or not mp_last_seen or not mp_contact:
            st.error("Please fill in the minimum required details: Name, Last Seen Location, and Contact Number.")
        else:
            with st.spinner("Drafting bulletin and social media templates..."):
                prompt = (
                    f"Create a structured Missing Person Alert and a short social media post (max 280 characters with hashtags) for:\n"
                    f"Name: {mp_name}\n"
                    f"Age: {mp_age}\n"
                    f"Gender: {mp_gender}\n"
                    f"Last Seen: {mp_last_seen} at {mp_time}\n"
                    f"Physical Description: {mp_desc}\n"
                    f"Contact Info: {mp_contact}\n\n"
                    "Respond with a JSON object containing:\n"
                    '{"bulletin": "Markdown bulletin details...", "social_post": "Social post text with hashtags"}'
                )
                
                try:
                    raw_res = call_agent(
                        "You are an Emergency Communications Coordinator. Produce clean, clear alert copy.",
                        prompt,
                        max_tokens=600
                    )
                    raw_res = raw_res.strip().strip("`")
                    if raw_res.startswith("json"):
                        raw_res = raw_res[4:].strip()
                    parsed_res = json.loads(raw_res)
                    st.session_state["missing_person_result"] = parsed_res
                except Exception as e:
                    # Fallback bulletin
                    fallback_bulletin = f"""
### 🚨 MISSING PERSON BULLETIN: {mp_name.upper()}
- **Age / Gender:** {mp_age} / {mp_gender}
- **Last Seen:** {mp_last_seen} on {mp_time}
- **Description:** {mp_desc}
- **Contact:** Call emergency services immediately or {mp_contact}.
"""
                    fallback_social = f"🚨 URGENT: Missing Person {mp_name}. Last seen near {mp_last_seen} on {mp_time}. If seen, please contact {mp_contact} immediately. Please RT to spread word. #MissingPerson #GuardianAI"
                    st.session_state["missing_person_result"] = {"bulletin": fallback_bulletin, "social_post": fallback_social}

    # Show missing person output
    if st.session_state["missing_person_result"]:
        res = st.session_state["missing_person_result"]
        
        st.divider()
        st.markdown("### Generated Emergency Alert Poster")
        
        # Poster Container
        col_img, col_alert = st.columns([1, 2])
        with col_img:
            if mp_photo:
                st.image(mp_photo, caption=f"Last photo of {mp_name}", use_column_width=True)
            else:
                # Placeholder red icon
                st.markdown("""
                <div style="background-color: #1e1313; border: 2px dashed #f44336; border-radius: 6px; padding: 50px 10px; text-align: center;">
                    <span style="font-size: 3em;">🚨</span><br/>
                    <span style="color: #f44336; font-weight: bold;">NO PHOTO PROVIDED</span>
                </div>
                """, unsafe_allow_html=True)
                
        with col_alert:
            st.markdown(f"""
            <div style="background-color: #1a0f0f; border: 3px solid #f44336; border-radius: 6px; padding: 15px; margin-bottom: 15px;">
                <h2 style="color: #f44336; text-align: center; margin-top:0;">🚨 URGENT MISSING ALERT 🚨</h2>
                <h3 style="color: #ffffff; text-align: center; margin-bottom: 20px;">{mp_name.upper()}</h3>
                <p style="color: #e0e0e0;">{res.get('bulletin', '').replace('\n', '<br/>')}</p>
            </div>
            """, unsafe_allow_html=True)

        st.subheader("📱 Social Media Share Draft (Click to copy)")
        st.code(res.get("social_post", ""), language="markdown")
        
        # Download text bulletin button
        full_text_report = f"MISSING PERSON BULLETIN: {mp_name.upper()}\n"
        full_text_report += f"=========================================\n"
        full_text_report += f"Age: {mp_age} | Gender: {mp_gender}\n"
        full_text_report += f"Last Seen Location: {mp_last_seen}\n"
        full_text_report += f"Last Seen Time: {mp_time}\n"
        full_text_report += f"Description: {mp_desc}\n"
        full_text_report += f"Urgent Contact Info: {mp_contact}\n"
        full_text_report += f"=========================================\n"
        full_text_report += f"Social Post Draft: {res.get('social_post')}\n"
        
        st.download_button(
            label="📥 Download Alert Poster (Text)",
            data=full_text_report,
            file_name=f"MISSING_ALERT_{mp_name.replace(' ', '_')}.txt",
            mime="text/plain",
            use_container_width=True
        )
        
        if st.button("Clear Missing Person Portal"):
            st.session_state["missing_person_result"] = None
            st.rerun()

# ==========================================
# TAB 4: OFFLINE EMERGENCY GUIDE
# ==========================================
with tab_guide:
    st.header("📚 Offline Safety & First Aid Guide")
    st.write("Browse and search verified safety guidelines and first aid procedures. This tab works completely client-side and requires no internet connection or API keys.")

    # Load Knowledge Base
    kb_path = os.path.join(os.path.dirname(__file__), "data", "knowledge_base.json")
    try:
        with open(kb_path, "r", encoding="utf-8") as f:
            kb_data = json.load(f)
    except Exception as e:
        st.error(f"Could not load knowledge base: {e}")
        kb_data = []

    col_g1, col_g2 = st.columns([2, 1])
    with col_g1:
        search_query = st.text_input("🔍 Search guidelines by keyword (e.g. cpr, bleed, electricity)", placeholder="Type keyword to filter...")
    with col_g2:
        # Extract unique topics
        topics = ["All Topics"] + sorted(list(set(item.get("topic", "general").lower() for item in kb_data)))
        selected_topic = st.selectbox("Filter by Category", topics)

    # Filter items client-side
    filtered_items = []
    for item in kb_data:
        topic = item.get("topic", "general").lower()
        text = item.get("text", "").lower()
        
        # Apply topic filter
        if selected_topic != "All Topics" and topic != selected_topic.lower():
            continue
            
        # Apply search query filter
        if search_query:
            q = search_query.lower().strip()
            if q not in text and q not in topic:
                continue
                
        filtered_items.append(item)

    # Display items
    if filtered_items:
        st.markdown(f"Showing **{len(filtered_items)}** verified emergency guidelines:")
        
        # Grid layout using containers
        icons = {
            "flood": "🌊", 
            "earthquake": "🫨", 
            "wildfire": "🔥", 
            "hurricane": "🌀", 
            "medical": "🩺", 
            "general": "🎒"
        }
        
        for item in filtered_items:
            item_topic = item.get("topic", "general").lower()
            icon = icons.get(item_topic, "🛡️")
            
            st.markdown(f"""
            <div style="background-color: #161c24; border-left: 4px solid #4a90e2; padding: 12px; border-radius: 6px; margin-bottom: 12px;">
                <span style="font-size: 1.05em; font-weight: bold; color: #4a90e2;">{icon} {item_topic.upper()} - {item.get('id', 'GUIDE')}</span>
                <p style="margin: 6px 0 0 0; font-size: 0.95em; line-height: 1.45; color: #e6e6e6;">{item.get('text', '')}</p>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.info("No matching emergency guidelines found. Try searching for keywords like 'cpr', 'driving', 'electronics', or 'evacuate'.")

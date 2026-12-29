"""
Streamlit Web UI for Phoenix Resorts AI Booking Assistant
Course: DLMAIPAIUC01 - AI Use Case Project (Phase 2 Demo)
Student: Himanshu Saxena (Matr. No.: 9219463)

Run with:
  streamlit run streamlit_app.py
"""

import hmac
import os
import re
import streamlit as st
from dotenv import load_dotenv

# Load local environment configuration (.env)
load_dotenv()


def get_secret(key: str, default: str | None = None) -> str | None:
    """Read a secret from Streamlit Secrets first, falling back to environment variables."""
    try:
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return os.getenv(key, default)


# Sync Streamlit Cloud secrets into os.environ for Google ADK / GenAI SDK
for env_key in ("GOOGLE_API_KEY", "GEMINI_MODEL"):
    val = get_secret(env_key)
    if val:
        os.environ[env_key] = val


def sync_slots_from_adk_events(events_list: list, slots: dict) -> None:
    """Extract authoritative slot values directly from ADK tool calls and responses."""
    for event in events_list:
        content = getattr(event, "content", None)
        parts = getattr(content, "parts", None) or []
        for part in parts:
            fc = getattr(part, "function_call", None)
            if fc:
                fname = getattr(fc, "name", "")
                fargs = dict(getattr(fc, "args", {}) or {})
                if fname == "calculate_booking_summary":
                    if fargs.get("guest_name"):
                        slots["Guest Name"] = str(fargs["guest_name"]).strip().title()
                    if fargs.get("check_in_date"):
                        slots["Check-In"] = str(fargs["check_in_date"])
                    if fargs.get("check_out_date"):
                        slots["Check-Out"] = str(fargs["check_out_date"])
                    if fargs.get("guest_count") is not None:
                        slots["Guests"] = str(fargs["guest_count"])
                    if fargs.get("room_type"):
                        slots["Room Type"] = str(fargs["room_type"])
                    if "breakfast_included" in fargs:
                        slots["Breakfast"] = (
                            "Included ($20/guest/night)"
                            if fargs["breakfast_included"]
                            else "No (Room-only)"
                        )
                    if fargs.get("payment_preference"):
                        slots["Payment"] = str(fargs["payment_preference"])

            fr = getattr(part, "function_response", None)
            if fr:
                fname = getattr(fr, "name", "")
                resp = getattr(fr, "response", None)
                if not isinstance(resp, dict):
                    continue

                if fname == "validate_booking_dates":
                    if resp.get("is_valid"):
                        slots["Check-In"] = str(resp.get("check_in", slots["Check-In"]))
                        slots["Check-Out"] = str(resp.get("check_out", slots["Check-Out"]))
                    else:
                        slots["Check-In"] = "Invalid (retry needed)"
                        slots["Check-Out"] = "Invalid (retry needed)"

                elif fname == "validate_guest_count":
                    if resp.get("is_valid"):
                        slots["Guests"] = str(resp.get("guest_count", slots["Guests"]))
                    else:
                        slots["Guests"] = "Invalid (retry needed)"

                elif fname == "calculate_booking_summary" and resp.get("success"):
                    slots["Guest Name"] = str(resp.get("guest_name", slots["Guest Name"]))
                    slots["Check-In"] = str(resp.get("check_in_date", slots["Check-In"]))
                    slots["Check-Out"] = str(resp.get("check_out_date", slots["Check-Out"]))
                    slots["Guests"] = str(resp.get("guest_count", slots["Guests"]))
                    slots["Room Type"] = str(resp.get("room_type", slots["Room Type"]))
                    slots["Breakfast"] = (
                        "Included ($20/guest/night)"
                        if resp.get("breakfast_included")
                        else "No (Room-only)"
                    )
                    slots["Payment"] = str(resp.get("payment_preference", slots["Payment"]))
                    booking_ref = resp.get("booking_reference", "")
                    slots["Booking Status"] = (
                        f"Confirmed ({booking_ref})" if booking_ref else "Confirmed"
                    )


def sync_slots_from_dialogue(user_input: str, prev_bot_msg: str, reply_text: str, slots: dict) -> None:
    """Context-aware fallback to keep sidebar slots updated across multi-turn intake."""
    lower_in = user_input.lower().strip()
    lower_prev = prev_bot_msg.lower()

    # 1. ISO Dates (any year, e.g. 2026-12-01, 2027-01-05)
    dates = re.findall(r"\b20\d{2}-\d{2}-\d{2}\b", user_input)
    if len(dates) >= 2 and slots["Check-In"] in ("Not provided", "Invalid (retry needed)"):
        slots["Check-In"] = dates[0]
        slots["Check-Out"] = dates[1]

    # 2. Guest Name (explicit intro or direct answer to a name prompt)
    name_match = re.search(
        r"(?:my name is|i am|i'm|this is|under the name)\s+([A-Za-z][A-Za-z'\-]+(?:\s+[A-Za-z][A-Za-z'\-]+){0,2})",
        user_input,
        re.IGNORECASE,
    )
    if name_match:
        candidate = name_match.group(1).strip()
        if candidate.lower() not in ("looking", "booking", "here", "interested", "trying"):
            slots["Guest Name"] = candidate.title()
    elif (
        slots["Guest Name"] == "Not provided"
        and "name" in lower_prev
        and not re.search(r"\d", user_input)
        and 1 <= len(user_input.split()) <= 3
    ):
        slots["Guest Name"] = user_input.strip().title()

    # 3. Guest Count
    guest_match = re.search(r"\b(\d+)\s*(?:guests?|people|persons?|adults?)\b", lower_in)
    if guest_match:
        slots["Guests"] = guest_match.group(1)
    elif (
        slots["Guests"] in ("Not provided", "Invalid (retry needed)")
        and ("guest" in lower_prev or "how many" in lower_prev)
        and re.fullmatch(r"\d+", lower_in)
    ):
        slots["Guests"] = lower_in

    # 4. Room Type
    room_options = [
        ("Standard King", ["standard king", "standard"]),
        ("Deluxe King Room", ["deluxe king room", "deluxe king", "deluxe"]),
        ("Executive Suite", ["executive suite", "executive"]),
        ("Family Suite", ["family suite", "family"]),
    ]
    for canonical, aliases in room_options:
        if any(alias in lower_in for alias in aliases):
            slots["Room Type"] = canonical
            break

    # 5. Breakfast Preference
    if any(p in lower_in for p in ("no breakfast", "without breakfast", "room-only", "room only")):
        slots["Breakfast"] = "No (Room-only)"
    elif "breakfast" in lower_in:
        slots["Breakfast"] = "Included ($20/guest/night)"
    elif "breakfast" in lower_prev and slots["Breakfast"] == "Not confirmed":
        if re.search(r"\b(yes|yeah|yep|sure|include|please|with)\b", lower_in):
            slots["Breakfast"] = "Included ($20/guest/night)"
        elif re.search(r"\b(no|nope|nah|without|skip)\b", lower_in):
            slots["Breakfast"] = "No (Room-only)"

    # 6. Payment Preference
    if "credit card" in lower_in or re.search(r"\bcredit\b", lower_in):
        slots["Payment"] = "Credit Card"
    elif "debit card" in lower_in or re.search(r"\bdebit\b", lower_in):
        slots["Payment"] = "Debit Card"
    elif any(p in lower_in for p in ("pay at hotel", "at the hotel", "at hotel", "cash")):
        slots["Payment"] = "Pay at Hotel"
    elif ("payment" in lower_prev or "pay" in lower_prev) and "card" in lower_in:
        slots["Payment"] = "Card"

    # 7. Booking Reference from assistant reply (backup if not already set by tool response)
    ref_match = re.search(r"\b(PR-\d+)\b", reply_text)
    if ref_match:
        slots["Booking Status"] = f"Confirmed ({ref_match.group(1)})"
    elif "confirmed" in reply_text.lower() and not slots["Booking Status"].startswith("Confirmed"):
        slots["Booking Status"] = "Confirmed"


# Page configuration
st.set_page_config(
    page_title="Phoenix Resorts | AI Assistant",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling (Modern Tech / Hospitality Hybrid)
st.markdown("""
<style>
    .main { background-color: #0F172A; }
    .stChatMessage { border-radius: 10px; margin-bottom: 10px; }
    .status-card {
        background-color: #1E293B;
        border-left: 4px solid #F59E0B;
        padding: 12px;
        border-radius: 6px;
        margin-bottom: 12px;
    }
    .metric-badge {
        background-color: #334155;
        color: #38BDF8;
        padding: 4px 8px;
        border-radius: 4px;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)


def check_password() -> bool:
    """Gate access behind a shared password stored in Streamlit Secrets or .env."""
    if st.session_state.get("password_ok"):
        return True

    expected_password = get_secret("APP_PASSWORD")
    if not expected_password or expected_password == "your_access_password_here":
        st.error(
            "⚠️ APP_PASSWORD is not configured. Please add `APP_PASSWORD` to "
            "Streamlit Cloud **Secrets** (or your local `.env` file) to protect this app."
        )
        return False

    st.title("🏨 Phoenix Resorts — Authorized Demo Access")
    st.caption("Please enter the access password to launch PhoenixBot.")

    entered = st.text_input("Access Password", type="password", key="login_password_input")
    if entered:
        if hmac.compare_digest(entered, expected_password):
            st.session_state["password_ok"] = True
            st.rerun()
        st.error("Incorrect password. Please try again.")
    return False


# Block execution before any Gemini API / ADK initialization for unauthorized visitors
if not check_password():
    st.stop()

# Verify API configuration
api_key = os.getenv("GOOGLE_API_KEY")
if not api_key or api_key == "your_gemini_api_key_here":
    st.error("⚠️ GOOGLE_API_KEY is not set. Please add your key to Streamlit Secrets or your local `.env` file.")
    st.stop()

# Initialize Agent & Runner
@st.cache_resource
def get_adk_runner():
    from google.adk.runners import Runner
    from google.adk.sessions import InMemorySessionService
    from agent import agent
    session_service = InMemorySessionService()
    return Runner(
        agent=agent,
        app_name="phoenix_resorts_booking_app",
        session_service=session_service,
        auto_create_session=True
    )

try:
    runner = get_adk_runner()
except Exception as e:
    runner = None
    st.warning(f"Note: Running in preview mode ({e}). Ensure google-adk is installed.")

# Session State Initialization
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Welcome to Phoenix Resorts! I am PhoenixBot, your booking concierge. How may I assist your stay with us today?"}
    ]
if "turn_count" not in st.session_state:
    st.session_state.turn_count = 0
if "session_id" not in st.session_state:
    st.session_state.session_id = "streamlit_session_001"
if "extracted_slots" not in st.session_state:
    st.session_state.extracted_slots = {
        "Guest Name": "Not provided",
        "Check-In": "Not provided",
        "Check-Out": "Not provided",
        "Guests": "Not provided",
        "Room Type": "Not selected",
        "Breakfast": "Not confirmed",
        "Payment": "Not confirmed",
        "Booking Status": "Pending Intake"
    }

MAX_TURNS = 10

# ----------------- SIDEBAR: SYSTEM TELEMETRY & TEST HARNESS -----------------
with st.sidebar:
    st.title("🏨 PhoenixBot Panel")
    st.caption("DLMAIPAIUC01 — Phase 2 Development Demo")
    
    # Dialogue Turn Budget Gauge
    turns_used = st.session_state.turn_count
    turn_pct = min(turns_used / MAX_TURNS, 1.0)
    st.subheader("Turn Budget Monitor")
    st.progress(turn_pct)
    st.write(f"**Requests {turns_used} of {MAX_TURNS}** {'(Budget Exceeded)' if turns_used >= MAX_TURNS else ''}")
    
    st.divider()
    
    # Live Slot Inspection Card
    st.subheader("📋 Extracted Booking Details")
    with st.container():
        st.markdown(f"""
        <div class="status-card">
            <b>Guest Name:</b> {st.session_state.extracted_slots['Guest Name']}<br>
            <b>Check-In:</b> {st.session_state.extracted_slots['Check-In']}<br>
            <b>Check-Out:</b> {st.session_state.extracted_slots['Check-Out']}<br>
            <b>Guest Count:</b> {st.session_state.extracted_slots['Guests']}<br>
            <b>Room Type:</b> {st.session_state.extracted_slots['Room Type']}<br>
            <b>Breakfast:</b> {st.session_state.extracted_slots['Breakfast']}<br>
            <b>Payment:</b> {st.session_state.extracted_slots['Payment']}<br>
            <b>Status:</b> <span class="metric-badge">{st.session_state.extracted_slots['Booking Status']}</span>
        </div>
        """, unsafe_allow_html=True)
        
    st.divider()
    
    # 1-Click Tutor Test Scenarios
    st.subheader("🧪 Automated Test Presets")
    st.caption("Click to execute the test scenarios:")
    
    if st.button("Test 1: Full Booking Intake"):
        preset_msg = "Hello, I am Himanshu Saxena. I would like to book an Executive Suite for 2 guests from 2027-10-01 to 2027-10-05 with breakfast, paying by Credit Card."
        st.session_state.input_override = preset_msg

    if st.button("Test 2: Invalid Date Logic"):
        preset_msg = "Hi, I need a room from 2027-12-10 to 2027-12-05 for 2 people."
        st.session_state.input_override = preset_msg

    if st.button("Test 3: Missing Information"):
        preset_msg = "I want to reserve a room for next weekend."
        st.session_state.input_override = preset_msg
        
    if st.button("🔄 Reset Conversation"):
        st.session_state.messages = [
            {"role": "assistant", "content": "Welcome to Phoenix Resorts! I am PhoenixBot. How may I assist your stay today?"}
        ]
        st.session_state.turn_count = 0
        st.session_state.extracted_slots = {
            "Guest Name": "Not provided",
            "Check-In": "Not provided",
            "Check-Out": "Not provided",
            "Guests": "Not provided",
            "Room Type": "Not selected",
            "Breakfast": "Not confirmed",
            "Payment": "Not confirmed",
            "Booking Status": "Pending Intake"
        }
        st.rerun()

    if st.button("🔒 Lock App"):
        st.session_state["password_ok"] = False
        st.rerun()

# ----------------- MAIN CHAT DISPLAY & INPUT -----------------
active_model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
st.header("Phoenix Resorts — Booking Assistant")
st.markdown(f"*Orchestrated via **Google Agent Development Kit (ADK)** & **`{active_model}`** with Deterministic Python Tool Validation.*")

# Render conversation history
for msg in st.session_state.messages:
    avatar = "🏨" if msg["role"] == "assistant" else "👤"
    with st.chat_message(msg["role"], avatar=avatar):
        st.markdown(msg["content"])

# Handle User Input
user_input = None
if "input_override" in st.session_state:
    user_input = st.session_state.pop("input_override")
else:
    user_input = st.chat_input("Enter your reservation query here...")

if user_input:
    if st.session_state.turn_count >= MAX_TURNS:
        st.warning("⚠️ The 10-turn dialogue budget for this test session has ended.")
    else:
        # Capture previous assistant prompt before appending user message
        prev_bot_msg = ""
        for msg in reversed(st.session_state.messages):
            if msg["role"] == "assistant":
                prev_bot_msg = msg["content"]
                break

        # Increment turn count
        st.session_state.turn_count += 1
        
        # Append and display user message
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user", avatar="👤"):
            st.markdown(user_input)
            
        # Execute Google ADK Agent
        events_list = []
        with st.chat_message("assistant", avatar="🏨"):
            with st.spinner("Processing dialogue turn and executing deterministic validation tools..."):
                if runner:
                    try:
                        from google.genai import types
                        try:
                            part = types.Part.from_text(text=user_input)
                        except Exception:
                            part = types.Part(text=user_input)
                        content = types.Content(role="user", parts=[part])
                        
                        events_list = list(
                            runner.run(
                                user_id="streamlit_guest",
                                session_id=st.session_state.session_id,
                                new_message=content
                            )
                        )
                        reply_text = ""
                        for event in events_list:
                            if hasattr(event, "is_final_response") and event.is_final_response():
                                if getattr(event, "content", None) and getattr(event.content, "parts", None):
                                    for p in event.content.parts:
                                        if getattr(p, "text", None):
                                            reply_text += p.text
                            elif getattr(event, "text", None):
                                reply_text += event.text
                                
                        if not reply_text:
                            for event in events_list:
                                if getattr(event, "content", None) and getattr(event.content, "parts", None):
                                    for p in event.content.parts:
                                        if getattr(p, "text", None):
                                            reply_text += p.text
                                            
                        reply_text = reply_text.strip() or "PhoenixBot received your query."
                    except Exception as e:
                        reply_text = f"An execution error occurred while processing the request: {e}"
                else:
                    reply_text = "Simulated response: PhoenixBot verified input parameters."
                
                st.markdown(reply_text)
                st.session_state.messages.append({"role": "assistant", "content": reply_text})

                # Sync sidebar slots from both dialogue context and authoritative ADK tool events
                sync_slots_from_dialogue(
                    user_input, prev_bot_msg, reply_text, st.session_state.extracted_slots
                )
                if events_list:
                    sync_slots_from_adk_events(events_list, st.session_state.extracted_slots)

        st.rerun()

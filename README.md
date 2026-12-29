# Phoenix Resorts - AI Hotel Reservation Chatbot

**Task Choice:** Task 1 — Chatbot for Booking a Hotel Room  

---

## 1. System Overview

This repository contains the complete, working Python source code for a conversational AI booking assistant (**PhoenixBot**) designed for a fictional mid-scale resort (**Phoenix Resorts**). 

The chatbot combines **Google Agent Development Kit (ADK)** and a hosted **Gemini LLM** for natural language multi-slot extraction with **deterministic Python validation functions** to enforce business rules without hallucinations.

### Key Operational Features:
* **Google ADK Orchestration:** Code-first dialogue agent handling session context, tool invocation, and multi-turn state.
* **Zero-Shot Multi-Slot Extraction:** Extracts Guest Name, Check-in/Check-out dates, and Guest Count simultaneously from informal user utterances.
* **Room Categories & Preferences:** Supports 4 room categories (`Standard King`, `Deluxe King Room`, `Executive Suite`, `Family Suite`) and explicitly confirms breakfast ($20/guest/night) and payment preference before finalizing.
* **Deterministic Tool Logic (`tools.py`):** Strictly enforces temporal date logic (`check_out > check_in`, max 30 nights), guest capacity constraints (`1–10 guests`), and exact pricing formulas.
* **10-Turn Dialogue Budget:** Designed to complete full booking intake within a strict maximum of 10 conversational exchanges.
* **No Database / Payment Dependency:** Operates securely with fictitious data and synthetic reference numbers (`PR-XXXXX`).

---

## 2. Project Architecture & File Directory

```text
hotel_chatbot/
├── .env.example        # Environment variable template for Gemini API key
├── requirements.txt    # Python dependencies (google-adk, python-dotenv, pydantic, streamlit)
├── tools.py            # Deterministic Python validation & summary tools
├── agent.py            # Google ADK agent definition & system instructions
├── main.py             # Interactive local CLI terminal runner script
├── streamlit_app.py    # Interactive Streamlit web UI with live slot telemetry
├── test_chatbot.py     # Automated unit test suite (unittest)
└── README.md           # System manual & execution guide
```

---

## 3. Local Installation & Setup Guide

### Step 1: Prerequisites
* Python 3.10 or higher installed.
* Free **Google AI Studio API Key** (Get one at [aistudio.google.com](https://aistudio.google.com)).

### Step 2: Virtual Environment Setup
```bash
# Extract the project files and enter the directory
cd hotel_chatbot

# Create a virtual environment
python -m venv venv

# Activate virtual environment
# On Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# On macOS / Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Step 3: Environment Configuration
Copy `.env.example` to `.env` and insert your Gemini API key:
```bash
cp .env.example .env
```
Edit `.env`:
```text
GOOGLE_API_KEY=AIzaSyYourActualGeminiApiKeyHere
GEMINI_MODEL=gemini-3.5-flash-lite
APP_PASSWORD=your_access_password_here
```

---

## 4. Execution Options

### Option A: Streamlit Web UI (`streamlit_app.py`)
Launch the interactive web interface in your browser:
```bash
streamlit run streamlit_app.py
```

### Option B: Interactive CLI Terminal (`main.py`)
Run the terminal chat interface directly:
```bash
python main.py
```

### Option C: Google ADK Web Developer Playground (`adk web`)
Google ADK includes a built-in local web developer playground for debugging tool calls and inspecting session state:
```bash
adk web
```

---

## 5. Running Automated Unit Tests
To verify deterministic validation tools and price calculation logic:
```bash
python test_chatbot.py
```

---

## 6. Academic Integrity & Course Compliance
Developed strictly in compliance with the portfolio guidelines.

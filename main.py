"""
Local CLI Interactive Terminal Runner for Phoenix Resorts Chatbot
Course: DLMAIPAIUC01 - Project: AI Use Case
Student: Himanshu Saxena (Matr. No.: 9219463)

Usage:
  python main.py
"""

import asyncio
import os
import platform
import sys
from dotenv import load_dotenv

# Suppress Windows ProactorEventLoop closed-loop warning on exit
if platform.system() == "Windows":
    try:
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    except Exception:
        pass

# Ensure environment variables are loaded
load_dotenv()

def verify_api_key():
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key or api_key == "your_gemini_api_key_here":
        print("\n==========================================================================")
        print("ERROR: GOOGLE_API_KEY is not configured in your .env file!")
        print("Please copy .env.example to .env and set your free Gemini API key from:")
        print("https://aistudio.google.com")
        print("==========================================================================\n")
        sys.exit(1)

def run_local_terminal_chat():
    verify_api_key()
    
    from google.adk.runners import Runner
    from google.adk.sessions import InMemorySessionService
    from google.genai import types
    from agent import agent

    print("\n==========================================================================")
    print("      PHOENIX RESORTS - AI BOOKING ASSISTANT (PhoenixBot)                 ")
    print("      Powered by Google Agent Development Kit (ADK) & Gemini LLM          ")
    print("==========================================================================")
    print("Constraint: 10 Dialogue Turn Budget | Fictitious Data | Zero-Shot Extraction")
    print("Type 'exit' or 'quit' to terminate the session.\n")

    APP_NAME = "phoenix_resorts_booking_app"
    USER_ID = "guest_user_001"
    SESSION_ID = "local_demo_session_001"
    
    session_service = InMemorySessionService()
    runner = Runner(
        agent=agent,
        app_name=APP_NAME,
        session_service=session_service,
        auto_create_session=True
    )
    
    turn_count = 0
    max_turns = 10

    def query_agent(prompt_text: str) -> str:
        try:
            part = types.Part.from_text(text=prompt_text)
        except Exception:
            part = types.Part(text=prompt_text)
        content = types.Content(role="user", parts=[part])
        
        events = runner.run(
            user_id=USER_ID,
            session_id=SESSION_ID,
            new_message=content
        )
        
        reply = ""
        for event in events:
            if hasattr(event, "is_final_response") and event.is_final_response():
                if getattr(event, "content", None) and getattr(event.content, "parts", None):
                    for p in event.content.parts:
                        if getattr(p, "text", None):
                            reply += p.text
            elif getattr(event, "text", None):
                reply += event.text
                
        if not reply:
            for event in events:
                if getattr(event, "content", None) and getattr(event.content, "parts", None):
                    for p in event.content.parts:
                        if getattr(p, "text", None):
                            reply += p.text
        return reply.strip() or "I apologize, but I could not process your request. Please try again."

    # Initial greeting from agent
    greeting_prompt = "Hello! Greet the guest warmly and offer assistance with booking a room at Phoenix Resorts."
    try:
        greeting_reply = query_agent(greeting_prompt)
        print(f"PhoenixBot: {greeting_reply}\n")
    except Exception as e:
        print(f"Error initializing agent: {e}")
        return

    while turn_count < max_turns:
        turn_count += 1
        try:
            user_input = input(f"[Turn {turn_count}/{max_turns}] You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nExiting chat session. Goodbye!")
            break

        if not user_input:
            continue

        if user_input.lower() in ["exit", "quit"]:
            print("\nThank you for contacting Phoenix Resorts. Goodbye!")
            break

        try:
            reply = query_agent(user_input)
            print(f"\nPhoenixBot: {reply}\n")
        except Exception as e:
            print(f"\n[Execution Error]: {e}\n")
            break

    if turn_count >= max_turns:
        print("==========================================================================")
        print("NOTE: Maximum 10-turn dialogue budget reached for this demo session.")
        print("==========================================================================")

if __name__ == "__main__":
    run_local_terminal_chat()

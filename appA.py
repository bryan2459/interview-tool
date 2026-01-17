import streamlit as st
import requests
import json
from datetime import date

# ---------------- CONFIG ----------------
OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "phi"  # CPU-friendly model
MAX_USER_MESSAGES = 5  # max messages per interview

# ---------------- PAGE SETUP ----------------
st.set_page_config(page_title="Interview Chatbot", page_icon="💬")
st.title("Interview Chatbot")

# ---------------- SESSION STATE ----------------
st.session_state.setdefault("setup_complete", False)
st.session_state.setdefault("user_message_count", 0)
st.session_state.setdefault("chat_complete", False)
st.session_state.setdefault("feedback_shown", False)
st.session_state.setdefault("messages", [])
st.session_state.setdefault("name", "")
st.session_state.setdefault("experience", "")
st.session_state.setdefault("skills", "")
st.session_state.setdefault("level", "Junior")
st.session_state.setdefault("position", "Data Scientist")
st.session_state.setdefault("company", "Amazon")
st.session_state.setdefault("reload_toggle", False)  # used to force rerun

# ---------------- HELPER FUNCTIONS ----------------
def complete_setup():
    st.session_state.setup_complete = True
    system_msg = (
        f"You are an HR executive interviewing {st.session_state['name']} "
        f"with experience: {st.session_state['experience']} and skills: {st.session_state['skills']}. "
        f"Interview them for the position {st.session_state['level']} {st.session_state['position']} "
        f"at {st.session_state['company']}. "
        f"Ask only relevant interview questions, one at a time, no greetings."
    )
    st.session_state.messages.append({"role": "system", "content": system_msg})

def show_feedback():
    st.session_state.feedback_shown = True

def restart_app():
    """Clear all session state and force rerun without experimental_rerun"""
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    # Optional: reset reload toggle to trigger rerun
    st.session_state["reload_toggle"] = not st.session_state.get("reload_toggle", False)

# ---------------- SETUP STAGE ----------------
if not st.session_state.setup_complete:
    st.subheader("Personal Information")
    st.session_state["name"] = st.text_input(
        "Name", st.session_state["name"], placeholder="Enter your name"
    )
    st.session_state["experience"] = st.text_area(
        "Experience", st.session_state["experience"], placeholder="Describe your experience"
    )
    st.session_state["skills"] = st.text_area(
        "Skills", st.session_state["skills"], placeholder="List your skills"
    )

    st.subheader("Company and Position")
    col1, col2 = st.columns(2)
    with col1:
        st.session_state["level"] = st.radio(
            "Choose level",
            ["Junior", "Mid-level", "Senior"],
            index=["Junior", "Mid-level", "Senior"].index(st.session_state["level"]),
        )
    with col2:
        st.session_state["position"] = st.selectbox(
            "Choose a position",
            ["Data Scientist", "Data Engineer", "ML Engineer", "BI Analyst", "Financial Analyst"],
            index=[
                "Data Scientist",
                "Data Engineer",
                "ML Engineer",
                "BI Analyst",
                "Financial Analyst",
            ].index(st.session_state["position"]),
        )
    st.session_state["company"] = st.selectbox(
        "Select a Company",
        ["Amazon", "Meta", "Udemy", "365 Company", "Nestle", "LinkedIn", "Spotify"],
        index=["Amazon", "Meta", "Udemy", "365 Company", "Nestle", "LinkedIn", "Spotify"].index(
            st.session_state["company"]
        ),
    )

    if st.button("Start Interview", on_click=complete_setup):
        st.success("Setup complete! Starting interview...")

# ---------------- INTERVIEW STAGE ----------------
if st.session_state.setup_complete and not st.session_state.chat_complete and not st.session_state.feedback_shown:
    st.info("Start by introducing yourself 👋")

    # Display previous messages
    for msg in st.session_state.messages:
        if msg["role"] != "system":
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

    if st.session_state.user_message_count < MAX_USER_MESSAGES:
        if prompt := st.chat_input("Your response", max_chars=1000):
            st.session_state.messages.append({"role": "user", "content": prompt})
            st.chat_message("user").markdown(prompt)

            # Call Ollama API with spinner
            with st.spinner("Interviewer is thinking..."):
                payload = {"model": MODEL, "messages": st.session_state.messages, "stream": False}
                try:
                    response = requests.post(OLLAMA_URL, json=payload, timeout=180)
                    response.raise_for_status()
                    data = response.json()
                    assistant_msg = data.get("message", {}).get("content", "No response from model")
                except Exception as e:
                    assistant_msg = f"Error contacting Ollama API: {e}"

            st.chat_message("assistant").markdown(assistant_msg)
            st.session_state.messages.append({"role": "assistant", "content": assistant_msg})
            st.session_state.user_message_count += 1

    if st.session_state.user_message_count >= MAX_USER_MESSAGES:
        st.session_state.chat_complete = True

# ---------------- FEEDBACK STAGE ----------------
if st.session_state.chat_complete and not st.session_state.feedback_shown:
    if st.button("Get Feedback", on_click=show_feedback):
        st.info("Fetching feedback...")

if st.session_state.feedback_shown:
    st.subheader("Feedback")
    conversation_history = "\n".join(
        [f"{m['role']}: {m['content']}" for m in st.session_state.messages]
    )

    feedback_payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": """You are a helpful tool that provides feedback on an interviewee's performance.
Before the feedback, give a score from 1 to 10.
Follow this format:
Overall Score: //Your score
Feedback: //Your feedback
Do not ask any questions.""",
            },
            {"role": "user", "content": f"Evaluate this interview:\n{conversation_history}"},
        ],
        "stream": False,
    }

    try:
        feedback_response = requests.post(OLLAMA_URL, json=feedback_payload, timeout=180)
        feedback_response.raise_for_status()
        data = feedback_response.json()
        feedback_msg = data.get("message", {}).get("content", "No feedback returned")
    except Exception as e:
        feedback_msg = f"Error contacting Ollama API: {e}"

    st.write(feedback_msg)

    if st.button("Restart Interview"):
        restart_app()

#ollama --version
#ollama serve

#python -m streamlit run appA.py 
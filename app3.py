import streamlit as st
import requests

# ---------------- CONFIG ----------------
OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "phi"  # mistral, llama3, phi

# ---------------- PAGE SETUP ----------------
st.set_page_config(page_title="Local Ollama Interview Bot", page_icon="💬")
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

# ---------------- HELPER FUNCTIONS ----------------
def complete_setup():
    st.session_state.setup_complete = True
    system_msg = (
        f"You are an HR executive interviewing {st.session_state['name']}. "
        f"Experience: {st.session_state['experience']}. "
        f"Skills: {st.session_state['skills']}. "
        f"Interview them for a {st.session_state['level']} "
        f"{st.session_state['position']} role at {st.session_state['company']}. "
        f"Ask one question at a time."
    )
    st.session_state.messages = [{"role": "system", "content": system_msg}]

def restart_app():
    st.session_state.clear()
    st.rerun()

# ---------------- SETUP STAGE ----------------
if not st.session_state.setup_complete:
    st.subheader("Candidate Information")

    st.session_state["name"] = st.text_input("Name", st.session_state["name"])
    st.session_state["experience"] = st.text_area("Experience", st.session_state["experience"])
    st.session_state["skills"] = st.text_area("Skills", st.session_state["skills"])

    st.subheader("Role Details")

    col1, col2 = st.columns(2)

    with col1:
        st.session_state["level"] = st.radio(
            "Level",
            ["Junior", "Mid-level", "Senior"],
            index=["Junior", "Mid-level", "Senior"].index(st.session_state["level"])
        )

    with col2:
        st.session_state["position"] = st.selectbox(
            "Position",
            ["Data Scientist", "Data Engineer", "ML Engineer", "BI Analyst", "Financial Analyst"],
            index=["Data Scientist", "Data Engineer", "ML Engineer", "BI Analyst", "Financial Analyst"]
            .index(st.session_state["position"])
        )

    st.session_state["company"] = st.selectbox(
        "Company",
        ["Amazon", "Meta", "Udemy", "Nestle", "LinkedIn", "Spotify"],
        index=["Amazon", "Meta", "Udemy", "Nestle", "LinkedIn", "Spotify"]
        .index(st.session_state["company"])
    )

    st.write(
        f"**Summary:** {st.session_state['level']} "
        f"{st.session_state['position']} at {st.session_state['company']}"
    )

    if st.button("Start Interview"):
        complete_setup()
        st.success("Interview started!")

# ---------------- INTERVIEW STAGE ----------------
if st.session_state.setup_complete and not st.session_state.chat_complete:

    st.info("Introduce yourself to begin 👋")

    # Display chat history
    for msg in st.session_state.messages:
        if msg["role"] != "system":
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

    if st.session_state.user_message_count < 5:

        prompt = st.chat_input("Your answer")

        if prompt:
            # User message
            st.session_state.messages.append({"role": "user", "content": prompt})
            st.chat_message("user").markdown(prompt)

            payload = {
                "model": MODEL,
                "messages": st.session_state.messages[-6:],
                "stream": False
            }

            try:
                response = requests.post(OLLAMA_URL, json=payload, timeout=60)
                response.raise_for_status()
                data = response.json()

                assistant_msg = data.get("message", {}).get(
                    "content", "No response returned"
                )

            except requests.exceptions.RequestException as e:
                assistant_msg = f"❌ Ollama connection error:\n{e}"

            except ValueError:
                assistant_msg = "❌ Invalid JSON returned by Ollama"

            st.session_state.messages.append(
                {"role": "assistant", "content": assistant_msg}
            )
            st.chat_message("assistant").markdown(assistant_msg)

            st.session_state.user_message_count += 1

    else:
        st.session_state.chat_complete = True

# ---------------- FEEDBACK STAGE ----------------
if st.session_state.chat_complete and not st.session_state.feedback_shown:
    if st.button("Get Feedback"):
        st.session_state.feedback_shown = True

if st.session_state.feedback_shown:
    st.subheader("Interview Feedback")

    history = "\n".join(
        f"{m['role']}: {m['content']}" for m in st.session_state.messages
    )

    feedback_payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are an interview evaluator. "
                    "Give a score from 1 to 10, then feedback. "
                    "Format exactly:\n"
                    "Overall Score: X/10\n"
                    "Feedback: ..."
                ),
            },
            {"role": "user", "content": history},
        ],
        "stream": False,
    }

    try:
        response = requests.post(OLLAMA_URL, json=feedback_payload, timeout=60)
        response.raise_for_status()
        data = response.json()

        feedback = data.get("message", {}).get(
            "content", "No feedback returned"
        )

    except requests.exceptions.RequestException as e:
        feedback = f"❌ Ollama error:\n{e}"

    except ValueError:
        feedback = "❌ Invalid JSON returned by Ollama"

    st.write(feedback)

    if st.button("Restart Interview"):
        restart_app()

#ollama --version
#ollama serve

#python -m streamlit run app3.py          

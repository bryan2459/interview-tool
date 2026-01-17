import streamlit as st
import requests
import json

# ---------------- PAGE CONFIG ----------------
st.set_page_config(page_title="Interview Chatbot", page_icon="💬")
st.title("🤖 Interview Chatbot (Local Ollama)")

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "mistral"  # or "llama3", "phi"

# ---------------- PERSONAL INFORMATION ----------------
st.subheader("Personal information", divider="rainbow")

name = st.text_input("Name", placeholder="Enter your name")
experience = st.text_area("Experience", placeholder="Describe your experience")
skills = st.text_area("Skills", placeholder="List your skills")

st.write(f"**Your Name**: {name}")
st.write(f"**Your Experience**: {experience}")
st.write(f"**Your Skills**: {skills}")

# ---------------- COMPANY & POSITION ----------------
st.subheader("Company and Position", divider="rainbow")

col1, col2 = st.columns(2)
with col1:
    level = st.radio("Choose level", ["Junior", "Mid-level", "Senior"])

with col2:
    position = st.selectbox(
        "Choose a position",
        ("Data Scientist", "Data Engineer", "ML Engineer", "BI Analyst", "Financial Analyst")
    )

company = st.selectbox(
    "Choose a Company",
    ("Amazon", "Meta", "Udemy", "365 Company", "Nestle", "LinkedIn", "Spotify")
)

st.write(f"**Your information**: {level} {position} at {company}")

# ---------------- SYSTEM PROMPT ----------------
system_prompt = (
    f"You are an HR executive conducting a professional interview. "
    f"You are interviewing a candidate named {name}. "
    f"Their experience is: {experience}. "
    f"Their skills are: {skills}. "
    f"The position is {level} {position} at {company}. "
    f"Ask one interview question at a time and wait for the candidate's response."
)

# ---------------- SESSION STATE ----------------
if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "system", "content": system_prompt}]
else:
    # Update system prompt dynamically when form changes
    st.session_state.messages[0] = {"role": "system", "content": system_prompt}

# ---------------- DISPLAY CHAT HISTORY ----------------
for msg in st.session_state.messages:
    if msg["role"] != "system":
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

# ---------------- CHAT INPUT ----------------
if prompt := st.chat_input("Your answer"):
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        placeholder = st.empty()
        full_response = ""

        payload = {
            "model": MODEL,
            "messages": st.session_state.messages,
            "stream": True
        }

        try:
            with requests.post(OLLAMA_URL, json=payload, stream=True) as r:
                for line in r.iter_lines():
                    if line:
                        data = json.loads(line.decode("utf-8"))
                        if "message" in data:
                            full_response += data["message"]["content"]
                            placeholder.markdown(full_response)
        except Exception as e:
            full_response = f"⚠️ Ollama error: {e}"
            placeholder.markdown(full_response)

    st.session_state.messages.append(
        {"role": "assistant", "content": full_response}
    )
#python -m streamlit run app2.py  
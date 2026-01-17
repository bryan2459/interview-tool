import streamlit as st
import requests
import json

# ---------------- PAGE SETUP ----------------
st.set_page_config(page_title="Local Pirate Chatbot", page_icon="💬")
st.title("🏴‍☠️ Local Pirate Chatbot (Ollama)")

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "mistral"  # or "phi", "llama3"

# ---------------- SESSION STATE ----------------
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "system", "content": "You are a helpful assistant who speaks like a pirate."}
    ]

# ---------------- DISPLAY HISTORY ----------------
for msg in st.session_state.messages:
    if msg["role"] != "system":
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

# ---------------- USER INPUT ----------------
if prompt := st.chat_input("Speak, matey!"):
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
            full_response = f"Arrr! Ollama be unreachable!\n\n{e}"
            placeholder.markdown(full_response)

    st.session_state.messages.append(
        {"role": "assistant", "content": full_response}
    )


#python -m streamlit run app1.py  
import streamlit as st
import pandas as pd
import os

# ----------------------------
# File to save submissions
# ----------------------------
DATA_FILE = "submissions.csv"

# Load existing data if file exists
if os.path.exists(DATA_FILE):
    df = pd.read_csv(DATA_FILE)
else:
    df = pd.DataFrame(columns=["Name", "Address", "Country of Birth", "Date of Birth", "Australian Citizen"])

st.title("🇦🇺 Australian Citizen Form")

# ----------------------------
# Input Form
# ----------------------------
with st.form(key='citizen_form'):
    name = st.text_input("Full Name *")
    address = st.text_area("Address *")
    country_of_birth = st.text_input("Country of Birth *")
    dob = st.date_input("Date of Birth *")
    australian_citizen = st.checkbox("I am an Australian citizen")
    
    submit_button = st.form_submit_button("Submit")

# ----------------------------
# Handle submission
# ----------------------------
if submit_button:
    # Validation
    if not name.strip() or not address.strip() or not country_of_birth.strip():
        st.error("❌ Please fill in all mandatory fields marked with *")
    else:
        # Add new record
        new_data = {
            "Name": name.strip(),
            "Address": address.strip(),
            "Country of Birth": country_of_birth.strip(),
            "Date of Birth": dob,
            "Australian Citizen": "Yes" if australian_citizen else "No"
        }
        df = pd.concat([df, pd.DataFrame([new_data])], ignore_index=True)
        
        # Save to CSV
        df.to_csv(DATA_FILE, index=False)
        
        st.success("✅ Form submitted successfully!")
        st.write("### Details Entered:")
        st.write(new_data)

# ----------------------------
# Display all submissions
# ----------------------------
if not df.empty:
    st.write("## All Submissions")
    st.dataframe(df)


#streamlit run first.py
#python -m streamlit run first.py   python -m streamlit run first.py

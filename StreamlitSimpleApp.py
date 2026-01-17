import streamlit as st
import sqlite3
from dataclasses import dataclass
from datetime import date, datetime
import pandas as pd

# ---------------- DATA STRUCTURE ----------------
@dataclass
class Person:
    id: int = None
    name: str = ""
    address: str = ""
    age: int = 0
    registered: date = date.today()

# ---------------- DATABASE FUNCTIONS ----------------
DB_NAME = "people.db"

def create_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS person (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            address TEXT NOT NULL,
            age INTEGER NOT NULL,
            registered TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def insert_person(person: Person):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO person (name, address, age, registered) VALUES (?, ?, ?, ?)",
        (person.name, person.address, person.age, person.registered.isoformat())
    )
    conn.commit()
    conn.close()

def get_people():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, address, age, registered FROM person")
    rows = cursor.fetchall()
    conn.close()

    people = []
    for r in rows:
        rid, name, address, age, reg = r
        if isinstance(reg, datetime):
            reg = reg.date().isoformat()
        elif isinstance(reg, str):
            reg = reg
        else:
            reg = date.today().isoformat()
        people.append((rid, name, address, age, reg))
    return people

def update_person(person: Person):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE person SET name=?, address=?, age=?, registered=? WHERE id=?",
        (person.name, person.address, person.age, person.registered.isoformat(), person.id)
    )
    conn.commit()
    conn.close()

def delete_person(person_id: int):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM person WHERE id=?", (person_id,))
    conn.commit()
    conn.close()

# ---------------- STREAMLIT APP ----------------
st.set_page_config(page_title="Person CRUD Table", page_icon="🗂️")
st.title("Person Registration CRUD App with Table")

# Ensure DB exists
create_db()

# ---------------- FORM TO ADD ----------------
st.subheader("Add Person")
with st.form("add_form"):
    name = st.text_input("Name")
    address = st.text_input("Address")
    age = st.number_input("Age", min_value=0, step=1)
    registered = st.date_input("Registered Date", value=date.today())
    submitted = st.form_submit_button("Save")
    if submitted:
        if not name or not address:
            st.error("Name and Address are required")
        else:
            person = Person(name=name, address=address, age=age, registered=registered)
            insert_person(person)
            st.success("Person added successfully")

# ---------------- DISPLAY TABLE ----------------
st.subheader("Registered People")
people = get_people()

if people:
    df = pd.DataFrame(people, columns=["ID","Name","Address","Age","Registered"])
    
    # Drop internal ID column
    df_display = df.drop(columns=["ID"])
    
    # Reset index to remove extra 0,1,2 column
    df_display = df_display.reset_index(drop=True)
    
    # Display table (no # column)
    st.dataframe(df_display[["Name","Address","Age","Registered"]], use_container_width=True)

    # ---------------- SELECT PERSON ----------------
    if "selected_id" not in st.session_state:
        st.session_state.selected_id = people[0][0]  # default first person

    # Map IDs to person tuple
    people_dict = {p[0]: p for p in people}

    selected_id = st.selectbox(
        "Select a person to Update/Delete",
        options=list(people_dict.keys()),
        index=list(people_dict.keys()).index(st.session_state.selected_id)
    )
    st.session_state.selected_id = selected_id

    selected_person = people_dict[selected_id]
    _, pname, paddress, page, preg = selected_person

    try:
        registered_date = date.fromisoformat(preg)
    except:
        registered_date = date.today()

    # ---------------- UPDATE FORM ----------------
    st.subheader("Update Person")
    with st.form("update_form"):
        new_name = st.text_input("Name", value=pname, key=f"name_{selected_id}")
        new_address = st.text_input("Address", value=paddress, key=f"address_{selected_id}")
        new_age = st.number_input("Age", min_value=0, step=1, value=page, key=f"age_{selected_id}")
        new_registered = st.date_input("Registered Date", value=registered_date, key=f"reg_{selected_id}")
        updated = st.form_submit_button("Update")
        if updated:
            updated_person = Person(
                id=selected_id,
                name=new_name,
                address=new_address,
                age=new_age,
                registered=new_registered
            )
            update_person(updated_person)
            st.success("Person updated successfully")

    # ---------------- DELETE BUTTON ----------------
    if st.button("Delete Person"):
        delete_person(selected_id)
        st.warning("Person deleted")

else:
    st.info("No records found")



#python -m streamlit run StreamlitSimpleApp.py      

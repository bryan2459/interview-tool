import streamlit as st
import sqlite3
from dataclasses import dataclass, field
from datetime import date
import pandas as pd

# ---------------- DATA STRUCTURE ----------------
@dataclass
class Person:
    id: int = None
    name: str = ""
    address: str = ""
    age: int = 0
    registered: date = field(default_factory=date.today)

# ---------------- DATABASE FUNCTIONS ----------------
DB_NAME = "people.db"

def get_connection():
    return sqlite3.connect(DB_NAME)

def create_db():
    conn = get_connection()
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
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO person (name, address, age, registered) VALUES (?, ?, ?, ?)",
        (person.name, person.address, person.age, person.registered.isoformat())
    )
    conn.commit()
    conn.close()

def get_people():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, address, age, registered FROM person")
    rows = cursor.fetchall()
    conn.close()
    return rows

def update_person(person: Person):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        UPDATE person
        SET name = ?, address = ?, age = ?, registered = ?
        WHERE id = ?
        """,
        (person.name, person.address, person.age, person.registered.isoformat(), person.id)
    )
    conn.commit()
    conn.close()

def delete_person(person_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM person WHERE id = ?", (person_id,))
    conn.commit()
    conn.close()

# ---------------- STREAMLIT APP ----------------
st.set_page_config(page_title="Person Application", page_icon="🗂️")
st.title("Person – Application")

create_db()

# ---------------- ADD PERSON ----------------
st.subheader("Add Person")

with st.form("add_form", clear_on_submit=True):
    name = st.text_input("Name")
    address = st.text_input("Address")
    age = st.number_input("Age", min_value=0, step=1)
    registered = st.date_input("Registered Date", value=date.today())

    if st.form_submit_button("Add Person"):
        if not name or not address:
            st.error("Name and Address are required")
        else:
            insert_person(Person(name=name, address=address, age=age, registered=registered))
            st.success("Person added successfully")
            st.rerun()

# ---------------- LOAD DATA ----------------
people = get_people()
df_people = pd.DataFrame(
    people,
    columns=["ID", "Name", "Address", "Age", "Registered"]
)

if df_people.empty:
    st.info("No records found")
else:
    st.subheader("Edit People")

    df_people["Registered"] = pd.to_datetime(df_people["Registered"]).dt.date

    # ---------------- EDITABLE TABLE ----------------
    edited_df = st.data_editor(
        df_people,
        column_config={
            "ID": st.column_config.NumberColumn("ID", disabled=True)
        },
        num_rows="fixed",
        use_container_width=True,
        key="people_editor"   # ⭐ REQUIRED
    )

    # ---------------- SAVE CHANGES ----------------
    if st.button("Save Changes"):
        for _, row in edited_df.iterrows():
            update_person(
                Person(
                    id=int(row["ID"]),
                    name=row["Name"],
                    address=row["Address"],
                    age=int(row["Age"]),
                    registered=row["Registered"]
                )
            )
        st.success("All changes saved to the database!")
        st.rerun()

    # ---------------- DELETE PERSON ----------------
    st.subheader("Delete Person")

    delete_id = st.selectbox(
        "Select person to delete",
        options=df_people["ID"],
        format_func=lambda x: df_people.loc[df_people["ID"] == x, "Name"].values[0]
    )

    if st.button("Delete Selected Person"):
        delete_person(int(delete_id))
        st.warning("Person deleted from the database!")
        st.rerun()

#python -m streamlit run StreamlitSimpleApp2.py
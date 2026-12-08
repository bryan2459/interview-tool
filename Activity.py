import streamlit as st
import sqlite3
from dataclasses import dataclass, field
from datetime import date, timedelta
import pandas as pd

# ---------------- CUSTOM STYLING ----------------
st.markdown(
    """
    <style>
    .stApp { background-color: #87CEEB; color: black; }
     h1, h2, h3, h4, h5, h6, label, 
    .stTextInput input, .stTextArea textarea, 
    .stNumberInput input, .stButton button, .stSelectbox select {
        color: black !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# ---------------- DATA STRUCTURE ----------------
@dataclass
class Activity:
    id: int = None
    name: str = ""
    description: str = ""
    duration: int = 0
    registered: date = field(default_factory=date.today)

# ---------------- DATABASE FUNCTIONS ----------------
DB_NAME = "activities.db"

def get_connection():
    return sqlite3.connect(DB_NAME)

def create_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS activity (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT NOT NULL,
            duration INTEGER NOT NULL,
            registered TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def insert_activity(activity: Activity):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO activity (name, description, duration, registered) VALUES (?, ?, ?, ?)",
        (activity.name, activity.description, activity.duration, activity.registered.isoformat())
    )
    conn.commit()
    conn.close()

def get_activities():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, description, duration, registered FROM activity")
    rows = cursor.fetchall()
    conn.close()
    return rows

def update_activity(activity: Activity):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE activity SET name = ?, description = ?, duration = ?, registered = ? WHERE id = ?",
        (activity.name, activity.description, activity.duration, activity.registered.isoformat(), activity.id)
    )
    conn.commit()
    conn.close()

def delete_activity(activity_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM activity WHERE id = ?", (activity_id,))
    conn.commit()
    conn.close()

# ---------------- STREAMLIT APP ----------------
st.set_page_config(page_title="Activity Application", page_icon="📋")
#st.title("Activity Application")

st.markdown(
    """
    <style>
    .big-blue-title {
        color: yellow !important;
        font-size: 60px;       /* bigger font */
        font-weight: bold;
        text-align: center;    /* center horizontally */
        width: 100%;
        background-color: #87CEFA;  /* light blue background */
        padding: 20px 0;       /* vertical padding */
    }
    </style>

    <h1 class="big-blue-title">Activity Application </h1>
    """,
    unsafe_allow_html=True
)



# ---------------- CREATE DATABASE ----------------
create_db()

# ---------------- REFRESH BUTTON ----------------
if st.button("Refresh Data"):
    st.success("Data refreshed!")  # Streamlit reruns automatically

# ---------------- LOAD DATA ----------------
activities = get_activities()
df = pd.DataFrame(activities, columns=["ID", "Name", "Description", "Duration", "Registered"])

# ---------------- WEEKLY SUMMARY TOGGLE ----------------
show_weekly = st.button("Show/Hide Weekly Summary")
if show_weekly:
    st.subheader("Weekly Duration Summary (All Weeks)")
    if not df.empty:
        df["Registered"] = pd.to_datetime(df["Registered"]).dt.date
        df["Week Start"] = df["Registered"].apply(lambda x: x - pd.Timedelta(days=x.weekday()))  # Monday
        df["Week End"] = df["Week Start"] + pd.Timedelta(days=6)  # Sunday

        weekly_summary = df.groupby(["Week Start", "Week End"])["Duration"].sum().reset_index()
        weekly_summary.rename(columns={"Duration": "Total Duration (minutes)"}, inplace=True)

        st.dataframe(weekly_summary, use_container_width=True, height=400)
    else:
        st.info("No activities found")

# ---------------- ADD ACTIVITY ----------------
st.subheader("Add Activity")
with st.form("add_form", clear_on_submit=True):
    name = st.text_input("Name")
    description = st.text_area("Description")
    duration = st.number_input("Duration (minutes)", min_value=0, step=1)
    registered = st.date_input("Registered Date", value=date.today())

    if st.form_submit_button("Add Activity"):
        if not name or not description:
            st.error("Name and Description are required")
        else:
            insert_activity(Activity(name=name, description=description, duration=duration, registered=registered))
            st.success("Activity added successfully")

# ---------------- EDIT / DELETE ----------------
if not df.empty:
    df["Registered"] = pd.to_datetime(df["Registered"]).dt.date

    # ---------------- EDITABLE TABLE ----------------
    st.subheader("Edit Activities")
    edited_df = st.data_editor(
        df,
        column_config={"ID": st.column_config.NumberColumn("ID", disabled=True)},
        use_container_width=True,
        height=600,  # Bigger table
        key="activities_editor"
    )

    if st.button("Save Changes"):
        for _, row in edited_df.iterrows():
            update_activity(
                Activity(
                    id=int(row["ID"]),
                    name=str(row["Name"]),
                    description=str(row["Description"]),
                    duration=int(row["Duration"]),
                    registered=row["Registered"].to_pydatetime().date() if hasattr(row["Registered"], "to_pydatetime") else row["Registered"]
                )
            )
        st.success("All changes saved!")

    # ---------------- DELETE ACTIVITY ----------------
    st.subheader("Delete Activity")
    delete_id = st.selectbox(
        "Select activity to delete",
        options=df["ID"],
        format_func=lambda x: df.loc[df["ID"] == x, "Name"].values[0]
    )

    if st.button("Delete Selected Activity"):
        delete_activity(int(delete_id))
        st.warning("Activity deleted!")
else:
    st.info("No activities found")





#python -m streamlit run Activity.py 
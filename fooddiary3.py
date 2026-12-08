import streamlit as st
import sqlite3
import pandas as pd
from datetime import date, datetime
import subprocess
import sys
import os

# ==================================================
# DATABASE
# ==================================================
DB_NAME = "health.db"

# Ensure database file exists in correct location
if not os.path.exists(DB_NAME):
    open(DB_NAME, 'a').close()  # Create empty file if it doesn't exist

def get_conn():
    return sqlite3.connect(DB_NAME, check_same_thread=False)

def init_db():
    conn = get_conn()
    cur = conn.cursor()

    # Check if old column exists
    cur.execute("PRAGMA table_info(food)")
    columns = [col[1] for col in cur.fetchall()]
    
    if "entry_datetime" not in columns:
        if "entry_date" in columns:
            # Migrate old table to new column
            cur.execute("ALTER TABLE food RENAME TO old_food")
            cur.execute("""
                CREATE TABLE food (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    entry_datetime TEXT,
                    meal TEXT,
                    food TEXT,
                    calories INTEGER
                )
            """)
            # Copy old data
            cur.execute("""
                INSERT INTO food (id, entry_datetime, meal, food, calories)
                SELECT id, entry_date, meal, food, calories FROM old_food
            """)
            cur.execute("DROP TABLE old_food")
        else:
            # Create fresh table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS food (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    entry_datetime TEXT,
                    meal TEXT,
                    food TEXT,
                    calories INTEGER
                )
            """)
    conn.commit()
    conn.close()

init_db()

# ==================================================
# APP UI
# ==================================================
st.set_page_config(page_title="Food Diary CRUD", layout="wide")

st.markdown("""
<style>
.title {
    font-size:42px;
    font-weight:bold;
    color:#1f4fd8;
}
</style>
""", unsafe_allow_html=True)

st.markdown("<div class='title'>🍽 Food Diary</div>", unsafe_allow_html=True)

# ==================================================
# BUTTON TO RUN CALORIES COUNTER
# ==================================================
# Note: Subprocess launching other Streamlit apps may not work on Streamlit Cloud
# This feature is disabled for cloud deployment
# if st.button("🚀 Run Calories Counter App"):
#     try:
#         cmd = [sys.executable, "-m", "streamlit", "run", "caloriesCount.py"]
#         subprocess.Popen(cmd, cwd=os.getcwd())
#         st.success("Calories Count app launched!")
#     except Exception as e:
#         st.error(f"Failed to launch app: {e}")

# ==================================================
# DATABASE CONNECTION
# ==================================================
conn = get_conn()

# ==================================================
# LOAD DATA
# ==================================================
df = pd.read_sql("SELECT * FROM food ORDER BY id DESC", conn)
if not df.empty:
    df["entry_datetime"] = pd.to_datetime(df["entry_datetime"])

st.subheader("📋 Existing Records")
st.dataframe(df, use_container_width=True)

# ==================================================
# SELECT RECORD
# ==================================================
st.subheader("🔍 Find record to Edit or Delete")

options = ["New"] + [
    f"{row.id} | {row.entry_datetime.strftime('%Y-%m-%d %H:%M')} | {row.food} ({row.calories} kcal)"
    for row in df.itertuples()
]

choice = st.selectbox("Select a record", options)

if choice == "New":
    selected = None
else:
    selected_id = int(choice.split("|")[0])
    selected = df[df["id"] == selected_id].iloc[0]

# ==================================================
# FORM
# ==================================================
with st.form("food_form"):
    # Date input
    entry_date = st.date_input(
        "Date",
        value=selected["entry_datetime"].date() if selected is not None else date.today()
    )

    # Time input
    entry_time = st.time_input(
        "Time",
        value=selected["entry_datetime"].time() if selected is not None else datetime.now().time()
    )

    # Combine date and time for DB
    entry_datetime = datetime.combine(entry_date, entry_time).strftime("%Y-%m-%d %H:%M:%S")

    # Meal selection
    meal = st.selectbox(
        "Meal",
        ["Breakfast", "Lunch", "Dinner", "Snack"],
        index=["Breakfast", "Lunch", "Dinner", "Snack"].index(selected["meal"]) if selected is not None else 0
    )

    # Food name
    food = st.text_input(
        "Food",
        value=selected["food"] if selected is not None else ""
    )

    # Calories
    calories = st.number_input(
        "Calories",
        value=int(selected["calories"]) if selected is not None else 0,
        min_value=0
    )

    # Form buttons
    col1, col2, col3 = st.columns(3)
    add_btn = col1.form_submit_button("➕ Add")
    update_btn = col2.form_submit_button("✏️ Update")
    delete_btn = col3.form_submit_button("❌ Delete")

# ==================================================
# ACTIONS
# ==================================================
if add_btn and selected is None:
    conn.execute(
        "INSERT INTO food (entry_datetime, meal, food, calories) VALUES (?,?,?,?)",
        (entry_datetime, meal, food, calories)
    )
    conn.commit()
    st.success("Record added")
    st.rerun()

if update_btn and selected is not None:
    conn.execute(
        """
        UPDATE food
        SET entry_datetime=?, meal=?, food=?, calories=?
        WHERE id=?
        """,
        (entry_datetime, meal, food, calories, selected_id)
    )
    conn.commit()
    st.success("Record updated")
    st.rerun()

if delete_btn and selected is not None:
    conn.execute(
        "DELETE FROM food WHERE id=?",
        (selected_id,)
    )
    conn.commit()
    st.warning("Record deleted")
    st.rerun()

# ==================================================
# CLOSE CONNECTION
# ==================================================
conn.close()

#python -m streamlit run fooddiary3.py  
#installed on usb stick
#pyinstaller --onefile --add-data "health.db;." app.py

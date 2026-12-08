import streamlit as st
import sqlite3
import pandas as pd
from datetime import date

# ==================================================
# DATABASE
# ==================================================
DB_NAME = "health.db"

def get_conn():
    return sqlite3.connect(DB_NAME, check_same_thread=False)

def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS food (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entry_date TEXT,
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

st.markdown("<div class='title'>🍽 Food Diary </div>", unsafe_allow_html=True)

conn = get_conn()

# ==================================================
# LOAD DATA
# ==================================================
df = pd.read_sql("SELECT * FROM food ORDER BY id DESC", conn)

st.subheader("📋 Existing Records")
st.dataframe(df, use_container_width=True)

# ==================================================
# SELECT RECORD
# ==================================================
st.subheader("🔍 Find record to Edit or Delete")

options = ["New"] + [
    f"{row.id} | {row.entry_date} | {row.food} ({row.calories} kcal)"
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
    entry_date = st.date_input(
        "Date",
        value=date.fromisoformat(selected["entry_date"])
        if selected is not None else date.today()
    )

    meal = st.selectbox(
        "Meal",
        ["Breakfast", "Lunch", "Dinner", "Snack"],
        index=["Breakfast", "Lunch", "Dinner", "Snack"].index(selected["meal"])
        if selected is not None else 0
    )

    food = st.text_input(
        "Food",
        value=selected["food"] if selected is not None else ""
    )

    calories = st.number_input(
        "Calories",
        value=int(selected["calories"]) if selected is not None else 0,
        min_value=0
    )

    col1, col2, col3 = st.columns(3)
    add_btn = col1.form_submit_button("➕ Add")
    update_btn = col2.form_submit_button("✏️ Update")
    delete_btn = col3.form_submit_button("❌ Delete")

# ==================================================
# ACTIONS
# ==================================================
if add_btn and selected is None:
    conn.execute(
        "INSERT INTO food (entry_date, meal, food, calories) VALUES (?,?,?,?)",
        (entry_date.isoformat(), meal, food, calories)
    )
    conn.commit()
    st.success("Record added")
    st.rerun()

if update_btn and selected is not None:
    conn.execute(
        """
        UPDATE food
        SET entry_date=?, meal=?, food=?, calories=?
        WHERE id=?
        """,
        (entry_date.isoformat(), meal, food, calories, selected_id)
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

conn.close()


#python -m streamlit run fooddiary.py  
#installed on usb stick
#pyinstaller --onefile --add-data "health.db;." app.py

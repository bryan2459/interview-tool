import logging
import os
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import psycopg
import streamlit as st
from dotenv import load_dotenv
from streamlit.errors import StreamlitSecretNotFoundError

import fooddiary_db as db


load_dotenv(Path(__file__).with_name(".env.local"))

SYDNEY_TIMEZONE = ZoneInfo("Australia/Sydney")

st.set_page_config(page_title="Food Diary CRUD", layout="centered")
st.markdown("""
<style>
.title {
    font-size:42px;
    font-weight:bold;
    color:#1f4fd8;
    text-align:center;
}

@media (max-width: 640px) {
    .title {
        font-size:30px;
    }

    .stButton > button,
    .stFormSubmitButton > button {
        width:100%;
    }
}
</style>
""", unsafe_allow_html=True)
st.markdown("<div class='title'>🍽 Food Diary</div>", unsafe_allow_html=True)

database_url = os.environ.get("DATABASE_URL")
if not database_url:
    try:
        database_url = st.secrets.get("DATABASE_URL")
    except StreamlitSecretNotFoundError:
        database_url = None
if not database_url:
    st.error("Set DATABASE_URL in Streamlit secrets or the environment. See the README.")
    st.stop()


def main():
    db.init_db(database_url)

    if "fooddiary_user" not in st.session_state:
        login_tab, signup_tab = st.tabs(["Log in", "Create account"])
        with login_tab:
            with st.form("login"):
                login_user = st.text_input("User ID")
                login_password = st.text_input("Password", type="password")
                login = st.form_submit_button("Log in")
            if login:
                user = db.authenticate(database_url, login_user.strip(), login_password)
                if user is None:
                    st.error("Invalid user ID or password.")
                else:
                    st.session_state.fooddiary_user = user
                    st.rerun()

        with signup_tab:
            with st.form("signup"):
                new_user = st.text_input("User ID", max_chars=100)
                new_password = st.text_input("Password", type="password")
                confirm_password = st.text_input("Confirm password", type="password")
                signup = st.form_submit_button("Create account")
            if signup:
                new_user = new_user.strip()
                if not new_user:
                    st.error("Enter a user ID.")
                elif len(new_password) < 8:
                    st.error("Password must contain at least 8 characters.")
                elif new_password != confirm_password:
                    st.error("Passwords do not match.")
                else:
                    try:
                        db.create_user(database_url, new_user, new_password)
                    except psycopg.errors.UniqueViolation:
                        st.error("That user ID is already in use.")
                    else:
                        st.success("Account created. Log in to continue.")
        return

    user_id, username = st.session_state.fooddiary_user
    st.sidebar.write(f"Signed in as {username}")
    if st.sidebar.button("Log out"):
        del st.session_state.fooddiary_user
        st.rerun()

    rows = db.get_entries(database_url, user_id)
    df = pd.DataFrame(rows, columns=["id", "entry_datetime", "meal", "food", "calories"])
    sydney_now = datetime.now(SYDNEY_TIMEZONE).replace(microsecond=0)
    st.caption("All dates and times use Sydney, Australia time.")
    st.subheader("📋 Existing Records")
    st.dataframe(df, use_container_width=True)

    st.subheader("🔍 Find record to Edit or Delete")
    options = ["New"] + [
        f"{row.id} | {row.entry_datetime.strftime('%Y-%m-%d %H:%M')} | {row.food} ({row.calories} kcal)"
        for row in df.itertuples()
    ]
    choice = st.selectbox("Select a record", options)
    selected = None if choice == "New" else df[df["id"] == int(choice.split("|")[0])].iloc[0]

    with st.form("food_form"):
        entry_date = st.date_input(
            "Date",
            value=selected["entry_datetime"].date() if selected is not None else sydney_now.date(),
        )
        entry_time = st.time_input(
            "Time",
            value=selected["entry_datetime"].time() if selected is not None else sydney_now.time(),
        )
        meals = ["Breakfast", "Lunch", "Dinner", "Snack"]
        meal = st.selectbox("Meal", meals, index=meals.index(selected["meal"]) if selected is not None else 0)
        food = st.text_input("Food", value=selected["food"] if selected is not None else "")
        calories = st.number_input("Calories", value=int(selected["calories"]) if selected is not None else 0, min_value=0)
        add_btn = st.form_submit_button("➕ Add")
        update_btn = st.form_submit_button("✏️ Update")
        delete_btn = st.form_submit_button("❌ Delete")

    entry_datetime = datetime.combine(entry_date, entry_time)
    if add_btn and selected is None:
        db.add_entry(database_url, user_id, entry_datetime, meal, food, calories)
        st.rerun()
    if update_btn and selected is not None:
        if not db.update_entry(database_url, user_id, int(selected["id"]), entry_datetime, meal, food, calories):
            st.error("Record no longer exists.")
        else:
            st.rerun()
    if delete_btn and selected is not None:
        if not db.delete_entry(database_url, user_id, int(selected["id"])):
            st.error("Record no longer exists.")
        else:
            st.rerun()


try:
    main()
except psycopg.Error:
    logging.exception("Food diary database operation failed")
    st.error("Database operation failed. Check the connection and server logs.")

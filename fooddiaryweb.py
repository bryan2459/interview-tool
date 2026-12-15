import logging
import os
import re
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import psycopg
import requests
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

.st-key-keep_current_week button {
    color:#d32f2f;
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


def calculate_calories():
    food = st.session_state.food_form_food.strip()
    if not food:
        st.session_state.calorie_message = "Enter a food and portion before calculating calories."
        return

    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        try:
            api_key = st.secrets.get("OPENROUTER_API_KEY")
        except StreamlitSecretNotFoundError:
            api_key = None
    if not api_key:
        st.session_state.calorie_message = "Set OPENROUTER_API_KEY to calculate calories. See the README."
        return

    try:
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": "nvidia/nemotron-3.5-lightning:free",
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "Estimate total food calories in kcal for the described portion. "
                            "If no portion is specified, assume a typical serving. "
                            "Reply with only a non-negative whole number, or 'unknown' "
                            "if the input is not food or cannot be estimated."
                        ),
                    },
                    {"role": "user", "content": food},
                ],
                "temperature": 0,
                "max_tokens": 256,
                "reasoning": {"effort": "none"},
            },
            timeout=30,
        )
        response.raise_for_status()
        text = response.json()["choices"][0]["message"]["content"]
        if not isinstance(text, str):
            raise ValueError("Invalid calorie estimate")
        text = text.strip()
        if text.isascii() and text.isdigit():
            value = int(text)
        else:
            calorie_range = re.search(
                r"\b\d+\s*(?:-|–|—|to)\s*\d+\s*(?:kcal|kilocalories|calories)\b",
                text,
                re.IGNORECASE,
            )
            estimates = re.findall(
                r"(?<![\d.])(\d{1,7})\s*(?:kcal|kilocalories|calories)\b",
                text,
                re.IGNORECASE,
            )
            if calorie_range or len(estimates) != 1:
                raise ValueError("Invalid calorie estimate")
            value = int(estimates[0])
        if value > 1000000:
            raise ValueError("Calorie estimate is out of range")
    except requests.RequestException:
        logging.exception("Calorie estimate request failed")
        st.session_state.calorie_message = "Could not calculate calories. Check the API key and try again."
        return
    except (ValueError, KeyError, IndexError, TypeError):
        logging.warning("Calorie estimator returned an invalid response")
        st.session_state.calorie_message = "Could not estimate calories for this food. Try adding a portion."
        return

    st.session_state.food_form_calories = value
    st.session_state.calorie_message = None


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
    week_start_date = sydney_now.date() - timedelta(days=sydney_now.weekday())
    st.caption("All dates and times use Sydney, Australia time.")
    st.subheader("📋 Existing Records")
    st.dataframe(df, use_container_width=True)

    daily_totals = (
        df.assign(entry_date=pd.to_datetime(df["entry_datetime"]).dt.date)
        .groupby("entry_date")["calories"]
        .sum()
    )
    daily_totals.loc[sydney_now.date()] = daily_totals.get(sydney_now.date(), 0)
    daily_totals = daily_totals.sort_index()
    daily_summary = pd.DataFrame(
        [daily_totals.to_numpy()],
        index=["Calories"],
        columns=[entry_date.isoformat() for entry_date in daily_totals.index],
    )
    st.subheader("📅 Calories by day")
    st.dataframe(daily_summary, use_container_width=True)

    st.subheader("🔍 Find record to Edit or Delete")
    options = ["New"] + [
        f"{row.id} | {row.entry_datetime.strftime('%Y-%m-%d %H:%M')} | {row.food} ({row.calories} kcal)"
        for row in df.itertuples()
    ]
    choice = st.selectbox("Select a record", options)
    selected = None if choice == "New" else df[df["id"] == int(choice.split("|")[0])].iloc[0]

    form_selection = (user_id, None if selected is None else int(selected["id"]))
    if st.session_state.get("food_form_selection") != form_selection:
        st.session_state.food_form_selection = form_selection
        st.session_state.food_form_food = selected["food"] if selected is not None else ""
        st.session_state.food_form_calories = int(selected["calories"]) if selected is not None else 0
        st.session_state.calorie_message = None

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
        food = st.text_input("Food", key="food_form_food")
        st.form_submit_button("Calculate Calories", on_click=calculate_calories)
        calories = st.number_input("Calories", min_value=0, key="food_form_calories")
        st.caption("AI estimates are approximate. Include a portion size and check the result.")
        add_btn = st.form_submit_button("➕ Add")
        update_btn = st.form_submit_button("✏️ Update")
        delete_btn = st.form_submit_button("❌ Delete")
        keep_current_week_btn = st.form_submit_button(
            "Keep Current Week",
            key="keep_current_week",
            help=f"Current week: {week_start_date.isoformat()} to {(week_start_date + timedelta(days=6)).isoformat()} (Sydney time).",
        )

    if st.session_state.get("calorie_message"):
        st.warning(st.session_state.calorie_message)

    entry_datetime = datetime.combine(entry_date, entry_time)
    if add_btn and selected is None:
        db.add_entry(database_url, user_id, entry_datetime, meal, food, calories)
        st.session_state.food_form_selection = None
        st.rerun()
    if update_btn and selected is not None:
        if not db.update_entry(database_url, user_id, int(selected["id"]), entry_datetime, meal, food, calories):
            st.error("Record no longer exists.")
        else:
            st.session_state.food_form_selection = None
            st.rerun()
    if delete_btn and selected is not None:
        if not db.delete_entry(database_url, user_id, int(selected["id"])):
            st.error("Record no longer exists.")
        else:
            st.session_state.food_form_selection = None
            st.rerun()
    if keep_current_week_btn:
        week_start = datetime.combine(week_start_date, datetime.min.time())
        next_week_start = week_start + timedelta(days=7)
        deleted_count = 0
        for entry_id, entry_datetime, *_ in rows:
            if entry_datetime < week_start or entry_datetime >= next_week_start:
                if db.delete_entry(database_url, user_id, entry_id):
                    deleted_count += 1
        st.session_state.food_form_selection = None
        st.session_state.keep_week_deleted_count = deleted_count
        st.rerun()
    if "keep_week_deleted_count" in st.session_state:
        st.success(
            f"Deleted {st.session_state.pop('keep_week_deleted_count')} records outside this week."
        )


try:
    main()
except psycopg.Error:
    logging.exception("Food diary database operation failed")
    st.error("Database operation failed. Check the connection and server logs.")

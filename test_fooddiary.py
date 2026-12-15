from datetime import datetime, timedelta
from unittest.mock import MagicMock
from zoneinfo import ZoneInfo

import fooddiary_db as db
import requests
from streamlit.testing.v1 import AppTest


def test_password_hashes_are_salted_and_verified():
    first = db.hash_password("correct horse")
    second = db.hash_password("correct horse")
    assert first != second
    assert "correct horse" not in first
    assert db.verify_password("correct horse", first)
    assert not db.verify_password("wrong", first)


def test_queries_scope_reads_updates_and_deletes_to_user(monkeypatch):
    conn = MagicMock()
    conn.__enter__.return_value = conn
    conn.execute.return_value.fetchall.return_value = []
    conn.execute.return_value.rowcount = 0
    monkeypatch.setattr(db.psycopg, "connect", lambda url: conn)

    assert db.get_entries("test", 7) == []
    sql, params = conn.execute.call_args.args
    assert "WHERE user_id = %s" in sql
    assert params == (7,)

    assert not db.update_entry("test", 7, 42, datetime(2026, 1, 1), "Lunch", "Food", 100)
    sql, params = conn.execute.call_args.args
    assert "WHERE id = %s AND user_id = %s" in sql
    assert params[-2:] == (42, 7)

    assert not db.delete_entry("test", 7, 42)
    sql, params = conn.execute.call_args.args
    assert "WHERE id = %s AND user_id = %s" in sql
    assert params == (42, 7)

    conn.execute.return_value.rowcount = 3
    week_start = datetime(2026, 12, 14)
    next_week_start = week_start + timedelta(days=7)
    assert db.delete_entries_outside_week("test", 7, week_start, next_week_start) == 3
    sql, params = conn.execute.call_args.args
    assert "WHERE user_id = %s AND (entry_datetime < %s OR entry_datetime >= %s)" in sql
    assert params == (7, week_start, next_week_start)


def test_calculate_calories_populates_and_saves_editable_estimate(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "test")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setattr(db, "init_db", lambda url: None)
    monkeypatch.setattr(db, "get_entries", lambda url, user_id: [])
    add = MagicMock()
    monkeypatch.setattr(db, "add_entry", add)
    response = MagicMock()
    response.json.return_value = {
        "choices": [{"message": {"content": "A glass of Milo has about 230 kcal."}}],
    }
    post = MagicMock(return_value=response)
    monkeypatch.setattr(requests, "post", post)

    app = AppTest.from_file("fooddiaryweb.py", default_timeout=10)
    app.session_state.fooddiary_user = (7, "alice")
    app.run()
    app.text_input[0].set_value("a glass of Milo")
    app.selectbox[1].select("Lunch")
    next(button for button in app.button if button.label == "Calculate Calories").click().run()

    assert not app.exception
    assert app.number_input[0].value == 230
    assert app.text_input[0].value == "a glass of Milo"
    assert app.selectbox[1].value == "Lunch"
    assert post.call_args.kwargs["json"]["model"] == "nvidia/nemotron-3.5-lightning:free"
    assert post.call_args.kwargs["json"]["reasoning"] == {"effort": "none"}
    assert post.call_args.kwargs["json"]["messages"][1]["content"] == "a glass of Milo"

    app.number_input[0].set_value(240)
    next(button for button in app.button if button.label == "➕ Add").click().run()
    assert add.call_args.args[3:] == ("Lunch", "a glass of Milo", 240)
    assert app.text_input[0].value == ""
    assert app.number_input[0].value == 0


def test_calculate_calories_preserves_value_on_error(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "test")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setattr(db, "init_db", lambda url: None)
    monkeypatch.setattr(db, "get_entries", lambda url, user_id: [])
    post = MagicMock()
    monkeypatch.setattr(requests, "post", post)

    app = AppTest.from_file("fooddiaryweb.py", default_timeout=10)
    app.session_state.fooddiary_user = (7, "alice")
    app.run()
    app.number_input[0].set_value(99)
    next(button for button in app.button if button.label == "Calculate Calories").click().run()
    assert "Enter a food" in app.warning[0].value
    assert app.number_input[0].value == 99
    post.assert_not_called()

    app.text_input[0].set_value("apple")
    post.return_value.json.return_value = {"choices": [{"message": {"content": "unknown"}}]}
    next(button for button in app.button if button.label == "Calculate Calories").click().run()
    assert "Could not estimate" in app.warning[0].value
    assert app.number_input[0].value == 99

    post.return_value.json.return_value = {"choices": [{"message": {"content": "100–200 kcal"}}]}
    next(button for button in app.button if button.label == "Calculate Calories").click().run()
    assert "Could not estimate" in app.warning[0].value
    assert app.number_input[0].value == 99

    post.side_effect = requests.Timeout("timeout")
    next(button for button in app.button if button.label == "Calculate Calories").click().run()
    assert "Could not calculate" in app.warning[0].value
    assert app.number_input[0].value == 99
    assert not app.exception


def test_calculate_calories_for_existing_record(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "test")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setattr(db, "init_db", lambda url: None)
    monkeypatch.setattr(
        db, "get_entries",
        lambda url, user_id: [(12, datetime(2026, 1, 1, 12), "Lunch", "Apple", 80)],
    )
    update = MagicMock(return_value=True)
    monkeypatch.setattr(db, "update_entry", update)
    response = MagicMock()
    response.json.return_value = {"choices": [{"message": {"content": "120"}}]}
    monkeypatch.setattr(requests, "post", MagicMock(return_value=response))

    app = AppTest.from_file("fooddiaryweb.py", default_timeout=10)
    app.session_state.fooddiary_user = (7, "alice")
    app.run()
    app.selectbox[0].select_index(1).run()
    assert app.text_input[0].value == "Apple"
    assert app.number_input[0].value == 80
    app.text_input[0].set_value("2 apples")
    next(button for button in app.button if button.label == "Calculate Calories").click().run()
    assert app.number_input[0].value == 120
    update.assert_not_called()
    next(button for button in app.button if button.label == "✏️ Update").click().run()
    assert update.call_args.args[2] == 12
    assert update.call_args.args[-2:] == ("2 apples", 120)
    assert not app.exception


def test_daily_calorie_summary_uses_one_total_column_per_date(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "test")
    monkeypatch.setattr(db, "init_db", lambda url: None)
    today = datetime.now(ZoneInfo("Australia/Sydney")).date()
    yesterday = today - timedelta(days=1)
    monkeypatch.setattr(
        db,
        "get_entries",
        lambda url, user_id: [
            (1, datetime.combine(today, datetime.min.time()), "Breakfast", "Toast", 180),
            (2, datetime.combine(today, datetime.min.time()), "Lunch", "Salad", 320),
            (3, datetime.combine(yesterday, datetime.min.time()), "Dinner", "Rice", 450),
        ],
    )

    app = AppTest.from_file("fooddiaryweb.py", default_timeout=10)
    app.session_state.fooddiary_user = (7, "alice")
    app.run()

    assert not app.exception
    summary = app.dataframe[1].value
    assert list(summary.columns) == [yesterday.isoformat(), today.isoformat()]
    assert summary.loc["Calories"].tolist() == [450, 500]


def test_keep_current_week_deletes_only_outside_current_sydney_week(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "test")
    monkeypatch.setattr(db, "init_db", lambda url: None)
    monkeypatch.setattr(db, "get_entries", lambda url, user_id: [])
    delete_outside_week = MagicMock(return_value=4)
    monkeypatch.setattr(db, "delete_entries_outside_week", delete_outside_week)

    app = AppTest.from_file("fooddiaryweb.py", default_timeout=10)
    app.session_state.fooddiary_user = (7, "alice")
    app.run()

    now = datetime.now(ZoneInfo("Australia/Sydney"))
    week_start = datetime.combine(
        now.date() - timedelta(days=now.weekday()),
        datetime.min.time(),
    )
    button = next(button for button in app.button if button.label == "Keep Current Week")
    assert button.proto.help == (
        f"Current week: {week_start.date().isoformat()} to "
        f"{(week_start.date() + timedelta(days=6)).isoformat()} (Sydney time)."
    )
    button.click().run()
    assert delete_outside_week.call_args.args == (
        "test",
        7,
        week_start,
        week_start + timedelta(days=7),
    )
    assert "Deleted 4 records outside this week." in app.success[0].value
    assert not app.exception


def test_app_account_and_entry_flow(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "test")
    users = {}
    entries = []
    monkeypatch.setattr(db, "init_db", lambda url: None)

    def create_user(url, username, password):
        users[username] = (len(users) + 1, db.hash_password(password))

    def authenticate(url, username, password):
        user = users.get(username)
        if user and db.verify_password(password, user[1]):
            return user[0], username
        return None

    def add_entry(url, user_id, entry_datetime, meal, food, calories):
        entries.append((len(entries) + 1, user_id, entry_datetime, meal, food, calories))

    def update_entry(url, user_id, entry_id, entry_datetime, meal, food, calories):
        for index, entry in enumerate(entries):
            if entry[:2] == (entry_id, user_id):
                entries[index] = (entry_id, user_id, entry_datetime, meal, food, calories)
                return True
        return False

    def delete_entry(url, user_id, entry_id):
        for index, entry in enumerate(entries):
            if entry[:2] == (entry_id, user_id):
                entries.pop(index)
                return True
        return False

    monkeypatch.setattr(db, "create_user", create_user)
    monkeypatch.setattr(db, "authenticate", authenticate)
    monkeypatch.setattr(db, "get_entries", lambda url, user_id: [
        (entry[0], *entry[2:]) for entry in entries if entry[1] == user_id
    ])
    monkeypatch.setattr(db, "add_entry", add_entry)
    monkeypatch.setattr(db, "update_entry", update_entry)
    monkeypatch.setattr(db, "delete_entry", delete_entry)

    app = AppTest.from_file("fooddiaryweb.py", default_timeout=10).run()
    app.text_input[2].set_value("alice")
    app.text_input[3].set_value("password123")
    app.text_input[4].set_value("password123")
    next(button for button in app.button if button.label == "Create account").click().run()
    assert not app.exception
    assert "Account created" in app.success[0].value

    app.text_input[0].set_value("alice")
    app.text_input[1].set_value("wrong")
    app.button[0].click().run()
    assert "Invalid user ID or password" in app.error[0].value

    app.text_input[1].set_value("password123")
    app.button[0].click().run()
    assert not app.exception
    app.text_input[0].set_value("Apple")
    app.number_input[0].set_value(50)
    next(button for button in app.button if button.label == "➕ Add").click().run()
    assert not app.exception
    assert entries[0][1] == users["alice"][0]
    assert entries[0][4:] == ("Apple", 50)
    assert len(app.dataframe[0].value) == 1
    assert app.dataframe[1].value.iloc[0, 0] == 50

    next(button for button in app.button if button.label == "Log out").click().run()
    assert "fooddiary_user" not in app.session_state
    app.text_input[2].set_value("bob")
    app.text_input[3].set_value("password456")
    app.text_input[4].set_value("password456")
    next(button for button in app.button if button.label == "Create account").click().run()
    app.text_input[0].set_value("bob")
    app.text_input[1].set_value("password456")
    next(button for button in app.button if button.label == "Log in").click().run()
    assert app.dataframe[0].value.empty
    assert app.dataframe[1].value.iloc[0, 0] == 0
    next(button for button in app.button if button.label == "Log out").click().run()

    app.text_input[0].set_value("alice")
    app.text_input[1].set_value("password123")
    next(button for button in app.button if button.label == "Log in").click().run()
    assert len(app.dataframe[0].value) == 1
    app.selectbox[0].select_index(1).run()
    app.text_input[0].set_value("Pear")
    next(button for button in app.button if button.label == "✏️ Update").click().run()
    assert entries[0][4] == "Pear"

    app.selectbox[0].select_index(1).run()
    next(button for button in app.button if button.label == "❌ Delete").click().run()
    assert not entries
    assert app.dataframe[1].value.iloc[0, 0] == 0
    next(button for button in app.button if button.label == "Log out").click().run()
    assert "fooddiary_user" not in app.session_state

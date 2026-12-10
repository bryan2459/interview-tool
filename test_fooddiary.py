from datetime import datetime
from unittest.mock import MagicMock

import fooddiary_db as db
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
    next(button for button in app.button if button.label == "Log out").click().run()
    assert "fooddiary_user" not in app.session_state

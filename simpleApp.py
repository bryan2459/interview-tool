from datetime import datetime
from dataclasses import dataclass
import sqlite3

@dataclass
class Person:
    name: str
    address: str
    age: int
    registered: datetime
  

def create_db():
    conn = sqlite3.connect("people.db")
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
    conn = sqlite3.connect("people.db")
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO person (name, address, age, registered)
        VALUES (?, ?, ?, ?)
    """, (
        person.name,
        person.address,
        person.age,
        person.registered.isoformat()
    ))

    conn.commit()
    conn.close()


def get_people():
    conn = sqlite3.connect("people.db")
    cursor = conn.cursor()

    cursor.execute("SELECT name, address, age, registered FROM person")
    rows = cursor.fetchall()

    conn.close()
    return rows



def get_current_datetime():
    return datetime.now()

#main line
def main():
    create_db() 


    now = get_current_datetime()
    p = Person("Derek", "Sydney", 32, now)

    insert_person(p)

    print("Person added to database")

    for row in get_people():
        print(row)

if __name__ == "__main__":
    main()        




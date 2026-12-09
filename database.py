import sqlite3

def init_db():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()

    c.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        password TEXT
    )
    ''')

    # NEW TABLE
    c.execute('''
    CREATE TABLE IF NOT EXISTS candidates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        symbol TEXT,
        PHOTO TEXT
    )
    ''')

    conn.commit()
    conn.close()

def add_user(username, password):
    conn = sqlite3.connect('database.db')
    c = conn.cursor()

    c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))

    conn.commit()
    conn.close()

def check_user(username, password):
    conn = sqlite3.connect('database.db')
    c = conn.cursor()

    c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
    user = c.fetchone()

    conn.close()
    return user
def add_candidate(name, symbol, photo):
    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    c.execute(
        "INSERT INTO candidates (name, symbol, photo) VALUES (?, ?, ?)",
        (name, symbol, photo)
    )

    conn.commit()
    conn.close()
    

def get_candidates():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()

    c.execute("SELECT * FROM candidates")
    candidates = c.fetchall()

    conn.close()
    return candidates

def delete_candidate(candidate_id):
    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    c.execute("DELETE FROM candidates WHERE id=?", (candidate_id,))

    conn.commit()
    conn.close()
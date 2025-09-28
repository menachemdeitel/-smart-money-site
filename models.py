import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

SCHEMA = '''
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    totp_secret TEXT,
    is_2fa_enabled INTEGER DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS budgets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    amount REAL NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS scores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    score INTEGER NOT NULL,
    reason TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY(user_id) REFERENCES users(id)
);
'''

def get_conn(db_path):
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db(db_path):
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.executescript(SCHEMA)
    conn.commit()
    conn.close()

# Simple user helpers
def create_user(db_path, username, email, password):
    conn = get_conn(db_path)
    cur = conn.cursor()
    password_hash = generate_password_hash(password)
    now = datetime.utcnow().isoformat()
    cur.execute('INSERT INTO users (username, email, password_hash, created_at) VALUES (?,?,?,?)',
                (username, email, password_hash, now))
    conn.commit()
    uid = cur.lastrowid
    conn.close()
    return uid

def set_totp_secret(db_path, user_id, secret):
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute('UPDATE users SET totp_secret = ?, is_2fa_enabled = 1 WHERE id = ?', (secret, user_id))
    conn.commit()
    conn.close()

def disable_2fa(db_path, user_id):
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute('UPDATE users SET totp_secret = NULL, is_2fa_enabled = 0 WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()

def get_user_by_username(db_path, username):
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute('SELECT * FROM users WHERE username = ?', (username,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None

def get_user_by_id(db_path, user_id):
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute('SELECT * FROM users WHERE id = ?', (user_id,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None

def authenticate_user(db_path, username, password):
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute('SELECT * FROM users WHERE username = ?', (username,))
    row = cur.fetchone()
    conn.close()
    if row and check_password_hash(row['password_hash'], password):
        return dict(row)
    return None

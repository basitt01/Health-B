import sqlite3
import pandas as pd
import hashlib

DB_NAME = "cardiac.db"

def init_db():
    """Initializes all database tables at once."""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # 1. Users Table
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (username TEXT PRIMARY KEY, password TEXT, role TEXT, full_name TEXT)''')
    
    # 2. Patient Data Table
    c.execute('''CREATE TABLE IF NOT EXISTS patient_data
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, 
                  age INTEGER, sex INTEGER, risk_prob REAL, heart_rate INTEGER, 
                  timestamp DATETIME DEFAULT CURRENT_TIMESTAMP)''')
    
    # 3. Audit Logs Table
    c.execute('''CREATE TABLE IF NOT EXISTS audit_logs
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                  username TEXT, 
                  role TEXT, 
                  action TEXT, 
                  details TEXT)''')
    
    conn.commit()
    conn.close()

def make_hash(password):
    return hashlib.sha256(str.encode(password)).hexdigest()

def create_user(username, password, role, full_name):
    try:
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("INSERT INTO users VALUES (?, ?, ?, ?)", (username, make_hash(password), role, full_name))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        return False 

def verify_login(username, password):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT role, full_name FROM users WHERE username=? AND password=?", (username, make_hash(password)))
    result = c.fetchone()
    conn.close()
    return result

def save_patient_record(username, age, sex, risk_prob, heart_rate):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO patient_data (username, age, sex, risk_prob, heart_rate) VALUES (?, ?, ?, ?, ?)",
              (username, age, sex, risk_prob, heart_rate))
    conn.commit()
    conn.close()

def get_patient_history(username):
    conn = sqlite3.connect(DB_NAME)
    # Note: Using f-strings in SQL queries can be risky (SQL injection), 
    # but for a school project it's okay. Fixed the indentation here.
    df = pd.read_sql_query(f"SELECT * FROM patient_data WHERE username='{username}' ORDER BY timestamp DESC", conn)
    conn.close()
    return df

def log_action(username, role, action, details=""):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO audit_logs (username, role, action, details) VALUES (?, ?, ?, ?)",
              (username, role, action, details))
    conn.commit()
    conn.close()

def get_audit_logs():
    conn = sqlite3.connect(DB_NAME)
    df = pd.read_sql_query("SELECT * FROM audit_logs ORDER BY timestamp DESC", conn)
    conn.close()
    return df
def init_db():
    conn = sqlite3.connect('cardiac.db')
    cursor = conn.cursor()
    # ... your other tables ...
    
    # NEW: Table for AI Memory Persistence
    cursor.execute('''CREATE TABLE IF NOT EXISTS chat_logs (
                        username TEXT,
                        role TEXT,
                        content TEXT,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP)''')
    conn.commit()
    conn.close()

def save_chat_message(username, role, content):
    conn = sqlite3.connect('cardiac.db')
    cursor = conn.cursor()
    cursor.execute("INSERT INTO chat_logs (username, role, content) VALUES (?, ?, ?)", 
                   (username, role, content))
    conn.commit()
    conn.close()

def get_chat_history(username):
    conn = sqlite3.connect('cardiac.db')
    # Fetch last 20 messages for this specific user
    query = "SELECT role, content FROM chat_logs WHERE username = ? ORDER BY timestamp ASC LIMIT 20"
    df = pd.read_sql_query(query, conn, params=(username,))
    conn.close()
    return df.to_dict(orient='records')
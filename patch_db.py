import sqlite3

def patch_database():
    conn = sqlite3.connect('cardiac.db')
    cursor = conn.cursor()
    
    print("Checking for Forensic Ledger tables...")
    
    # Create the chat_logs table for AI persistence
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chat_logs (
            username TEXT,
            role TEXT,
            content TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Also ensuring your other core tables are present just in case
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password TEXT,
            role TEXT,
            full_name TEXT
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS patient_data (
            username TEXT,
            heart_rate INTEGER,
            risk_prob REAL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    conn.commit()
    conn.close()
    print("✅ Database Patched: 'chat_logs' table is now online.")

if __name__ == "__main__":
    patch_database()
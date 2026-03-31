import sqlite3

def delete_user(target_username):
    conn = sqlite3.connect('cardiac.db')
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE username = ?", (target_username,))
    conn.commit()
    conn.close()
    print(f"Identity '{target_username}' has been purged from the ledger.")

if __name__ == "__main__":
    delete_user('tech') # Change this to the ID you want to clear
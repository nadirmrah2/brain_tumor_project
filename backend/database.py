import sqlite3

DB_NAME = "neuroscan.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # 1. User Management Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        full_name TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('Utilisateur Standard', 'Administrateur'))
    )
    """)
    
    # 2. Enhanced Diagnostic Logs Table (with validation status tracking)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS audit_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL,
        username TEXT NOT NULL,
        prediction TEXT NOT NULL,
        confidence TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'En attente de validation' CHECK(status IN ('En attente de validation', 'Validé', 'Rejeté'))
    )
    """)
    
    # Seed default Admin account (Signs in directly)
    try:
        cursor.execute("INSERT INTO users (username, password, full_name, role) VALUES (?, ?, ?, ?)", 
                       ("admin", "admin123", "Admin System", "Administrateur"))
        print("[DATABASE] Direct Administrator account pre-seeded successfully.")
    except sqlite3.IntegrityError:
        pass

    conn.commit()
    conn.close()
    print("[DATABASE] Database initialization complete.")

if __name__ == "__main__":
    init_db()
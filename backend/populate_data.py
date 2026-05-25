# backend/populate_data.py
import sqlite3
import random
from datetime import datetime, timedelta

DB_NAME = "neuroscan.db"

def inject_demo_data():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # 1. Add a variety of Doctor accounts
    doctors = [
        ("dr_mzir", "doctor123", "Dr. Massil Mzir"),
        ("dr_boudiaf", "doctor123", "Dr. Amine Boudiaf"),
        ("dr_merad", "doctor123", "Dr. Lilia Merad"),
        ("dr_hadj", "doctor123", "Dr. Yacine Hadj"),
        ("dr_khaldi", "doctor123", "Dr. Sofia Khaldi")
    ]
    
    for username, password, full_name in doctors:
        try:
            cursor.execute("""
                INSERT INTO users (username, password, full_name, role)
                VALUES (?, ?, ?, 'Utilisateur Standard')
            """, (username, password, full_name))
        except sqlite3.IntegrityError:
            pass # Already exists

    # 2. Add a realistic history of MRI scans over the last few days
    predictions = ["Gliome Détecté", "Sain", "Méningiome Détecté"]
    statuses = ["Validé", "Rejeté", "En attente de validation"]
    
    # Clear old logs so we have a fresh, clean demo set
    cursor.execute("DELETE FROM audit_logs")
    
    base_time = datetime.now()
    
    for i in range(25): # Let's create 25 realistic historical scans
        # Pick a random doctor, outcome, and confidence level
        doc = random.choice(doctors)[0]
        pred = random.choice(predictions)
        conf = f"{random.uniform(85.0, 99.5):.1f}%"
        
        # Make some valid/rejected, and leave the most recent ones pending
        if i < 5:
            status = "En attente de validation"
            timestamp = base_time.strftime("%Y-%m-%d %H:%M:%S")
        else:
            status = random.choice(["Validé", "Validé", "Rejeté"]) # Mostly validated
            # Scatter timestamps into the past days
            past_date = base_time - timedelta(days=random.randint(1, 5), hours=random.randint(1, 12))
            timestamp = past_date.strftime("%Y-%m-%d %H:%M:%S")
            
        cursor.execute("""
            INSERT INTO audit_logs (timestamp, username, prediction, confidence, status)
            VALUES (?, ?, ?, ?, ?)
        """, (timestamp, doc, pred, conf, status))
        
    conn.commit()
    conn.close()
    print("🚀 [SUCCESS] 5 Doctor accounts and 25 realistic MRI logs injected into neuroscan.db!")

if __name__ == "__main__":
    inject_demo_data()
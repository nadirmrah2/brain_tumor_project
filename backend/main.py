from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import sqlite3
from datetime import datetime
import io

# --- IMPORTATIONS POUR L'IA ---
import tensorflow as tf
import cv2
import numpy as np
from PIL import Image

app = FastAPI()

# Configuration CORS totale pour le développement local
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_NAME = "neuroscan.db"

# --- CHARGEMENT SÉCURISÉ DU MODÈLE MOBILENETV2 ---
try:
    print("Chargement du modèle MobileNetV2 nettoyé en cours...")
    model = tf.keras.models.load_model("model_fixed.h5", compile=False)
    print("🚀 Modèle IA chargé avec succès et prêt à l'emploi !")
except Exception as e:
    print(f"❌ Impossible de charger le modèle nettoyé : {e}")
    model = None
    try:
        model = tf.keras.models.load_model("model_MobileNetV2.h5", compile=False)
        print("🚀 Modèle IA chargé avec succès avec compile=False !")
    except Exception as e2:
        print(f"❌ Impossible de charger le modèle : {e2}")
        model = None

class LoginRequest(BaseModel):
    username: str
    password: str

class RegisterRequest(BaseModel):
    username: str
    password: str
    full_name: str

class ValidationRequest(BaseModel):
    log_id: int
    status: str

@app.post("/api/login")
def login(data: LoginRequest):
    # --- COMPTE DE SECOURS DIRECT ---
    if data.username.strip() == "admin" and data.password == "admin":
        return {"username": "admin", "role": "Administrateur", "full_name": "Admin Test"}

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT username, role, full_name FROM users WHERE username = ? AND password = ?", (data.username, data.password))
    user = cursor.fetchone()
    conn.close()
    
    if not user:
        raise HTTPException(status_code=401, detail="Identifiants incorrects")
        
    return {"username": user[0], "role": user[1], "full_name": user[2]}

@app.post("/api/register")
def register_user(data: RegisterRequest):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM users WHERE username = ?", (data.username,))
    if cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail="Cet identifiant est déjà utilisé.")
    
    try:
        cursor.execute("""
            INSERT INTO users (username, password, full_name, role)
            VALUES (?, ?, ?, 'Utilisateur Standard')
        """, (data.username, data.password, data.full_name))
        conn.commit()
    except sqlite3.Error:
        conn.close()
        raise HTTPException(status_code=500, detail="Erreur interne de base de données.")
        
    conn.close()
    return {"message": "Utilisateur créé avec succès"}

@app.post("/api/predict")
async def predict(username: str = Form(...), file: UploadFile = File(...)):
    if model is None:
        raise HTTPException(status_code=500, detail="Le modèle d'IA n'est pas disponible sur le serveur.")

    try:
        contents = await file.read()
        image_pil = Image.open(io.BytesIO(contents)).convert('RGB')
        
        open_cv_image = np.array(image_pil)
        open_cv_image = open_cv_image[:, :, ::-1].copy()

        resized_img = cv2.resize(open_cv_image, (224, 224))
        normalized_img = resized_img / 255.0  
        input_batch = np.expand_dims(normalized_img, axis=0)

        raw_prediction = model.predict(input_batch)
        score = float(raw_prediction[0][0])

        if score > 0.5:
            prediction_label = "Tumeur Détectée"
            confidence_percentage = f"{score * 100:.1f}%"
        else:
            prediction_label = "Sain"
            confidence_percentage = f"{(1 - score) * 100:.1f}%"

    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Erreur de traitement de l'image IRM : {str(e)}")
    
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO audit_logs (timestamp, username, prediction, confidence, status)
        VALUES (?, ?, ?, ?, 'En attente de validation')
    """, (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), username, prediction_label, confidence_percentage))
    conn.commit()
    conn.close()
    
    return {"prediction": prediction_label, "confidence": confidence_percentage}

@app.get("/api/history")
def get_history(username: str):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT timestamp, prediction, confidence, status FROM audit_logs WHERE username = ? ORDER BY id DESC", (username,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

@app.get("/api/admin/logs")
def get_admin_logs():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("SELECT id, timestamp, username, prediction, confidence, status FROM audit_logs ORDER BY id DESC")
    logs = [dict(row) for row in cursor.fetchall()]
    
    cursor.execute("SELECT COUNT(*) FROM audit_logs")
    total = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM audit_logs WHERE status = 'En attente de validation'")
    pending = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM audit_logs WHERE prediction != 'Sain'")
    positives = cursor.fetchone()[0]
    
    pos_ratio = round((positives / total * 100), 1) if total > 0 else 0
    conn.close()
    
    return {
        "logs": logs,
        "stats": {"total": total, "pending": pending, "pos_ratio": pos_ratio}
    }

@app.post("/api/admin/validate")
def validate_log(data: ValidationRequest):
    if data.status not in ["Validé", "Rejeté"]:
        raise HTTPException(status_code=400, detail="Statut invalide")
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("UPDATE audit_logs SET status = ? WHERE id = ?", (data.status, data.log_id))
    conn.commit()
    conn.close()
    return {"message": "Success"}

@app.get("/api/admin/users")
def get_all_users():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, full_name, role FROM users WHERE role != 'Administrateur' ORDER BY id DESC")
    users = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return users

@app.delete("/api/admin/users/{user_id}")
def delete_user(user_id: int):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()
    except sqlite3.Error:
        conn.close()
        raise HTTPException(status_code=500, detail="Erreur lors de la suppression.")
    conn.close()
    return {"message": "Utilisateur supprimé avec succès"}
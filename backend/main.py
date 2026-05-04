from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
import random

app = FastAPI()

# This allows your local HTML file to talk to this Python server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"status": "Server is running!"}

@app.post("/predict")
async def predict(file: UploadFile = File(...)):
    # This is a placeholder for your partner's actual CNN model
    responses = [
        {"prediction": "Tumeur détectée", "type": "Gliome", "confidence": "94.2%"},
        {"prediction": "Sain", "type": "N/A", "confidence": "98.5%"},
        {"prediction": "Tumeur détectée", "type": "Méningiome", "confidence": "89.1%"}
    ]
    return random.choice(responses)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
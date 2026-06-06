import uuid
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sklearn.linear_model import LinearRegression

app = FastAPI(title="Student Performance Predictor API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ABAC
USERS = {
    "admin":     {"password": "admin123", "role": "admin"},
    "mahasiswa": {"password": "mhs123",   "role": "mahasiswa"},
}

TOKEN_STORE = {}  # {token: {"username": str, "role": str}}

np.random.seed(42)
N = 200

kepanitiaan_org = np.random.randint(0, 10, N)
jam_tidur       = np.random.uniform(4, 9, N)
jam_belajar     = np.random.uniform(1, 8, N)
angkatan        = np.random.choice([2021, 2022, 2023, 2024, 2025], N)
semester        = np.random.randint(1, 9, N)

ipk = (
    0.35 * jam_belajar
    + 0.10 * jam_tidur
    - 0.05 * kepanitiaan_org
    + 0.20 * (semester / 8)
    - 0.05 * ((angkatan - 2021) / 3)
    + 1.5
    + np.random.normal(0, 0.2, N)
).clip(1.5, 4.0)

def categorize(val):
    if val >= 3.5:   return "Sangat memuaskan"
    elif val >= 3.0: return "Memuaskan"
    elif val >= 2.5: return "Cukup"
    else:            return "Perhatian"

df = pd.DataFrame({
    "student_id":      [f"S{str(i+1).zfill(3)}" for i in range(N)],
    "kepanitiaan_org": kepanitiaan_org,
    "jam_tidur":       jam_tidur.round(1),
    "jam_belajar":     jam_belajar.round(1),
    "angkatan":        angkatan,
    "semester":        semester,
    "ipk":             ipk.round(2),
    "predikat":        [categorize(v) for v in ipk],
})

# Train model 
X = df[["kepanitiaan_org", "jam_tidur", "jam_belajar", "angkatan", "semester"]].values
y = df["ipk"].values
model = LinearRegression()
model.fit(X, y)
print(f"Model trained. R2 = {model.score(X, y):.3f}")

# Schemas
class LoginRequest(BaseModel):
    username: str
    password: str

class PredictRequest(BaseModel):
    kepanitiaan_org: int
    jam_tidur:       float
    jam_belajar:     float
    angkatan:        int
    semester:        int

# ABAC token verification + policy check 
def verify_token(token: str, required_role: str = None):
    """ABAC: verifikasi token dan periksa atribut role pengguna."""
    if token not in TOKEN_STORE:
        raise HTTPException(status_code=401, detail="Token tidak valid")
    user_data = TOKEN_STORE[token]
    if required_role and user_data["role"] != required_role:
        raise HTTPException(status_code=403, detail="Akses ditolak")
    return user_data

@app.get("/health")
def health():
    return {"status": "ok", "records": len(df)}

@app.post("/login")
def login(req: LoginRequest):
    user = USERS.get(req.username)
    if not user or user["password"] != req.password:
        raise HTTPException(status_code=401, detail="Username atau password salah")
    token = str(uuid.uuid4())
    TOKEN_STORE[token] = {"username": req.username, "role": user["role"]}
    return {"username": req.username, "role": user["role"], "token": token}

@app.get("/data")
def get_data(token: str):
    verify_token(token, "admin")  
    return df.to_dict(orient="records")

@app.get("/summary")
def get_summary(token: str):
    verify_token(token, "admin") 
    return {
        "total_mahasiswa":  len(df),
        "rata_rata_ipk":    round(df["ipk"].mean(), 2),
        "avg_kepanitiaan":  round(df["kepanitiaan_org"].mean(), 1),
        "avg_jam_tidur":    round(df["jam_tidur"].mean(), 1),
        "avg_jam_belajar":  round(df["jam_belajar"].mean(), 1),
        "angkatan_range":   f"{df['angkatan'].min()} - {df['angkatan'].max()}",
        "semester_range":   f"{df['semester'].min()} - {df['semester'].max()}",
    }

@app.post("/predict")
def predict(req: PredictRequest, token: str):
    verify_token(token)  
    X_input = np.array([[
        req.kepanitiaan_org,
        req.jam_tidur,
        req.jam_belajar,
        req.angkatan,
        req.semester,
    ]])
    raw = float(model.predict(X_input)[0])
    predicted_ipk = round(max(1.0, min(4.0, raw)), 2)
    return {
        "predicted_ipk": predicted_ipk,
        "predikat":       categorize(predicted_ipk),
    }
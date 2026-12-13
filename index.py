
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="FairFarm AI API",
    description="Backend API for FairFarm AI",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {
        "message": "Welcome to FairFarm AI API",
        "status": "running"
    }

@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "project": "FairFarm AI"
    }

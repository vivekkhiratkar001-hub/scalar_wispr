from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .settings import *
from . import db
from . import models

app = FastAPI(title="PHC ReportReady")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.on_event("startup")
def startup():
    db.connect()
    db.Base.metadata.create_all(db.engine)

@app.get("/api/health")
def health():
    return {"status":"ok"}

@app.get("/api/config")
def config():
    return {
        "database":"ok",
        "wispr_flow":"ok",
        "browser_speech":"ok",
        "llm_fallback":"ok" if LLM_API_KEY else "key_not_set",
        "voice_note":"ok" if SARVAM_API_KEY else "key_not_set",
        "phone_line":"ok" if TELEPHONY_AUTH_TOKEN else "key_not_set",
    }

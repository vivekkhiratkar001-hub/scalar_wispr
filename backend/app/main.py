import asyncio
import json
import uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy import select
from .settings import *
from . import db
from . import models
from .dialogue import Session as DialogueSession, process, T

app = FastAPI(title="PHC ReportReady")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

sessions = {}
subscribers = []

def opening_greeting(language: str) -> str:
    hour = datetime.now(ZoneInfo("Asia/Kolkata")).hour
    period = "morning" if hour < 12 else "afternoon" if hour < 17 else "evening"
    if language == "hi":
        greetings = {"morning":"सुप्रभात।", "afternoon":"नमस्कार।", "evening":"शुभ संध्या।"}
        return f"{greetings[period]} मैं जाँच करूंगा कि आपकी रिपोर्ट तैयार है या नहीं।"
    return f"Good {period}. I will check whether your report is ready."

@app.on_event("startup")
def startup():
    db.connect()
    db.Base.metadata.create_all(db.engine)
    seed()

def seed():
    today = datetime.utcnow().date()
    rows = [
        ("4521","Blood test",today.isoformat(),"READY",(today+timedelta(days=0)).isoformat(),"8:00 AM - 11:00 AM"),
        ("4522","Blood test",today.isoformat(),"PROCESSING",(today+timedelta(days=1)).isoformat(),""),
        ("4524","Urine test",today.isoformat(),"SENT_TO_DISTRICT_LAB",(today+timedelta(days=3)).isoformat(),""),
        ("4523","Blood sugar",today.isoformat(),"READY",(today+timedelta(days=0)).isoformat(),"9:00 AM - 12:00 PM"),
        ("4525","Chest test",(today-timedelta(days=1)).isoformat(),"PROCESSING",(today+timedelta(days=2)).isoformat(),""),
        ("4526","Urine test",(today-timedelta(days=1)).isoformat(),"READY",(today+timedelta(days=0)).isoformat(),"10:00 AM - 1:00 PM"),
        ("4527","Blood test",(today-timedelta(days=2)).isoformat(),"SENT_TO_DISTRICT_LAB",(today+timedelta(days=4)).isoformat(),""),
        ("4528","X-ray",(today-timedelta(days=1)).isoformat(),"READY",(today+timedelta(days=0)).isoformat(),"8:30 AM - 11:30 AM"),
        ("4529","Blood sugar",(today.isoformat()),"PROCESSING",(today+timedelta(days=1)).isoformat(),""),
        ("4530","Blood test",(today-timedelta(days=1)).isoformat(),"READY",(today+timedelta(days=0)).isoformat(),"9:00 AM - 12:00 PM"),
    ]
    with db.SessionLocal() as session:
        for token,test,collected,status,ready,hours in rows:
            if not session.scalar(select(models.Sample).where(models.Sample.token==token)):
                session.add(models.Sample(token=token,test_type=test,collected_date=collected,status=status,expected_ready_date=ready,counter_hours=hours))
        session.commit()

def publish(event):
    for queue in list(subscribers):
        queue.put_nowait(event)

@app.get("/api/health")
def health():
    return {"status":"ok"}

@app.get("/api/config")
def config():
    return {
        "database":"ok",
        "browser_stt":"ok",
        "browser_speech":"ok",
        "llm_fallback":"ok" if LLM_API_KEY else "key_not_set",
        "voice_note":"ok" if SARVAM_API_KEY else "key_not_set",
        "phone_line":"ok" if TELEPHONY_AUTH_TOKEN else "key_not_set",
    }

class Turn(BaseModel):
    session_id: str
    text: str = ""
    language_hint: str = "en"
    input_method: str = "wispr_flow"

class SampleIn(BaseModel):
    token: str | None = None
    test_type: str = "Blood test"
    collected_date: str | None = None
    status: str = "PROCESSING"
    expected_ready_date: str | None = None
    counter_hours: str = ""

@app.post("/api/session")
def create_session(language_hint: str = "en"):
    language = language_hint if language_hint in ("en", "hi") else "en"
    sid = str(uuid.uuid4())
    sessions[sid] = DialogueSession(id=sid, lang=language)
    return {"session_id":sid,"reply_text":opening_greeting(language),"reply_lang":language,"state":"ASK_TOKEN"}

@app.post("/api/turn")
def turn(body: Turn):
    session = sessions.get(body.session_id)
    if not session:
        raise HTTPException(404,"session not found")
    reply,state = process(session,body.text,body.language_hint,STALE_STATUS_HOURS)
    session.turns.append({"raw":body.text,"normalised":" ".join(body.text.lower().split()),"parsed_digits":session.token})
    parsed = session.token if len(session.token)==4 else None
    if state == "RESULT_REQUEST":
        with db.SessionLocal() as dbs:
            sample = dbs.scalar(select(models.Sample).where(models.Sample.token==session.token))
            if not sample:
                session.state = "UNKNOWN_CONFIRM"
                reply = T[session.lang]["unknown"]
                state = "UNKNOWN_CONFIRM"
            else:
                stale = datetime.utcnow()-sample.updated_at.replace(tzinfo=None) > timedelta(hours=STALE_STATUS_HOURS)
                if stale:
                    reply = T[session.lang]["stale"]
                elif sample.status == "READY":
                    reply = T[session.lang]["ready"].format(hours=sample.counter_hours or "check with counter")
                elif sample.status == "PROCESSING":
                    reply = T[session.lang]["processing"].format(date=sample.expected_ready_date)
                else:
                    reply = T[session.lang]["district"].format(date=sample.expected_ready_date)
                session.state = "OFFER"
                state = "OFFER"
                outcome = sample.status
                dbs.add(models.CallLog(language=session.lang,token=session.token,input_method=body.input_method,outcome=outcome))
                dbs.commit()
                publish({"type":"call-log","token":session.token,"status":outcome})
    end_call = state in ("ENDED","OFFER")
    return {"reply_text":reply,"reply_lang":session.lang,"state":state,"normalised_text":" ".join(body.text.lower().split()),"parsed_digits":parsed,"end_call":end_call}

@app.get("/api/samples")
def get_samples():
    with db.SessionLocal() as dbs:
        rows=dbs.scalars(select(models.Sample).order_by(models.Sample.token)).all()
        return [sample_dict(r) for r in rows]

def sample_dict(r):
    return {"token":r.token,"test_type":r.test_type,"collected_date":r.collected_date,"status":r.status,"expected_ready_date":r.expected_ready_date,"counter_hours":r.counter_hours,"updated_at":r.updated_at.isoformat()}

@app.post("/api/samples")
def add_sample(body: SampleIn):
    with db.SessionLocal() as dbs:
        token=body.token
        if not token:
            import random
            for _ in range(100):
                candidate=f"{random.randint(1000,9999)}"
                if not dbs.scalar(select(models.Sample).where(models.Sample.token==candidate)):
                    token=candidate
                    break
        if dbs.scalar(select(models.Sample).where(models.Sample.token==token)):
            raise HTTPException(409,"token exists")
        r=models.Sample(token=token,test_type=body.test_type,collected_date=body.collected_date or datetime.utcnow().date().isoformat(),status=body.status,expected_ready_date=body.expected_ready_date or datetime.utcnow().date().isoformat(),counter_hours=body.counter_hours)
        dbs.add(r); dbs.commit(); dbs.refresh(r)
        publish({"type":"sample","token":token,"status":body.status})
        return sample_dict(r)

@app.patch("/api/samples/{token}")
def patch_sample(token:str, body:SampleIn):
    with db.SessionLocal() as dbs:
        r=dbs.scalar(select(models.Sample).where(models.Sample.token==token))
        if not r: raise HTTPException(404,"sample not found")
        r.status=body.status
        r.expected_ready_date=body.expected_ready_date or r.expected_ready_date
        r.counter_hours=body.counter_hours or r.counter_hours
        r.updated_at=datetime.utcnow()
        dbs.commit(); dbs.refresh(r)
        publish({"type":"sample","token":token,"status":r.status})
        return sample_dict(r)

@app.get("/api/call-logs")
def call_logs():
    with db.SessionLocal() as dbs:
        rows=dbs.scalars(select(models.CallLog).order_by(models.CallLog.timestamp.desc()).limit(100)).all()
        return [{"timestamp":r.timestamp.isoformat(),"language":r.language,"token":r.token,"input_method":r.input_method,"outcome":r.outcome} for r in rows]

@app.get("/api/impact")
def impact():
    with db.SessionLocal() as dbs:
        count=dbs.query(models.CallLog).filter(models.CallLog.outcome != "READY").count()
        return {"trips_avoided":count,"hours_saved":count*3,"rupees_saved":count*100}

@app.get("/api/events")
async def events():
    async def stream():
        queue=asyncio.Queue(); subscribers.append(queue)
        try:
            yield "retry: 2000\n\n"
            while True:
                event=await queue.get()
                yield f"data: {json.dumps(event)}\n\n"
        except asyncio.CancelledError:
            subscribers.remove(queue)
    return StreamingResponse(stream(),media_type="text/event-stream",headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})

class VoiceNote(BaseModel):
    text: str = ""

@app.post("/api/voice-note")
def voice_note(body:VoiceNote):
    if not SARVAM_API_KEY:
        return {"status":"key_not_set"}
    return {"status":"ok","text":body.text}

class Telephony(BaseModel):
    call_id:str
    text:str

@app.post("/api/telephony/webhook")
def telephony(body:Telephony):
    if not TELEPHONY_AUTH_TOKEN:
        return {"status":"key_not_set"}
    sid=str(uuid.uuid4()); sessions[sid]=DialogueSession(id=sid)
    reply,state=process(sessions[sid],body.text,"auto")
    return {"status":"ok","reply_text":reply,"state":state}

"""SwasthyaVaani backend: FastAPI + SQLite. Symptom intake only - never diagnoses."""
import os, json, re, sqlite3, secrets, hashlib, hmac
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Literal
import httpx
from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

DB = os.getenv("DB_PATH", "swasthya.db")
KEY = os.getenv("ANTHROPIC_API_KEY")          # never sent to the frontend
MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")
Lang = Literal["te", "hi", "ta", "kn", "en"]
LNAME = {"te": "Telugu", "hi": "Hindi", "ta": "Tamil", "kn": "Kannada", "en": "English"}
ORDER = ["dur", "sev", "other", "worse", "med"]
LABEL = {"dur": "Duration", "sev": "Severity", "other": "Additional symptoms",
         "worse": "Whether symptoms are worsening", "med": "Prior medical attention"}

# Fixed, adaptive-order questions used in demo mode (one at a time).
Q = {
 "greet": {"en": "Namaste! Welcome to SwasthyaVaani. Please tell me how you are feeling today.",
  "hi": "नमस्ते! स्वास्थ्यवाणी में आपका स्वागत है। कृपया बताइए आज आप कैसा महसूस कर रहे हैं।",
  "te": "నమస్తే! స్వాస్థ్యవాణికి స్వాగతం. ఈ రోజు మీకు ఎలా ఉందో చెప్పండి.",
  "ta": "வணக்கம்! ஸ்வாஸ்த்யவாணிக்கு வரவேற்கிறோம். இன்று உங்களுக்கு எப்படி இருக்கிறது என்று சொல்லுங்கள்.",
  "kn": "ನಮಸ್ಕಾರ! ಸ್ವಾಸ್ಥ್ಯವಾಣಿಗೆ ಸ್ವಾಗತ. ಇಂದು ನಿಮಗೆ ಹೇಗನಿಸುತ್ತಿದೆ ಎಂದು ಹೇಳಿ."},
 "dur": {"en": "When did your symptoms begin?", "hi": "ये लक्षण कब शुरू हुए?",
  "te": "ఈ లక్షణాలు ఎప్పుడు మొదలయ్యాయి?", "ta": "இந்த அறிகுறிகள் எப்போது தொடங்கின?",
  "kn": "ಈ ಲಕ್ಷಣಗಳು ಯಾವಾಗ ಶುರುವಾದವು?"},
 "sev": {"en": "How strong is the pain or discomfort: mild, moderate or severe?",
  "hi": "तकलीफ कितनी तेज़ है? कम, मध्यम या ज़्यादा?",
  "te": "నొప్పి లేదా ఇబ్బంది ఎంత ఎక్కువగా ఉంది? తక్కువ, మధ్యస్థం, లేదా ఎక్కువ?",
  "ta": "வலி அல்லது சிரமம் எவ்வளவு அதிகம்? குறைவு, மிதம், அதிகம்?",
  "kn": "ನೋವು ಅಥವಾ ತೊಂದರೆ ಎಷ್ಟು ಇದೆ? ಕಡಿಮೆ, ಮಧ್ಯಮ, ಹೆಚ್ಚು?"},
 "other": {"en": "Are you having any other symptoms?", "hi": "क्या कोई और लक्षण भी हैं?",
  "te": "ఇంకా ఏమైనా లక్షణాలు ఉన్నాయా?", "ta": "வேறு ஏதாவது அறிகுறிகள் உள்ளனவா?",
  "kn": "ಬೇರೆ ಯಾವುದಾದರೂ ಲಕ್ಷಣಗಳಿವೆಯೇ?"},
 "worse": {"en": "Are these symptoms getting worse?", "hi": "क्या ये लक्षण बढ़ रहे हैं?",
  "te": "ఈ లక్షణాలు ఎక్కువ అవుతున్నాయా?", "ta": "இந்த அறிகுறிகள் அதிகரிக்கின்றனவா?",
  "kn": "ಈ ಲಕ್ಷಣಗಳು ಹೆಚ್ಚಾಗುತ್ತಿವೆಯೇ?"},
 "med": {"en": "Have you already received medical attention for this?",
  "hi": "क्या आपने इसके लिए पहले इलाज या सलाह ली है?",
  "te": "దీనికి ఇప్పటికే వైద్య సహాయం తీసుకున్నారా?",
  "ta": "இதற்காக ஏற்கனவே மருத்துவ உதவி பெற்றீர்களா?",
  "kn": "ಇದಕ್ಕಾಗಿ ಈಗಾಗಲೇ ವೈದ್ಯಕೀಯ ಸಹಾಯ ಪಡೆದಿದ್ದೀರಾ?"}}

# Conservative keyword screen for warning signs. NOT clinically reviewed: have a clinician approve before real use.
URG = ["chest pain", "can't breathe", "cannot breathe", "difficulty breathing", "unconscious", "fainted",
       "seizure", "paralysis", "heavy bleeding", "सीने में दर्द", "सांस लेने में", "बेहोश",
       "ఛాతీ నొప్పి", "ఛాతిలో నొప్పి", "ఊపిరి", "స్పృహ", "நெஞ்சு வலி", "மூச்சு", "மயங்கி",
       "ಎದೆ ನೋವು", "ಉಸಿರಾಟ", "ಪ್ರಜ್ಞೆ"]
LEX = {"Headache": ["headache", "सिरदर्द", "తలనొప్పి", "தலைவலி", "ತಲೆನೋವು"],
       "Dizziness": ["dizz", "चक्कर", "తల తిరుగ", "తలతిరుగ", "மயக்கம்", "தலைசுற்று", "ತಲೆಸುತ್ತು"],
       "Fever": ["fever", "बुखार", "జ్వరం", "காய்ச்சல்", "ಜ್ವರ"],
       "Cough": ["cough", "खांसी", "దగ్గు", "இருமல்", "ಕೆಮ್ಮು"],
       "Stomach pain": ["stomach", "पेट दर्द", "కడుపు నొప్పి", "வயிற்று வலி", "ಹೊಟ್ಟೆ ನೋವು"],
       "Vomiting": ["vomit", "उल्टी", "వాంతి", "வாந்தி", "ವಾಂತಿ"],
       "Chest pain": ["chest pain", "सीने में दर्द", "ఛాతీ నొప్పి", "நெஞ்சு வலி", "ಎದೆ ನೋವು"],
       "Breathing difficulty": ["breath", "सांस", "ఊపిరి", "மூச்சு", "ಉಸಿರಾಟ"]}
DUR = re.compile(r"\d|day|week|month|hour|दिन|हफ्त|सप्ताह|महीने|घंटे|రోజు|వారం|నెల|గంట|நாள்|வாரம்|மாதம்|மணி|ದಿನ|ವಾರ|ತಿಂಗಳ|ಗಂಟೆ", re.I)

def now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")
def db():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row; return c
def hpw(pw, salt): return hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 200_000).hex()
def is_urgent(text): t = text.lower(); return any(k in t for k in URG)

class Msg(BaseModel):
    role: Literal["assistant", "patient"]
    text: str = Field("", max_length=2000)
    key: Optional[str] = Field(None, max_length=20)
    skipped: bool = False
class IntakeReq(BaseModel):
    lang: Lang
    messages: List[Msg] = Field(default_factory=list, max_length=40)
class SubmitReq(BaseModel):
    name: Optional[str] = Field(None, max_length=80)
    age: int = Field(ge=0, le=120)
    gender: Optional[Literal["F", "M", "O"]] = None
    lang: Lang
    consent: bool
    messages: List[Msg] = Field(max_length=40)
    summary: dict
class Login(BaseModel):
    email: str = Field(max_length=120)
    password: str = Field(max_length=200)
class StatusReq(BaseModel):
    status: Literal["New", "Under Review", "Reviewed", "Referred for Further Assessment"]
class NoteReq(BaseModel):
    text: str = Field(min_length=1, max_length=2000)

def build_summary(msgs: List[Msg]) -> dict:
    """Organise ONLY what the patient said. Nothing is inferred or invented."""
    ans, first, prev = {}, None, None
    for m in msgs:
        if m.role == "assistant": prev = m; continue
        k = prev.key if prev else None
        if k == "greet": first = m.text
        elif k in ORDER and not m.skipped and m.text.strip(): ans[k] = m.text.strip()
    pt = " ".join(m.text for m in msgs if m.role == "patient").lower()
    syms = [n for n, ws in LEX.items() if any(w in pt for w in ws)]
    if "dur" not in ans and first and DUR.search(first): ans["dur"] = first
    narr = "Patient reports " + (", ".join(s.lower() for s in syms) if syms else "symptoms described in their own words (see original statements)") + "."
    if "dur" in ans: narr += f' Duration (patient\'s words): "{ans["dur"]}".'
    if "sev" in ans: narr += f' Severity (patient-reported): "{ans["sev"]}".'
    return {"main_symptoms": syms, "original_complaint": first, "duration": ans.get("dur"),
            "severity": ans.get("sev"), "additional": ans.get("other"), "worsening": ans.get("worse"),
            "prior_care": ans.get("med"), "medical_history": None,
            "missing": [LABEL[k] for k in ORDER if k not in ans] + ["Medical history (not asked)"],
            "narrative": narr, "urgent": is_urgent(pt), "mode": "demo-rule-based"}

def llm(system, msgs, max_tokens=500):
    r = httpx.post("https://api.anthropic.com/v1/messages", timeout=30,
        headers={"x-api-key": KEY, "anthropic-version": "2023-06-01"},
        json={"model": MODEL, "max_tokens": max_tokens, "system": system, "messages": msgs})
    r.raise_for_status(); return r.json()["content"][0]["text"].strip()

def to_llm(msgs):
    out = [{"role": "user", "content": "(conversation start)"}]
    for m in msgs:
        role = "assistant" if m.role == "assistant" else "user"
        txt = m.text or "(skipped)"
        if out[-1]["role"] == role: out[-1]["content"] += "\n" + txt
        else: out.append({"role": role, "content": txt})
    return out

RULES = ("You are a symptom-intake assistant for rural Indian patients. NEVER diagnose, name likely diseases, "
         "prescribe, suggest treatment, or say the patient is safe. ")

app = FastAPI(title="SwasthyaVaani API")

@app.post("/api/intake")
def intake(r: IntakeReq):
    urg = any(is_urgent(m.text) for m in r.messages if m.role == "patient")
    if not r.messages:
        return {"question": Q["greet"][r.lang], "key": "greet", "done": False, "urgent": False, "mode": "ai" if KEY else "demo"}
    if KEY:
        try:
            asked = sum(m.role == "assistant" for m in r.messages)
            if asked >= 6: return {"question": None, "done": True, "urgent": urg, "mode": "ai"}
            t = llm(RULES + f"Ask exactly ONE short, simple follow-up question in {LNAME[r.lang]} about the patient's symptoms "
                    "(onset, severity, other symptoms, worsening, prior care). If you have enough, reply only DONE.", to_llm(r.messages), 150)
            if t.strip().upper().startswith("DONE"): return {"question": None, "done": True, "urgent": urg, "mode": "ai"}
            return {"question": t, "key": "llm", "done": False, "urgent": urg, "mode": "ai"}
        except Exception:
            pass  # fall through to demo mode
    asked = [m.key for m in r.messages if m.role == "assistant"]
    first = next((m.text for m in r.messages if m.role == "patient"), "")
    k = next((k for k in ORDER if k not in asked and not (k == "dur" and DUR.search(first))), None)
    return {"question": Q[k][r.lang] if k else None, "key": k, "done": k is None, "urgent": urg, "mode": "demo"}

@app.post("/api/summary")
def summary(r: IntakeReq):
    s = build_summary(r.messages)
    if KEY:
        try:
            j = json.loads(re.sub(r"```json|```", "", llm(RULES + "Return ONLY JSON with keys main_symptoms (list), duration, severity, additional, worsening, prior_care, medical_history, narrative. Write in English, use only what the patient said, null if unknown.", to_llm(r.messages), 700)))
            s.update({k: j[k] for k in ("main_symptoms", "duration", "severity", "additional", "worsening", "prior_care", "medical_history", "narrative") if k in j})
            s["mode"] = "ai-organized"
        except Exception:
            pass
    return s

@app.post("/api/submit")
def submit(r: SubmitReq):
    if not r.consent: raise HTTPException(400, "Consent is required")
    if len(json.dumps(r.summary)) > 20000: raise HTTPException(400, "Summary too large")
    r.summary["urgent"] = bool(r.summary.get("urgent")) or any(is_urgent(m.text) for m in r.messages if m.role == "patient")
    return {"reference": save(r)}

def save(r, status="New", created=None):
    ref = "SV-" + datetime.now().strftime("%y%m%d") + "-" + secrets.token_hex(2).upper()
    c = db()
    c.execute("insert into submissions(ref,name,age,gender,lang,status,urgent,summary,messages,created) values(?,?,?,?,?,?,?,?,?,?)",
              (ref, r.name, r.age, r.gender, r.lang, status, int(r.summary["urgent"]),
               json.dumps(r.summary, ensure_ascii=False), json.dumps([m.model_dump() for m in r.messages], ensure_ascii=False), created or now()))
    c.commit(); c.close(); return ref

def worker(authorization: str = Header(None)):
    if not authorization or not authorization.startswith("Bearer "): raise HTTPException(401, "Login required")
    c = db()
    r = c.execute("select w.id,w.name from sessions s join workers w on w.id=s.worker_id where token=? and expires>?", (authorization[7:], now())).fetchone()
    c.close()
    if not r: raise HTTPException(401, "Session expired. Please log in again.")
    return dict(r)

@app.post("/api/login")
def login(r: Login):
    c = db(); w = c.execute("select * from workers where email=?", (r.email.lower(),)).fetchone()
    if not w or not hmac.compare_digest(hpw(r.password, w["salt"]), w["pw_hash"]):
        c.close(); raise HTTPException(401, "Wrong email or password")
    tok = secrets.token_urlsafe(32)
    c.execute("insert into sessions values(?,?,?)", (tok, w["id"], (datetime.now(timezone.utc) + timedelta(hours=8)).isoformat(timespec="seconds")))
    c.commit(); c.close(); return {"token": tok, "name": w["name"]}

@app.get("/api/stats")
def stats(w=Depends(worker)):
    c = db(); q = lambda s: c.execute(s).fetchone()[0]
    d = {"total": q("select count(*) from submissions"), "new": q("select count(*) from submissions where status='New'"),
         "awaiting": q("select count(*) from submissions where status in ('New','Under Review')"),
         "urgent": q("select count(*) from submissions where urgent=1 and status!='Reviewed'")}
    c.close(); return d

def row(r):
    s = json.loads(r["summary"])
    return {"id": r["id"], "ref": r["ref"], "name": r["name"] or "Anonymous", "age": r["age"], "lang": r["lang"], "status": r["status"],
            "urgent": bool(r["urgent"]), "symptoms": ", ".join(s.get("main_symptoms") or []) or (s.get("original_complaint") or "")[:60],
            "duration": s.get("duration"), "created": r["created"]}

@app.get("/api/submissions")
def listing(q: str = "", status: str = "", w=Depends(worker)):
    c = db(); rows = c.execute("select * from submissions order by urgent desc, created desc").fetchall(); c.close()
    out = [row(r) for r in rows]
    if q: out = [o for o in out if q.lower() in json.dumps(o, ensure_ascii=False).lower()]
    if status: out = [o for o in out if o["status"] == status]
    return out

@app.get("/api/submissions/{sid}")
def detail(sid: int, w=Depends(worker)):
    c = db(); r = c.execute("select * from submissions where id=?", (sid,)).fetchone()
    if not r: c.close(); raise HTTPException(404, "Not found")
    notes = [dict(n) for n in c.execute("select n.text,n.created,w.name from notes n join workers w on w.id=n.worker_id where submission_id=? order by n.id", (sid,))]
    c.close()
    return {**row(r), "gender": r["gender"], "summary": json.loads(r["summary"]), "messages": json.loads(r["messages"]), "notes": notes}

@app.patch("/api/submissions/{sid}/status")
def set_status(sid: int, r: StatusReq, w=Depends(worker)):
    c = db(); c.execute("update submissions set status=? where id=?", (r.status, sid)); c.commit(); c.close(); return {"ok": True}

@app.post("/api/submissions/{sid}/notes")
def add_note(sid: int, r: NoteReq, w=Depends(worker)):
    c = db(); c.execute("insert into notes(submission_id,worker_id,text,created) values(?,?,?,?)", (sid, w["id"], r.text, now())); c.commit(); c.close(); return {"ok": True}

SEED = [("Lakshmi", 62, "F", "te", "Under Review", ["నాకు మూడు రోజులుగా తలనొప్పి మరియు తల తిరుగుడు ఉంది.", "", "మధ్యస్థం", "కొంచెం వాంతి", "లేదు", "లేదు"]),
 ("Ramesh", 58, "M", "hi", "New", ["मुझे दो दिन से बुखार और खांसी है।", "", "ज़्यादा", "बदन दर्द", "हाँ, बढ़ रहा है", "नहीं"]),
 ("Meenakshi", 70, "F", "ta", "New", ["எனக்கு நெஞ்சு வலி இருக்கிறது, மூச்சு விட சிரமம்.", "இன்று காலை முதல்", "அதிகம்", "வியர்வை", "ஆம்", "இல்லை"]),
 ("Suresh", 45, "M", "kn", "Reviewed", ["ನನಗೆ ಒಂದು ವಾರದಿಂದ ಹೊಟ್ಟೆ ನೋವು ಇದೆ.", "", "ಮಧ್ಯಮ", "ವಾಂತಿ", "ಇಲ್ಲ", "ಇಲ್ಲ"]),
 (None, 34, "F", "en", "Referred for Further Assessment", ["I have had a cough and fever for five days.", "", "moderate", "tiredness", "no, same", "I visited a pharmacy"])]

@app.on_event("startup")
def init():
    c = db()
    c.executescript("""create table if not exists workers(id integer primary key,email text unique,name text,pw_hash text,salt text);
    create table if not exists sessions(token text primary key,worker_id int,expires text);
    create table if not exists submissions(id integer primary key,ref text unique,name text,age int,gender text,lang text,status text,urgent int,summary text,messages text,created text);
    create table if not exists notes(id integer primary key,submission_id int,worker_id int,text text,created text);""")
    if not c.execute("select 1 from workers").fetchone():
        salt = secrets.token_hex(8)
        c.execute("insert into workers(email,name,pw_hash,salt) values(?,?,?,?)", (os.getenv("DEMO_EMAIL", "worker@swasthya.demo"), "Demo Health Worker", hpw(os.getenv("DEMO_PASSWORD", "Demo@1234"), salt), salt))
    seed = not c.execute("select 1 from submissions").fetchone()
    c.commit(); c.close()
    if seed:  # fictional demo patients
        for i, (n, a, g, l, st, ans) in enumerate(SEED):
            ms = [Msg(role="assistant", text=Q["greet"][l], key="greet"), Msg(role="patient", text=ans[0])]
            for k, t in zip(ORDER, ans[1:]):
                if k == "dur" and not t: continue
                ms += [Msg(role="assistant", text=Q[k][l], key=k), Msg(role="patient", text=t)]
            s = build_summary(ms); s["mode"] = "demo-sample (fictional)"
            save(SubmitReq(name=n, age=a, gender=g, lang=l, consent=True, messages=ms, summary=s), st, (datetime.now(timezone.utc) - timedelta(hours=i * 5)).isoformat(timespec="seconds"))

@app.get("/")
def index(): return FileResponse(os.path.join(os.path.dirname(__file__), "static", "index.html"))

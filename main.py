"""SwasthyaVaani backend: FastAPI + SQLite. Symptom intake only - never diagnoses."""
import os, json, re, sqlite3, secrets, hashlib, hmac
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Literal
import httpx
from fastapi import FastAPI, HTTPException, Depends, Header, Query
from fastapi.responses import Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

DB = os.getenv("DB_PATH", "swasthya.db")
KEY = os.getenv("ANTHROPIC_API_KEY")          # never sent to the frontend
MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")
Lang = Literal["te", "hi", "ta", "kn", "mr", "en"]
LNAME = {"te": "Telugu", "hi": "Hindi", "ta": "Tamil", "kn": "Kannada", "mr": "Marathi", "en": "English"}
ORDER = ["dur", "sev", "other", "worse", "med", "cond"]
LABEL = {"dur": "Duration", "sev": "Severity", "other": "Other symptoms", "worse": "Getting worse", "med": "Already seen a doctor / treated",
         "cond": "Long-term conditions", "reason": "Health concern", "where": "Body part affected", "chills": "Chills / shivering", "phlegm": "Phlegm with cough",
         "loose": "Loose motions / vomiting", "vision": "Blurred vision / light discomfort", "swell": "Swelling / difficulty moving", "rash": "Rash / itch location"}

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


MR = {"greet": "नमस्कार! स्वास्थ्यवाणीमध्ये आपले स्वागत आहे. आज तुम्हाला कसे वाटत आहे ते सांगा.", "dur": "ही लक्षणे कधीपासून सुरू झाली?",
 "sev": "त्रास किती आहे? कमी, मध्यम की जास्त?", "other": "आणखी काही लक्षणे आहेत का?", "worse": "ही लक्षणे वाढत आहेत का?",
 "med": "यासाठी तुम्ही आधी उपचार किंवा सल्ला घेतला आहे का?"}
for k, v in MR.items(): Q[k]["mr"] = v
Q.update({
 "where": {"en": "Which part of your body is troubling you?", "hi": "आपके शरीर के किस हिस्से में तकलीफ है?", "mr": "तुमच्या शरीराच्या कोणत्या भागात त्रास होत आहे?", "te": "మీ శరీరంలో ఏ భాగంలో ఇబ్బందిగా ఉంది?", "ta": "உடலின் எந்தப் பகுதியில் சிரமம் உள்ளது?", "kn": "ನಿಮ್ಮ ದೇಹದ ಯಾವ ಭಾಗದಲ್ಲಿ ತೊಂದರೆ ಇದೆ?"},
 "chills": {"en": "Do you have chills or shivering?", "hi": "क्या आपको ठंड लग रही है या कंपकंपी हो रही है?", "mr": "तुम्हाला थंडी वाजत आहे का?", "te": "మీకు చలి లేదా వణుకు ఉందా?", "ta": "குளிர் அல்லது நடுக்கம் இருக்கிறதா?", "kn": "ನಿಮಗೆ ಚಳಿ ಅಥವಾ ನಡುಕ ಇದೆಯೇ?"},
 "phlegm": {"en": "Are you coughing up phlegm?", "hi": "क्या खांसी के साथ बलगम आ रहा है?", "mr": "खोकल्यासोबत कफ पडत आहे का?", "te": "దగ్గుతో పాటు కఫం వస్తోందా?", "ta": "இருமலுடன் சளி வருகிறதா?", "kn": "ಕೆಮ್ಮಿನೊಂದಿಗೆ ಕಫ ಬರುತ್ತಿದೆಯೇ?"},
 "loose": {"en": "Do you have loose motions or vomiting?", "hi": "क्या आपको दस्त या उल्टी हो रही है?", "mr": "तुम्हाला जुलाब किंवा उलट्या होत आहेत का?", "te": "మీకు విరేచనాలు లేదా వాంతులు ఉన్నాయా?", "ta": "வயிற்றுப்போக்கு அல்லது வாந்தி இருக்கிறதா?", "kn": "ನಿಮಗೆ ಭೇದಿ ಅಥವಾ ವಾಂತಿ ಇದೆಯೇ?"},
 "vision": {"en": "Do you have blurred vision or discomfort with light?", "hi": "क्या धुंधला दिखता है या रोशनी से तकलीफ होती है?", "mr": "अंधुक दिसते का किंवा प्रकाशाचा त्रास होतो का?", "te": "చూపు మసకగా ఉందా లేదా వెలుతురుతో ఇబ్బందిగా ఉందా?", "ta": "பார்வை மங்கலாக உள்ளதா அல்லது வெளிச்சம் சிரமமாக உள்ளதா?", "kn": "ದೃಷ್ಟಿ ಮಂಜಾಗುತ್ತಿದೆಯೇ ಅಥವಾ ಬೆಳಕಿನಿಂದ ತೊಂದರೆಯೇ?"},
 "swell": {"en": "Is there any swelling, or trouble moving that area?", "hi": "क्या सूजन है या उस हिस्से को हिलाने में दिक्कत है?", "mr": "सूज आहे का किंवा तो भाग हलवण्यास त्रास होतो का?", "te": "వాపు ఉందా లేదా ఆ భాగాన్ని కదపడంలో ఇబ్బంది ఉందా?", "ta": "வீக்கம் உள்ளதா அல்லது அந்தப் பகுதியை அசைக்க சிரமமா?", "kn": "ಊತ ಇದೆಯೇ ಅಥವಾ ಆ ಭಾಗವನ್ನು ಅಲುಗಾಡಿಸಲು ತೊಂದರೆಯೇ?"},
 "rash": {"en": "Where on the body is the rash or itching?", "hi": "दाने या खुजली शरीर के किस हिस्से में है?", "mr": "पुरळ किंवा खाज शरीराच्या कोणत्या भागात आहे?", "te": "దద్దుర్లు లేదా దురద శరీరంలో ఎక్కడ ఉంది?", "ta": "தடிப்பு அல்லது அரிப்பு உடலில் எங்கே உள்ளது?", "kn": "ದದ್ದು ಅಥವಾ ತುರಿಕೆ ದೇಹದ ಎಲ್ಲಿ ಇದೆ?"},
 "cond": {"en": "Do you have any long-term condition, like diabetes or blood pressure?", "hi": "क्या आपको कोई पुरानी बीमारी है, जैसे शुगर या बीपी?", "mr": "तुम्हाला मधुमेह किंवा रक्तदाब यांसारखा जुना आजार आहे का?", "te": "మీకు షుగర్ లేదా బీపీ వంటి దీర్ఘకాలిక సమస్య ఏమైనా ఉందా?", "ta": "சர்க்கரை அல்லது ரத்த அழுத்தம் போன்ற நீண்டகால பிரச்சினை உள்ளதா?", "kn": "ನಿಮಗೆ ಸಕ್ಕರೆ ಅಥವಾ ಬಿಪಿಯಂತಹ ದೀರ್ಘಕಾಲದ ಸಮಸ್ಯೆ ಇದೆಯೇ?"}})
# Acknowledgements only restate the patient's own words (never diagnose).
ACK = {"a1s": {"en": "I'm sorry you are not well. I noted: “{x}”.", "hi": "आपकी तबीयत ठीक नहीं है, मुझे दुख है। मैंने नोट किया: “{x}”।", "mr": "तुमची तब्येत बरी नाही, मला वाईट वाटते. मी नोंदवले: “{x}”.", "te": "మీకు అనారోగ్యంగా ఉన్నందుకు బాధగా ఉంది. నేను నమోదు చేశాను: “{x}”.", "ta": "உங்களுக்கு உடல்நலம் சரியில்லை என்பதில் வருந்துகிறேன். நான் குறித்துக்கொண்டேன்: “{x}”.", "kn": "ನಿಮಗೆ ಹುಷಾರಿಲ್ಲ ಎಂದು ಬೇಸರವಾಗುತ್ತಿದೆ. ನಾನು ದಾಖಲಿಸಿದ್ದೇನೆ: “{x}”."},
 "a2": {"en": "Noted: “{x}”.", "hi": "नोट किया: “{x}”।", "mr": "नोंदवले: “{x}”.", "te": "నమోదు చేశాను: “{x}”.", "ta": "குறித்துக்கொண்டேன்: “{x}”.", "kn": "ದಾಖಲಿಸಿದ್ದೇನೆ: “{x}”."},
 "skip": {"en": "No problem, we can skip that.", "hi": "कोई बात नहीं, इसे छोड़ देते हैं।", "mr": "ठीक आहे, हे सोडून देऊ.", "te": "పర్వాలేదు, దీన్ని దాటవేద్దాం.", "ta": "பரவாயில்லை, இதைத் தவிர்க்கலாம்.", "kn": "ಪರವಾಗಿಲ್ಲ, ಇದನ್ನು ಬಿಟ್ಟುಬಿಡೋಣ."}}
KIND = {"reason": "text", "sev": "sev", "worse": "yn", "med": "yn", "chills": "yn", "phlegm": "yn", "loose": "yn", "vision": "yn", "swell": "yn"}
TOPICS = {"Fever": ["chills"], "Cough": ["phlegm"], "Stomach pain": ["loose"], "Vomiting": ["loose"], "Loose motions": ["loose"],
          "Headache": ["vision"], "Body/joint pain": ["swell"], "Skin problem": ["rash"]}
URG += ["छातीत दुखत", "श्वास घेण्यास", "बेशुद्ध"]
LEX["Body/joint pain"] = ["joint", "body pain", "back pain", "knee pain", "बदन दर्द", "जोड़", "कमर दर्द", "अंगदुखी", "सांधे", "पाठदुखी", "ఒళ్ళు నొప్పి", "కీళ్ల", "నడుము నొప్పి", "உடல் வலி", "மூட்டு", "முதுகு வலி", "ಮೈ ನೋವು", "ಕೀಲು", "ಬೆನ್ನು ನೋವು"]
LEX["Skin problem"] = ["rash", "itch", "खुजली", "दाने", "खाज", "पुरळ", "దద్దుర్", "దురద", "தடிப்பு", "அரிப்பு", "ದದ್ದು", "ತುರಿಕೆ"]
LEX["Loose motions"] = ["loose motion", "diarr", "दस्त", "जुलाब", "విరేచన", "வயிற்றுப்போக்கு", "ಭೇದಿ"]
for _t, _w in {"Headache": ["डोकेदुखी"], "Dizziness": ["चक्कर"], "Fever": ["ताप"], "Cough": ["खोकला"], "Stomach pain": ["पोटदुखी", "पोट दुखत"],
               "Vomiting": ["उलटी", "उलट्या"], "Chest pain": ["छातीत दुखत"], "Breathing difficulty": ["श्वास"]}.items(): LEX[_t] += _w

Q["reason"] = {"en": "Is there any health problem you would like to tell us about today?", "hi": "क्या आज आप किसी स्वास्थ्य समस्या के बारे में बताना चाहेंगे?", "mr": "आज तुम्हाला एखाद्या आरोग्य समस्येबद्दल सांगायचे आहे का?", "te": "ఈ రోజు మీరు చెప్పాలనుకునే ఏదైనా ఆరోగ్య సమస్య ఉందా?", "ta": "இன்று நீங்கள் சொல்ல விரும்பும் ஏதேனும் உடல்நலப் பிரச்சினை உள்ளதா?", "kn": "ಇಂದು ನೀವು ಹೇಳಲು ಬಯಸುವ ಯಾವುದಾದರೂ ಆರೋಗ್ಯ ಸಮಸ್ಯೆ ಇದೆಯೇ?"}
GOOD = re.compile(r"\b(good|fine|well|ok|okay|great)\b|ठीक|अच्छा|चांगले|बरे|బాగున్న|బాగా|நன்றாக|நல்ல|ಚೆನ್ನಾಗಿ", re.I)

FAREWELL = {"en": "Okay, take care, stay healthy, and have a great day ahead! 😊",
 "hi": "ठीक है, अपना ख्याल रखिए, स्वस्थ रहिए और आपका दिन शुभ हो! 😊",
 "mr": "ठीक आहे, काळजी घ्या, निरोगी राहा आणि तुमचा दिवस शुभ जावो! 😊",
 "te": "సరే, జాగ్రత్తగా ఉండండి, ఆరోగ్యంగా ఉండండి, మీ రోజు శుభంగా గడవాలి! 😊",
 "ta": "சரி, உடல்நலத்தைப் பார்த்துக்கொள்ளுங்கள், இனிய நாளாக அமையட்டும்! 😊",
 "kn": "ಸರಿ, ಜಾಗ್ರತೆಯಾಗಿರಿ, ಆರೋಗ್ಯವಾಗಿರಿ, ನಿಮ್ಮ ದಿನ ಶುಭವಾಗಿರಲಿ! 😊"}
# Patient says they have nothing to report (any of the 6 languages).
NEG = re.compile(r"nothing|no problem|no symptom|no issue|not any|healthy|all good|कुछ नहीं|तकलीफ नहीं|समस्या नहीं|काही नाही|त्रास नाही|"
                 r"ఏమీ లేదు|ఏం లేదు|సమస్య లేదు|ஒன்றும் இல்லை|ஒன்றுமில்லை|பிரச்சினை இல்லை|ஆரோக்கியமாக|ಏನೂ ಇಲ್ಲ|ತೊಂದರೆ ಇಲ್ಲ|ಆರೋಗ್ಯವಾಗಿ|स्वस्थ|निरोगी|ఆరోగ్యంగా", re.I)
BARE_NO = re.compile(r"\s*(no|nope|nah|नहीं|नाही|లేదు|இல்லை|ಇಲ್ಲ)[.!। ]*$", re.I)
def is_neg(text): return bool(NEG.search(text) or BARE_NO.match(text))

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
    phone: Optional[str] = Field(None, max_length=20)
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

def syms_of(msgs):
    pt = " ".join(m.text for m in msgs if m.role == "patient").lower()
    return [n for n, ws in LEX.items() if any(w in pt for w in ws)]

def build_summary(msgs: List[Msg]) -> dict:
    """Organise ONLY what the patient said. Nothing is inferred or invented."""
    ans, first, prev, asked = {}, None, None, []
    for m in msgs:
        if m.role == "assistant": prev = m; asked.append(m.key); continue
        k = prev.key if prev else None
        if k == "greet": first = m.text
        elif k in LABEL and not m.skipped and m.text.strip(): ans[k] = m.text.strip()
    pt = " ".join(m.text for m in msgs if m.role == "patient").lower()
    syms = syms_of(msgs)
    if "dur" not in ans and first and DUR.search(first): ans["dur"] = first
    details = [{"label": LABEL[k], "value": ans[k]} for k in LABEL if k in ans]
    narr = "Patient reports " + (", ".join(s.lower() for s in syms) if syms else "symptoms in their own words: \"" + (first or "") + "\"") + "."
    if details: narr += " " + "; ".join(f"{d['label']}: {d['value']}" for d in details) + "."
    narr += " All details are patient-reported and need review by a qualified healthcare professional."
    return {"main_symptoms": syms, "original_complaint": first, "details": details, "duration": ans.get("dur"),
            "severity": ans.get("sev"), "additional": ans.get("other"), "worsening": ans.get("worse"),
            "prior_care": ans.get("med"), "medical_history": ans.get("cond"),
            "missing": [LABEL[k] for k in asked if k in LABEL and k not in ans],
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

MAXQ = 7  # cap on follow-up questions in demo mode

def ack_for(msgs, lang):
    last = msgs[-1]
    if last.skipped or not last.text.strip(): return ACK["skip"][lang]
    x = last.text.strip(); x = x if len(x) <= 70 else x[:67] + "…"
    return ACK["a1s" if sum(m.role == "patient" for m in msgs) == 1 and syms_of(msgs) else "a2"][lang].replace("{x}", x)

@app.get("/api/config")
def config():  # public contact details, editable via env vars
    return {"phone": os.getenv("CONTACT_PHONE", "+91 00000 00000"), "email": os.getenv("CONTACT_EMAIL", "support@swasthyavaani.example")}

@app.post("/api/intake")
def intake(r: IntakeReq):
    urg = any(is_urgent(m.text) for m in r.messages if m.role == "patient")
    if not r.messages:
        return {"question": Q["greet"][r.lang], "key": "greet", "kind": "text", "done": False, "urgent": False, "mode": "ai" if KEY else "demo"}
    asked = [m.key for m in r.messages if m.role == "assistant" and m.key and m.key != "greet"]
    # Patient says they are well / have nothing to report -> stop asking symptom questions.
    last, lastkey = r.messages[-1], next((m.key for m in reversed(r.messages) if m.role == "assistant"), None)
    if (not syms_of(r.messages) and lastkey in ("greet", "reason", "where", "llm") and last.role == "patient" and not last.skipped
            and (is_neg(last.text) or (lastkey == "reason" and GOOD.search(last.text)))):
        return {"question": None, "done": False, "no_issue": True, "farewell": FAREWELL[r.lang], "urgent": urg, "mode": "ai" if KEY else "demo"}
    if KEY:
        try:
            if len(asked) >= 8: return {"question": None, "done": True, "urgent": urg, "mode": "ai"}
            t = llm(RULES + f"Reply in {LNAME[r.lang]}. Keep a natural, caring conversation that reacts to what the patient JUST said. "
                    "You may open with a very short warm phrase (for example 'I'm sorry to hear that'), but never repeat, quote or summarise the patient's words. "
                    "Then ask exactly ONE short, simple follow-up question that depends on their latest answer and their complaint, whatever the illness: "
                    "associated symptoms, what makes it better or worse, location, severity, medicines, allergies, long-term conditions. "
                    "Never repeat a question already asked. "
                    "If the patient says they feel fine, have no symptoms or no health problem, reply with ONLY the word NOISSUE. "
                    "If the patient asks you a question or the answer is unclear, politely say you can only collect symptom information, then ask the question again in simpler words. "
                    "If you have enough information, reply with ONLY the word DONE.", to_llm(r.messages), 250)
            if t.strip().upper().startswith("NOISSUE"): return {"question": None, "done": False, "no_issue": True, "farewell": FAREWELL[r.lang], "urgent": urg, "mode": "ai"}
            if t.strip().upper().startswith("DONE"): return {"question": None, "done": True, "urgent": urg, "mode": "ai"}
            return {"question": t, "key": "llm", "kind": "text", "done": False, "urgent": urg, "mode": "ai"}
        except Exception:
            pass  # silently fall back to rule-based mode
    syms = syms_of(r.messages)
    first = next((m.text for m in r.messages if m.role == "patient"), "")
    seq = []
    for sname in syms: seq += [k for k in TOPICS.get(sname, []) if k not in seq]
    seq = seq[:2] if syms else (["reason"] if GOOD.search(first) else ["where"])
    seq += [k for k in ORDER if not (k == "dur" and DUR.search(first))]
    k = next((k for k in seq if k not in asked), None) if len(asked) < MAXQ else None
    if not k: return {"question": None, "done": True, "urgent": urg, "mode": "demo"}
    return {"question": Q[k][r.lang], "key": k, "kind": KIND.get(k, "text"), "done": False, "urgent": urg, "mode": "demo"}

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
    c.execute("insert into submissions(ref,name,phone,age,gender,lang,status,urgent,summary,messages,created) values(?,?,?,?,?,?,?,?,?,?,?)",
              (ref, r.name, r.phone, r.age, r.gender, r.lang, status, int(r.summary["urgent"]),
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
    return {"id": r["id"], "ref": r["ref"], "name": r["name"] or "Anonymous", "phone": r["phone"], "age": r["age"], "lang": r["lang"], "status": r["status"],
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
    create table if not exists submissions(id integer primary key,ref text unique,name text,phone text,age int,gender text,lang text,status text,urgent int,summary text,messages text,created text);
    create table if not exists notes(id integer primary key,submission_id int,worker_id int,text text,created text);""")
    # migration for an already-existing swasthya.db that has no phone column
    if "phone" not in [col[1] for col in c.execute("pragma table_info(submissions)")]:
        c.execute("alter table submissions add column phone text")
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

@app.get("/api/tts")
def tts(lang: Lang, q: str = Query(..., min_length=1, max_length=200)):
    """Fallback voice for languages the device has no speech voice for (needs internet on the server)."""
    try:
        r = httpx.get("https://translate.google.com/translate_tts", params={"ie": "UTF-8", "client": "tw-ob", "tl": lang, "q": q},
                      headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        r.raise_for_status()
    except Exception:
        raise HTTPException(502, "Voice service unavailable")
    return Response(r.content, media_type="audio/mpeg")

app.mount("/static", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "static")), name="static")
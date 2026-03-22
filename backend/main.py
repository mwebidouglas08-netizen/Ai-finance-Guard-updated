from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from transformers import pipeline

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

classifier = pipeline("sentiment-analysis", model="distilbert-base-uncased-finetuned-sst-2-english")

class AnalysisRequest(BaseModel):
    text: str
    phone_number: str = ""

SCAM_KEYWORDS = ["send money", "urgent", "account blocked", "win", "lottery", "mpesa", "pin"]
SCAM_NUMBERS = ["0712345678", "0799999999", "0111111111"]

def get_risk_level(keyword_score, ai_score, is_scam_number):
    total_score = (keyword_score * 0.4) + (ai_score * 0.4) + (2 if is_scam_number else 0)

    if total_score >= 3 or is_scam_number:
        return "HIGH", "Immediate threat detected or blacklisted number."
    elif total_score >= 1.5:
        return "MEDIUM", "Suspicious patterns and urgent tone detected."
    return "LOW", "No significant scam indicators found."

@app.post("/analyze")
async def analyze(req: AnalysisRequest):
    text_lower = req.text.lower()

    found_keywords = [word for word in SCAM_KEYWORDS if word in text_lower]
    keyword_score = len(found_keywords)

    ai_result = classifier(req.text)[0]
    ai_score = 1.5 if ai_result['label'] == 'NEGATIVE' and ai_result['score'] > 0.8 else 0

    is_scam_number = req.phone_number in SCAM_NUMBERS

    risk, reason = get_risk_level(keyword_score, ai_score, is_scam_number)
    confidence = min(((keyword_score + (ai_score * 2)) / 10) * 100, 100)

    return {
        "risk": risk,
        "reason": reason,
        "keywords": found_keywords,
        "confidence": f"{confidence:.1f}%",
        "ai_analysis": ai_result['label'],
        "blacklisted_number": is_scam_number
    }

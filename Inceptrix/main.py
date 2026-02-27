from fastapi import FastAPI, HTTPException, File, UploadFile, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from supabase import create_client, Client
import os
import json
import shutil
from dotenv import load_dotenv
import google.generativeai as genai
import random
import uuid

# Import the new AI Vision Utility from the Inceptrix backend
from utils.ai_vision import encode_image, analyze_image_with_query

load_dotenv()

app = FastAPI(title="HealthReach AI Orchestration API")

# Setup a local static directory to store and serve user uploaded images
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")


# Global fallback DB for Hackathon MVP if Supabase user relations fail
mock_cases_db = []

# Mock Users for MVP Authentication Demo
MOCK_USERS = {
    # PATIENT ACCOUNTS
    "P-101": {"password": "password123", "role": "patient", "name": "Aarav Patel"},
    "P-102": {"password": "password123", "role": "patient", "name": "Meera Joshi"},
    # SPECIALIST ACCOUNTS
    "D-404": {"password": "doctor123", "role": "doctor", "name": "Dr. Siddhartha"},
    "D-405": {"password": "doctor123", "role": "doctor", "name": "Dr. Emily Chen"}
}

class LoginRequest(BaseModel):
    auth_id: str
    password: str
    role: str

class StatusUpdate(BaseModel):
    status: str
    notes: str = None

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 1. Setup Connections
SUPABASE_URL = os.getenv("SUPABASE_URL", "https://mfhxngqeyizznvlotlcw.supabase.co")
# Fallback to the hardcoded test key if not in .env for hackathon ease
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im1maHhuZ3FleWl6em52bG90bGN3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzE4MzQwOTQsImV4cCI6MjA4NzQxMDA5NH0.eSi2Z8bkFx1iHoHdM0mD_evqu3nTqajuJPEnggEKK44")
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

# 2. NLP Symptom Extractor (Spec Section 3.1)
class NLPExtractor:
    def extract(self, text: str, language: str) -> dict:
        if not GEMINI_API_KEY:
            print("Warning: GEMINI_API_KEY not set. Using fallback mock extraction.")
            return {"fever": "fever" in text.lower(), "cough_duration": 15 if "week" in text.lower() else 0}
            
        prompt = f"""
        Extract symptoms from the following patient text in language '{language}'.
        Return ONLY a raw JSON dictionary without Markdown formatting or code blocks.
        The JSON should have:
        - "fever": boolean (if they have fever)
        - "cough_duration": integer (days they had a cough, 0 if none)
        - "other_symptoms": string describing anything else

        Text: "{text}"
        """
        try:
            model = genai.GenerativeModel("gemini-2.5-flash")
            response = model.generate_content(prompt)
            # Clean up the output in case the LLM returned markdown blocks anyway
            raw_text = response.text.replace('```json', '').replace('```', '').strip()
            return json.loads(raw_text)
        except Exception as e:
            print(f"Failed NLP extraction: {e}")
            return {"fever": "fever" in text.lower(), "cough_duration": 15 if "week" in text.lower() else 0}

nlp_extractor = NLPExtractor()

# 3. The AI Triage Engine (Logic from Spec Section 3.1)
class TriageEngine:
    def classify_severity(self, symptoms: dict):
        # Your Spec: Emergency (<5 min), Urgent (<2 hours), Routine (Next-day)
        # Hackathon Logic: If cough > 14 days or high fever, it's URGENT (TB risk)
        score = 0
        if symptoms.get("fever"): score += 5
        if symptoms.get("cough_duration", 0) > 14: score += 4
        
        if score >= 8:
            return "urgent", score, "SPECIALIST_CONSULTATION"
        elif score >= 4:
            return "routine", score, "AUTONOMOUS_AI_DIAGNOSIS"
        return "routine", score, "SELF_CARE"

triage_engine = TriageEngine()

# 5. API Endpoints

@app.post("/api/v1/auth/login")
async def login(req: LoginRequest):
    user = MOCK_USERS.get(req.auth_id)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid identity ID.")
        
    if user["password"] != req.password:
        raise HTTPException(status_code=401, detail="Invalid security key.")
        
    if user["role"] != req.role:
        raise HTTPException(status_code=403, detail="Identity exists but is registered under a different role.")
        
    return {
        "message": "Authentication successful",
        "token": f"mock-jwt-token-{req.auth_id}", # Return mock token for MVP
        "user_details": {
            "name": user["name"],
            "role": user["role"],
            "id": req.auth_id
        }
    }

@app.post("/api/v1/cases")
async def create_case(
    patient_id: str = Form(...), 
    symptom_text: str = Form(...), 
    language: str = Form("hi"),
    image: UploadFile = File(None)
):
    # 1. Extract symptoms naturally using LLM
    extracted_symptoms = nlp_extractor.extract(symptom_text, language)
    
    # 2. Score via Triage protocol
    severity, score, action = triage_engine.classify_severity(extracted_symptoms)
    
    # 3. Handle Optional Image Upload & AI Analysis
    image_url = None
    ai_analysis_result = None
    
    if image and image.filename:
        # Generate random unique filename
        file_ext = os.path.splitext(image.filename)[1]
        unique_filename = f"{uuid.uuid4()}{file_ext}"
        filepath = os.path.join(UPLOAD_DIR, unique_filename)
        
        # Save locally
        with open(filepath, "wb") as buffer:
            shutil.copyfileobj(image.file, buffer)
            
        # Accessible URL path
        image_url = f"/uploads/{unique_filename}"
        
        # Generate AI Vision Analysis using the prompt from AI_BOT/app.py
        system_prompt = """You have to act as a professional doctor, I know you are not but this is for learning purposes.
            What's in this image? Do you find anything wrong with it medically?
            If you make a differential, suggest some remedies for them. Do not add any numbers or special characters in 
            your response. Your response should be in one long paragraph. Also, always answer as if you are answering a real person.
            Do not say 'In the image I see' but say 'With what I see, I think you have ....'
            Do not respond as an AI model in markdown. Your answer should mimic that of an actual doctor, not an AI bot.
            Keep your answer concise (max 2 sentences). No preamble, start your answer right away please."""
            
        encoded_img = encode_image(filepath)
        query = f"The patient reported these symptoms: {symptom_text}. Examine this image and give me your thoughts."
        ai_analysis_result = analyze_image_with_query(query, encoded_img, system_prompt=system_prompt)

    
    # 4. Save to Supabase (and add the new fields to our insert statement)
    try:
        db_payload = {
            "patient_id": patient_id,
            "symptoms": extracted_symptoms,
            "triage_severity": severity,
            "triage_score": float(score),
            "status": "pending"
        }
        # In a real db these columns must exist, added optionally for hackathon safety
        if image_url: db_payload["image_url"] = image_url
        if ai_analysis_result: db_payload["ai_analysis"] = ai_analysis_result

        data = supabase.table("cases").insert(db_payload).execute()
        
        return {
            "case_id": data.data[0]['id'],
            "extracted_symptoms": extracted_symptoms,
            "triage_result": {"severity": severity, "action": action},
            "estimated_wait_time": 120 if severity == "urgent" else 1440,
            "image_url": image_url,
            "ai_analysis": ai_analysis_result
        }
    except Exception as e:
        error_msg = str(e)
        # Fallback for Hackathon MVP: Any DB error (foreign key, invalid UUID, etc) 
        # stores it in the local memory DB instead so the flow doesn't break.
        print(f"Warning: Supabase insert failed: {error_msg}. Returning mock success response.")
        case_id = str(uuid.uuid4())
        mock_case = {
            "id": case_id,
            "patient_id": patient_id,
            "symptoms": extracted_symptoms,
            "triage_severity": severity,
            "triage_score": float(score),
            "status": "pending",
            "is_mock": True,
            "image_url": image_url,
            "ai_analysis": ai_analysis_result
        }
        mock_cases_db.append(mock_case)
        
        return {
            "case_id": case_id,
            "extracted_symptoms": extracted_symptoms,
            "triage_result": {"severity": severity, "action": action},
            "estimated_wait_time": 120 if severity == "urgent" else 1440,
            "image_url": image_url,
            "ai_analysis": ai_analysis_result,
            "note": "Mocked response due to database error."
        }

@app.get("/api/v1/match/{case_id}")
async def match_specialist(case_id: str, required_specialty: str = "General Physician", patient_language: str = "hi"):
    # Fetch available specialists from Supabase
    specs = supabase.table("specialists").select("*").eq("is_available", True).execute()
    
    if not specs.data:
        return {"message": "No specialists available. Added to queue."}
    
    # Implementing the Orchestration Match Logic:
    # Score = (0.4 * Specialty) + (0.3 * Language) + (0.2 * Distance) + (0.1 * Availability)
    
    scored_specialists = []
    for doc in specs.data:
        # Mocking missing DB fields (Distance, Language) for Hackathon MVP Demonstration
        docs_specialty = doc.get("specialty", "")
        
        score_specialty = 1.0 if docs_specialty.lower() == required_specialty.lower() else 0.5
        score_language = random.choice([0.0, 0.5, 1.0])  # Mock language overlap
        score_distance = random.uniform(0.1, 1.0)        # Mock proximity (1.0 = very close)
        
        # Availability depends on current load (inverse relationship)
        load = doc.get("current_load", 0)
        score_availability = max(0.0, 1.0 - (load * 0.1))
        
        final_score = (0.4 * score_specialty) + (0.3 * score_language) + (0.2 * score_distance) + (0.1 * score_availability)
        
        scored_specialists.append({
            "specialist": doc,
            "match_score": round(final_score, 2),
            "breakdown": {
                "specialty": score_specialty,
                "language": score_language,
                "distance": round(score_distance, 2),
                "availability": score_availability
            }
        })
        
    # Sort descending by match score
    scored_specialists.sort(key=lambda x: x["match_score"], reverse=True)
    best_match = scored_specialists[0]
    
    # Update case in DB
    try:
        supabase.table("cases").update({"status": "assigned"}).eq("id", case_id).execute()
    except Exception as e:
        print(f"Failed to update case status (probably mock case_id): {e}")
    
    return {
        "message": "Specialist successfully matched",
        "best_match": best_match,
        "all_ranked_candidates": scored_specialists
    }

@app.get("/api/v1/specialist/cases")
async def get_specialist_cases():
    try:
        # Hackathon MVP: Fetch recent cases, order by highest triage severity
        cases_response = supabase.table("cases").select("*").in_("status", ["pending", "assigned", "reviewing"]).order("triage_score", desc=True).limit(20).execute()
        db_cases = cases_response.data if cases_response.data else []
        
        # Combine real DB cases with our in-memory mock cases (filtering out resolved/dismissed)
        active_mocks = [c for c in mock_cases_db if c.get("status") in ["pending", "assigned", "reviewing"]]
        all_cases = db_cases + active_mocks
        all_cases.sort(key=lambda x: x.get("triage_score", 0), reverse=True)
        
        # Ensure image_url and ai_analysis are properly exposed
        for case in all_cases:
            case.setdefault("image_url", None)
            case.setdefault("ai_analysis", None)
            
        return {"cases": all_cases[:20]}
    except Exception as e:
        print(f"Error fetching cases from Supabase: {e}")
        # Fallback entirely to mock db if Supabase connection fails
        active_mocks = [c for c in mock_cases_db if c.get("status") in ["pending", "assigned", "reviewing"]]
        all_cases = list(active_mocks)
        all_cases.sort(key=lambda x: x.get("triage_score", 0), reverse=True)
        
        for case in all_cases:
            case.setdefault("image_url", None)
            case.setdefault("ai_analysis", None)
            
        return {"cases": all_cases[:20]}

@app.get("/api/v1/cases/{case_id}")
async def get_case(case_id: str):
    # 1. Check Mock DB First
    for c in mock_cases_db:
        if c["id"] == case_id:
            c.setdefault("image_url", None)
            c.setdefault("ai_analysis", None)
            return {"case": c}
            
    # 2. Check Supabase
    try:
        res = supabase.table("cases").select("*").eq("id", case_id).execute()
        if res.data:
            case_data = res.data[0]
            case_data.setdefault("image_url", None)
            case_data.setdefault("ai_analysis", None)
            return {"case": case_data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
        
    raise HTTPException(status_code=404, detail="Case not found")

@app.put("/api/v1/cases/{case_id}/status")
async def update_case_status(case_id: str, req: StatusUpdate):
    valid_statuses = ["pending", "assigned", "reviewing", "resolved"]
    if req.status not in valid_statuses:
        raise HTTPException(status_code=400, detail="Invalid status")
        
    # 1. Check Mock DB First
    for idx, c in enumerate(mock_cases_db):
        if c["id"] == case_id:
            mock_cases_db[idx]["status"] = req.status
            if req.notes: mock_cases_db[idx]["doctor_notes"] = req.notes
            return {"message": f"Mock case status updated to {req.status}"}
            
    # 2. Check Supabase
    try:
        update_data = {"status": req.status}
        if req.notes: update_data["doctor_notes"] = req.notes
        res = supabase.table("cases").update(update_data).eq("id", case_id).execute()
        if res.data:
            return {"message": f"Supabase case status updated to {req.status}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
        
    raise HTTPException(status_code=404, detail="Case not found")

@app.delete("/api/v1/cases/{case_id}")
async def dismiss_case(case_id: str):
    # 1. Check Mock DB First
    for idx, c in enumerate(mock_cases_db):
        if c["id"] == case_id:
            mock_cases_db[idx]["status"] = "dismissed" # Soft delete
            return {"message": "Mock case dismissed"}
            
    # 2. Check Supabase
    try:
        res = supabase.table("cases").update({"status": "dismissed"}).eq("id", case_id).execute() # Soft delete
        if res.data:
            return {"message": "Supabase case dismissed"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
        
    raise HTTPException(status_code=404, detail="Case not found")
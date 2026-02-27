import requests
import json
import time

BASE_URL = "http://127.0.0.1:8000/api/v1"

def run_demonstration():
    print("="*50)
    print("🏥 HEALTHREACH API DEMONSTRATION")
    print("="*50)
    
    # Test cases representing different triage severities
    test_cases = [
        {
            "name": "Case 1: Routine Visit",
            "patient_id": "2a7cf73a-0e9e-4363-8a9d-5ac51ebdcae1",
            "symptom_text": "I have had a mild headache since yesterday.",
            "language": "en"
        },
        {
            "name": "Case 2: Urgent TB Suspect",
            "patient_id": "2a7cf73a-0e9e-4363-8a9d-5ac51ebdcae1",
            "symptom_text": "mujhe 3 hafte (weeks) se lagatar khasi aa rahi hai aur bahut tez bukhar hai", 
            "language": "hi" # Hindi
        }
    ]
    
    for case in test_cases:
        print(f"\n▶️ Running {case['name']}")
        print(f"   Patient Language: {case['language']}")
        print(f"   Raw Text Given: '{case['symptom_text']}'")
        print("   Processing through Gemini AI...")
        
        # 1. Hit the Create Case (Triage) Endpoint
        try:
            response = requests.post(f"{BASE_URL}/cases", params={
                "patient_id": case["patient_id"],
                "symptom_text": case["symptom_text"],
                "language": case["language"]
            })
            
            data = response.json()
            if response.status_code != 200:
                print(f"   ❌ Error: {data}")
                continue
                
            print(f"   ✅ NLP Extracted Symptoms: \n{json.dumps(data.get('extracted_symptoms'), indent=4)}")
            print(f"   🚨 Triage Result: Severity [{data['triage_result']['severity'].upper()}], Action needed: {data['triage_result']['action']}")
            
            case_id = data.get("case_id")
            
            print("   ⏳ Finding best matching specialist...")
            time.sleep(1)
            
            # 2. Hit the Specialist Match Endpoint
            match_response = requests.get(f"{BASE_URL}/match/{case_id}")
            match_data = match_response.json()
            
            if "best_match" in match_data:
                doctor = match_data['best_match']['specialist']
                score = match_data['best_match']['match_score']
                print(f"   👨‍⚕️ Matched with: {doctor['specialty']} (Match Score: {score} / 1.0)")
            else:
                print(f"   ⚠️ {match_data.get('message', 'No doctors available in DB')}")
                
        except Exception as e:
            print(f"   ❌ Connection failed. Ensure the server is running on {BASE_URL}. Error: {e}")
        
    print("\n" + "="*50)
    print("✅ DEMONSTRATION COMPLETE")
    print("="*50)

if __name__ == "__main__":
    run_demonstration()

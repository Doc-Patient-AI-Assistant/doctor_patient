import json
import google.generativeai as genai
from dotenv import load_dotenv
import os

# ===============================
# LOAD ENV
# ===============================
load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

model = genai.GenerativeModel("gemini-2.5-flash")

# ===============================
# GEMINI SUMMARY
# ===============================
def generate_summary(transcript_json: dict) -> dict:
    utterances = transcript_json.get("utterances", [])

    # ---- LIMIT CONTEXT SIZE ----
    convo = []
    chars = 0
    for u in utterances:
        line = f"{u['speaker']}: {u['text']}\n"
        chars += len(line)
        if chars > 3500:
            break
        convo.append(line)

    conversation = "".join(convo)

    prompt = f"""
You are a medical summarization system.

Return ONLY valid JSON.
No markdown, no explanations, no extra text.

Required JSON format:
{{
  "doctor_summary": string,
  "symptoms": string[],
  "patient_history": string[],
  "risk_factors": string[],
  "prescription": string[],
  "advice": string[],
  "recommended_action": string
}}

Rules:
- "prescription" MUST include only medicine names or treatments
- "advice" MUST include lifestyle or precautionary guidance
- If a field is not mentioned, return empty array or empty string

Conversation:
{conversation}
"""

    response = model.generate_content(prompt)

    try:
        data = json.loads(response.text)
    except Exception:
        data = {}

    return {
        "doctor_summary": data.get("doctor_summary", ""),
        "symptoms": data.get("symptoms", []),
        "patient_history": data.get("patient_history", []),
        "risk_factors": data.get("risk_factors", []),
        "prescription": data.get("prescription", []),
        "advice": data.get("advice", []),
        "recommended_action": data.get("recommended_action", "")
    }

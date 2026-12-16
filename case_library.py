
import json
from pathlib import Path

from fastapi import APIRouter, HTTPException

router = APIRouter()

CASE_BANK_PATH = Path(__file__).parent / "case_bank.json"


def load_case_bank():
    try:
        with open(CASE_BANK_PATH, "r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data.get("cases"), list):
            raise ValueError("Invalid case bank structure")

        return data["cases"]

    except (OSError, json.JSONDecodeError, ValueError):
        raise HTTPException(
            status_code=500,
            detail="Unable to load case library"
        )


def find_case(case_id: str):
    for case in load_case_bank():
        if case.get("id") == case_id:
            return case

    raise HTTPException(status_code=404, detail="Case not found")


@router.get("/api/cases")
def list_cases(specialty: str = None, difficulty: str = None):
    cases = load_case_bank()
    results = []

    for case in cases:
        if specialty and case.get("specialty", "").lower() != specialty.lower():
            continue

        if difficulty and case.get("difficulty", "").lower() != difficulty.lower():
            continue

        results.append({
            "id": case.get("id"),
            "title": case.get("title"),
            "specialty": case.get("specialty"),
            "subspecialty": case.get("subspecialty"),
            "difficulty": case.get("difficulty"),
            "setting": case.get("setting"),
            "language": case.get("language", []),
            "status": case.get("status"),
            "review_status": case.get("review_status")
        })

    return {"total": len(results), "cases": results}


@router.get("/api/cases/{case_id}")
def get_case(case_id: str):
    case = find_case(case_id)

    return {
        "id": case.get("id"),
        "title": case.get("title"),
        "specialty": case.get("specialty"),
        "subspecialty": case.get("subspecialty"),
        "difficulty": case.get("difficulty"),
        "setting": case.get("setting"),
        "age": case.get("age"),
        "sex": case.get("sex"),
        "chief_complaint": case.get("chief_complaint"),
        "initial_presentation": case.get("initial_presentation"),
        "vitals": case.get("vitals"),
        "status": case.get("status"),
        "review_status": case.get("review_status")
    }


@router.get("/api/cases/{case_id}/history/{topic}")
def get_history(case_id: str, topic: str):
    case = find_case(case_id)
    history = case.get("history", {})

    if topic not in history:
        raise HTTPException(status_code=404, detail="History topic unavailable")

    return {
        "case_id": case_id,
        "topic": topic,
        "answer": history[topic]
    }


@router.get("/api/cases/{case_id}/examination/{system}")
def get_examination(case_id: str, system: str):
    case = find_case(case_id)
    examination = case.get("examination", {})

    if system not in examination:
        raise HTTPException(status_code=404, detail="Examination unavailable")

    return {
        "case_id": case_id,
        "system": system,
        "finding": examination[system]
    }


@router.get("/api/cases/{case_id}/investigation/{test_name}")
def get_investigation(case_id: str, test_name: str):
    case = find_case(case_id)
    investigations = case.get("investigations", {})

    if test_name not in investigations:
        raise HTTPException(status_code=404, detail="Investigation unavailable")

    return {
        "case_id": case_id,
        "test": test_name,
        "result": investigations[test_name]
    }

from pydantic import BaseModel


class PatientChatRequest(BaseModel):
    message: str


@router.post("/api/cases/{case_id}/chat")
def chat_with_patient(case_id: str, request: PatientChatRequest):
    case = find_case(case_id)
    question = request.message.strip().lower()

    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    history = case.get("history", {})

    question_map = {
        "onset": [
            "when", "start", "began", "onset", "چه زمانی",
            "کی شروع", "از کی", "شروع شد"
        ],
        "character": [
            "character", "describe the pain", "what does it feel",
            "نوع درد", "درد چطوره", "درد چگونه"
        ],
        "radiation": [
            "radiat", "spread", "where does it go",
            "انتشار", "به کجا", "پخش میشه"
        ],
        "associated_symptoms": [
            "associated", "other symptoms", "anything else",
            "symptom", "علائم همراه", "علامت دیگه",
            "چه علائمی", "همراه درد"
        ],
        "risk_factors": [
            "risk factor", "smok", "hypertension",
            "سابقه فشار", "سیگار", "عوامل خطر"
        ],
        "medications": [
            "medication", "medicine", "drug", "taking",
            "دارو", "دارویی", "مصرف میکنی"
        ],
        "medical_history": [
            "medical history", "past illness", "disease",
            "سابقه بیماری", "بیماری قبلی"
        ],
        "possible_trigger": [
            "trigger", "missed", "insulin",
            "علت شروع", "انسولین", "دوز دارو"
        ]
    }

    for field, keywords in question_map.items():
        if any(keyword in question for keyword in keywords):
            if field in history:
                answer = history[field]
                if isinstance(answer, list):
                    answer = ", ".join(str(item) for item in answer)

                return {
                    "case_id": case_id,
                    "patient_response": answer,
                    "matched_topic": field
                }

    return {
        "case_id": case_id,
        "patient_response": (
            "I don't have a clear answer to that question. "
            "Could you ask me in another way?"
        ),
        "matched_topic": None
    }

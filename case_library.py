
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
    
from pydantic import BaseModel, Field
import re
import unicodedata


class PatientChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)


# Normalize Persian and English text
def normalize_question(text: str) -> str:
    text = text.lower()
    text = text.replace("ي", "ی").replace("ك", "ک")
    text = text.replace("ۀ", "ه").replace("ة", "ه")
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


# One shared concept dictionary for all cases
QUESTION_CONCEPTS = {
    "onset": [
        "when", "start", "started", "begin", "began",
        "how long", "duration", "since when",
        "چه زمانی", "کی شروع", "از کی", "چند وقته",
        "از چه مدت", "شروع شد", "از چه زمانی"
    ],
    "character": [
        "character", "describe the pain", "feel like",
        "type of pain", "sharp", "crushing", "burning",
        "درد چطوره", "درد چگونه", "جنس درد", "نوع درد",
        "دردت چه شکلی", "درد چه حسی"
    ],
    "radiation": [
        "radiate", "radiation", "spread", "move to",
        "where does it go", "where does it spread",
        "انتشار", "به کجا میزنه", "به کجا میره",
        "پخش میشه", "درد به کجا"
    ],
    "associated_symptoms": [
        "associated symptoms", "other symptoms",
        "anything else", "feel anything else",
        "nausea", "vomiting", "sweating", "dizziness",
        "علائم همراه", "علامت دیگه", "چه علائمی",
        "حالت تهوع", "استفراغ", "تعریق", "سرگیجه",
        "علامت دیگری", "غیر از این"
    ],
    "risk_factors": [
        "risk factor", "smoke", "smoking", "cigarette",
        "hypertension", "high blood pressure",
        "diabetes", "cholesterol",
        "عوامل خطر", "سیگار", "سیگار میکشی",
        "فشار خون", "دیابت", "چربی خون"
    ],
    "medications": [
        "medication", "medicine", "drug", "taking",
        "prescription", "tablets", "pills",
        "دارو", "دارویی", "دارو مصرف",
        "چه قرصی", "داروهات", "داروهایی"
    ],
    "medical_history": [
        "medical history", "past medical history",
        "previous illness", "chronic disease",
        "any disease", "medical condition",
        "سابقه بیماری", "بیماری قبلی",
        "بیماری زمینه ای", "بیماری مزمن",
        "قبلا بیمار", "سابقه پزشکی"
    ],
    "possible_trigger": [
        "trigger", "cause", "missed insulin",
        "missed dose", "forgot insulin",
        "what happened before",
        "علت شروع", "عامل شروع", "انسولین",
        "دوز دارو", "دارو را فراموش",
        "قبل از شروع چه اتفاقی"
    ]
}


def match_question_topics(question: str):
    normalized = normalize_question(question)
    matches = []

    for topic, aliases in QUESTION_CONCEPTS.items():
        score = 0

        for alias in aliases:
            normalized_alias = normalize_question(alias)

            if normalized_alias and normalized_alias in normalized:
                score += 1

        if score > 0:
            matches.append((topic, score))

    matches.sort(key=lambda item: item[1], reverse=True)
    return [topic for topic, score in matches]


def format_patient_answer(value, language):
    if isinstance(value, list):
        value = ", ".join(str(item) for item in value)

    answer = str(value)

    if language == "fa":
        return "تا جایی که یادم می‌آید: " + answer

    return answer


@router.post("/api/cases/{case_id}/chat")
def chat_with_patient(case_id: str, request: PatientChatRequest):
    case = find_case(case_id)

    question = request.message.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )

    topics = match_question_topics(question)
    history = case.get("history", {})

    # Answer only from facts actually present in the case
    answers = []

    for topic in topics:
        if topic in history:
            answers.append({
                "topic": topic,
                "answer": history[topic]
            })

    if not answers:
        return {
            "case_id": case_id,
            "patient_response": (
                "I'm not sure. I don't remember that clearly."
                if not any("\u0600" <= char <= "\u06FF" for char in question)
                else "مطمئن نیستم؛ اطلاعات دقیقی درباره این موضوع به خاطر ندارم."
            ),
            "matched_topics": [],
            "answer_available": False
        }

    is_persian = any(
        "\u0600" <= char <= "\u06FF"
        for char in question
    )

    responses = []

    for item in answers:
        responses.append(
            format_patient_answer(
                item["answer"],
                "fa" if is_persian else "en"
            )
        )

    return {
        "case_id": case_id,
        "patient_response": "؛ ".join(responses),
        "matched_topics": [item["topic"] for item in answers],
        "answer_available": True
    }



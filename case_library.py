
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


@router.get("/api/cases")
def list_cases(
    specialty: str = None,
    difficulty: str = None
):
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

    return {
        "total": len(results),
        "cases": results
    }


@router.get("/api/cases/{case_id}")
def get_case(case_id: str):
    cases = load_case_bank()

    for case in cases:
        if case.get("id") == case_id:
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

    raise HTTPException(
        status_code=404,
        detail="Case not found"
    )

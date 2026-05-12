from app.utils.errors import AppError


def validate_member_payload(payload):
    name = (payload.get("name") or "").strip()
    age = payload.get("age")
    gender = (payload.get("gender") or "").strip()
    relation = (payload.get("relation") or "").strip()
    medical_notes = (payload.get("medicalNotes") or "").strip()

    if not name:
        raise AppError("Name is required.", 400)

    normalized_age = _normalize_age(age)

    return {
        "name": name,
        "age": normalized_age,
        "gender": gender or None,
        "relation": relation or None,
        "medical_notes": medical_notes or None,
    }


def _normalize_age(age):
    if age in (None, ""):
        return None

    if isinstance(age, str):
        age = age.strip()

    try:
        normalized_age = int(age)
    except (TypeError, ValueError) as exc:
        raise AppError("Age must be numeric.", 400) from exc

    if normalized_age < 0:
        raise AppError("Age must be a positive number.", 400)

    return normalized_age

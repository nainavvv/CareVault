import re


EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def validate_registration_payload(payload):
    full_name = (payload.get("fullName") or "").strip()
    email = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or ""

    if len(full_name) < 2:
        raise ValueError("Full name must be at least 2 characters long.")
    if not EMAIL_PATTERN.match(email):
        raise ValueError("A valid email address is required.")
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")

    return {
        "full_name": full_name,
        "email": email,
        "password": password,
    }


def validate_login_payload(payload):
    email = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or ""

    if not EMAIL_PATTERN.match(email):
        raise ValueError("A valid email address is required.")
    if not password:
        raise ValueError("Password is required.")

    return {
        "email": email,
        "password": password,
    }

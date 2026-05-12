from functools import wraps

from flask import request

from app.services.auth_service import AuthService
from app.utils.response import error_response


def login_required(handler):
    @wraps(handler)
    def wrapper(*args, **kwargs):
        token = _extract_token(request.headers.get("Authorization", ""))
        if not token:
            return error_response("Authorization token is required.", 401)

        auth_service = AuthService()

        try:
            current_user = auth_service.get_current_user(token)
        except ValueError as exc:
            return error_response(str(exc), 401)

        return handler(current_user=current_user, *args, **kwargs)

    return wrapper


def _extract_token(authorization_header):
    if not authorization_header.startswith("Bearer "):
        return None
    return authorization_header.split(" ", 1)[1].strip()

from flask import Blueprint, request

from app.middleware.auth_guard import login_required
from app.services.auth_service import AuthService
from app.utils.errors import AppError
from app.utils.response import error_response, success_response


auth_blueprint = Blueprint("auth", __name__)
auth_service = AuthService()


@auth_blueprint.post("/register")
def register():
    payload = request.get_json(silent=True) or {}

    try:
        user = auth_service.register(payload)
        return success_response("User registered successfully.", user, 201)
    except AppError as exc:
        return error_response(exc.message, exc.status_code)
    except ValueError as exc:
        return error_response(str(exc), 400)


@auth_blueprint.post("/login")
def login():
    payload = request.get_json(silent=True) or {}

    try:
        session = auth_service.login(payload)
        return success_response("Login successful.", session)
    except AppError as exc:
        return error_response(exc.message, exc.status_code)
    except ValueError as exc:
        return error_response(str(exc), 400)


@auth_blueprint.get("/me")
@login_required
def get_current_user(current_user):
    return success_response("User loaded successfully.", current_user)

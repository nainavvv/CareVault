from flask import Blueprint, request

from app.middleware.auth_guard import login_required
from app.services.family_member_service import FamilyMemberService
from app.utils.errors import AppError
from app.utils.response import error_response, success_response


member_blueprint = Blueprint("members", __name__)
member_service = FamilyMemberService()


@member_blueprint.post("")
@login_required
def create_member(current_user):
    payload = request.get_json(silent=True) or {}

    try:
        member = member_service.create_member(current_user["id"], payload)
        return success_response("Family member added successfully.", member, 201)
    except AppError as exc:
        return error_response(exc.message, exc.status_code)


@member_blueprint.get("")
@login_required
def get_members(current_user):
    members = member_service.list_members(current_user["id"])
    return success_response("Family members loaded successfully.", members)


@member_blueprint.get("/<int:member_id>/records")
@login_required
def get_member_records(member_id, current_user):
    try:
        records = member_service.get_member_records(member_id, current_user["id"])
        return success_response("Family member records loaded successfully.", records)
    except AppError as exc:
        return error_response(exc.message, exc.status_code)


@member_blueprint.get("/<int:member_id>/export")
@login_required
def export_member_records(member_id, current_user):
    try:
        return member_service.export_member_records(member_id, current_user["id"])
    except AppError as exc:
        return error_response(exc.message, exc.status_code)


@member_blueprint.get("/<int:member_id>/reminders")
@login_required
def get_member_reminders(member_id, current_user):
    try:
        reminders = member_service.get_member_reminders(member_id, current_user["id"])
        return success_response("Member reminders loaded successfully.", reminders)
    except AppError as exc:
        return error_response(exc.message, exc.status_code)


@member_blueprint.get("/<int:member_id>/summary")
@login_required
def get_member_summary(member_id, current_user):
    try:
        summary = member_service.get_member_summary(member_id, current_user["id"])
        return success_response("Member summary loaded successfully.", summary)
    except AppError as exc:
        return error_response(exc.message, exc.status_code)


@member_blueprint.put("/<int:member_id>")
@login_required
def update_member(member_id, current_user):
    payload = request.get_json(silent=True) or {}

    try:
        member = member_service.update_member(member_id, current_user["id"], payload)
        return success_response("Family member updated successfully.", member)
    except AppError as exc:
        return error_response(exc.message, exc.status_code)


@member_blueprint.delete("/<int:member_id>")
@login_required
def delete_member(member_id, current_user):
    try:
        result = member_service.delete_member(member_id, current_user["id"])
        return success_response("Family member deleted successfully.", result)
    except AppError as exc:
        return error_response(exc.message, exc.status_code)

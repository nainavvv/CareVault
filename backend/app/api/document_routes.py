from datetime import datetime

from flask import Blueprint, request

from app.middleware.auth_guard import login_required
from app.services.document_analysis_service import DocumentAnalysisService
from app.services.document_service import DocumentService
from app.utils.errors import AppError
from app.utils.response import error_response, success_response


document_blueprint = Blueprint("documents", __name__)
document_service = DocumentService()
document_analysis_service = DocumentAnalysisService()


@document_blueprint.post("/upload")
@login_required
def upload_document(current_user):
    member_id = request.form.get("memberId", "").strip()
    title = request.form.get("title", "").strip()
    document_type = request.form.get("documentType", "prescription").strip() or "prescription"
    next_visit_date = request.form.get("nextVisitDate", "").strip() or None
    no_next_visit = request.form.get("noNextVisit", "").strip().lower() == "true"
    document_file = request.files.get("file")

    try:
        if not member_id.isdigit():
            raise AppError("A valid family member is required.", 400)
        if next_visit_date:
            try:
                datetime.strptime(next_visit_date, "%Y-%m-%d")
            except ValueError as exc:
                raise AppError("Next visit date must be in YYYY-MM-DD format.", 400) from exc

        document = document_service.upload_document(
            current_user["id"],
            int(member_id),
            document_file,
            next_visit_date=next_visit_date,
            no_next_visit=no_next_visit,
            title=title,
            document_type=document_type,
        )
        return success_response("Document uploaded successfully.", document, 201)
    except AppError as exc:
        return error_response(exc.message, exc.status_code)


@document_blueprint.get("/<int:member_id>")
@login_required
def get_documents(member_id, current_user):
    try:
        documents = document_service.list_documents(current_user["id"], member_id)
        return success_response("Documents loaded successfully.", documents)
    except AppError as exc:
        return error_response(exc.message, exc.status_code)


@document_blueprint.get("/view/<int:document_id>")
@login_required
def view_document(document_id, current_user):
    try:
        as_attachment = request.args.get("download") == "1"
        return document_service.get_document_file(
            current_user["id"],
            document_id,
            as_attachment=as_attachment,
        )
    except AppError as exc:
        return error_response(exc.message, exc.status_code)


@document_blueprint.delete("/<int:document_id>")
@login_required
def delete_document(document_id, current_user):
    try:
        result = document_service.delete_document(current_user["id"], document_id)
        return success_response("Document deleted successfully.", result)
    except AppError as exc:
        return error_response(exc.message, exc.status_code)


@document_blueprint.put("/<int:document_id>/status")
@login_required
def update_document_status(document_id, current_user):
    try:
        payload = request.get_json(silent=True) or {}
        if "is_active" not in payload or not isinstance(payload.get("is_active"), bool):
            raise AppError("is_active must be provided as true or false.", 400)

        document = document_service.update_document_status(
            current_user["id"],
            document_id,
            payload["is_active"],
        )
        return success_response("Document status updated successfully.", document)
    except AppError as exc:
        return error_response(exc.message, exc.status_code)


@document_blueprint.get("/<int:document_id>/analysis")
@login_required
def get_document_analysis(document_id, current_user):
    try:
        analysis = document_analysis_service.get_analysis(current_user["id"], document_id)
        return success_response(
            "Document analysis loaded successfully.",
            analysis,
        )
    except AppError as exc:
        return error_response(exc.message, exc.status_code)


@document_blueprint.put("/<int:document_id>/analysis/medicines")
@login_required
def update_document_medicines(document_id, current_user):
    try:
        payload = request.get_json(silent=True) or {}
        medicines = payload.get("medicines", [])
        analysis = document_analysis_service.update_medicines(
            current_user["id"],
            document_id,
            medicines,
        )
        return success_response("Medicines updated successfully.", analysis)
    except AppError as exc:
        return error_response(exc.message, exc.status_code)


@document_blueprint.post("/<int:document_id>/enhance-ai")
@login_required
def enhance_document_with_ai(document_id, current_user):
    document = None
    try:
        print("DOC ID:", document_id)
        document, absolute_path = document_service.get_owned_document_with_path(
            current_user["id"],
            document_id,
        )
        result = document_analysis_service.enhance_with_ai(
            current_user["id"],
            document_id,
            absolute_path,
            document["file_name"],
        )
        analysis = result["analysis"]
        status = result.get("status")

        if status == "ai_enhanced":
            message = "AI enhancement completed successfully."
        elif status == "insufficient_text":
            message = "AI enhancement could not run because the extracted text was insufficient. Showing OCR-based analysis instead."
        elif status == "rule_based_fallback":
            message = "Gemini is currently unavailable. Showing rule-based analysis instead."
        else:
            message = "AI enhancement is currently unavailable. Showing OCR-based analysis instead."

        return success_response(message, analysis)
    except AppError as exc:
        return error_response(exc.message, exc.status_code)
    except Exception:
        safe_analysis = document_analysis_service.build_safe_serialized_response(
            document_id,
            document.get("document_type") if document else "prescription",
            summary="Unable to extract text from document",
        )
        return success_response(
            "AI enhancement is currently unavailable. Showing OCR-based analysis instead.",
            safe_analysis,
        )

import os
import uuid

from flask import current_app, send_file
from werkzeug.utils import secure_filename

from app.models.document_model import DocumentModel
from app.models.family_member_model import FamilyMemberModel
from app.services.document_analysis_service import DocumentAnalysisService
from app.utils.errors import AppError


class DocumentService:
    allowed_extensions = {"pdf", "jpg", "jpeg", "png"}
    allowed_document_types = {"prescription", "lab_report"}

    def __init__(self):
        self.document_analysis_service = DocumentAnalysisService()

    def upload_document(
        self,
        user_id,
        member_id,
        file_storage,
        next_visit_date=None,
        no_next_visit=False,
        title=None,
        document_type="prescription",
    ):
        member = FamilyMemberModel.find_by_id_and_user_id(member_id, user_id)
        if not member:
            raise AppError("Family member not found.", 404)

        if not file_storage or not file_storage.filename:
            raise AppError("A document file is required.", 400)

        original_name = secure_filename(file_storage.filename)
        if not original_name:
            raise AppError("Invalid file name.", 400)

        normalized_title = (title or "").strip() or original_name
        normalized_document_type = (document_type or "prescription").strip().lower() or "prescription"
        if normalized_document_type not in self.allowed_document_types:
            raise AppError("Unsupported document type.", 400)

        extension = self._get_extension(original_name)
        if extension not in self.allowed_extensions:
            raise AppError("Only PDF, JPG, JPEG, and PNG files are allowed.", 400)

        stored_name = f"{uuid.uuid4().hex}_{original_name}"
        relative_directory = os.path.join("uploads", str(user_id), str(member_id))
        absolute_directory = os.path.join(current_app.root_path, "..", relative_directory)
        absolute_directory = os.path.abspath(absolute_directory)
        os.makedirs(absolute_directory, exist_ok=True)

        absolute_path = os.path.join(absolute_directory, stored_name)
        file_storage.save(absolute_path)

        relative_path = os.path.join(relative_directory, stored_name).replace("\\", "/")
        document_id = DocumentModel.create_document(
            member_id,
            original_name,
            relative_path,
            extension.upper(),
            normalized_title,
            normalized_document_type,
            True,
        )
        document = DocumentModel.find_by_id(document_id)
        self.document_analysis_service.generate_for_document(
            document,
            absolute_path,
            next_visit_date=next_visit_date,
            no_next_visit=no_next_visit,
        )

        return self._serialize_document(document)

    def update_document_status(self, user_id, document_id, is_active):
        if not isinstance(is_active, bool):
            raise AppError("is_active must be true or false.", 400)

        self._get_owned_document(user_id, document_id)
        DocumentModel.update_status(document_id, is_active)
        updated_document = DocumentModel.find_by_id(document_id)
        return self._serialize_document(updated_document)

    def list_documents(self, user_id, member_id):
        member = FamilyMemberModel.find_by_id_and_user_id(member_id, user_id)
        if not member:
            raise AppError("Family member not found.", 404)

        documents = DocumentModel.find_by_member_id(member_id)
        return [self._serialize_document(document) for document in documents]

    def get_document_file(self, user_id, document_id, as_attachment=False):
        document = self._get_owned_document(user_id, document_id)
        absolute_path = self._get_absolute_path(document["file_path"])

        if not os.path.exists(absolute_path):
            raise AppError("Document file could not be found.", 404)

        return send_file(
            absolute_path,
            as_attachment=as_attachment,
            download_name=document["file_name"],
        )

    def delete_document(self, user_id, document_id):
        document = self._get_owned_document(user_id, document_id)
        absolute_path = self._get_absolute_path(document["file_path"])

        DocumentModel.delete_by_id(document_id)

        if os.path.exists(absolute_path):
            try:
                os.remove(absolute_path)
            except OSError:
                # The database record is the source of truth. On some Windows setups
                # the file may still be briefly locked right after a view response.
                pass

        return {"id": document_id}

    def get_owned_document_with_path(self, user_id, document_id):
        document = self._get_owned_document(user_id, document_id)
        return document, self._get_absolute_path(document["file_path"])

    def _get_owned_document(self, user_id, document_id):
        document = DocumentModel.find_by_id(document_id)
        if not document:
            raise AppError("Document not found.", 404)

        member = FamilyMemberModel.find_by_id_and_user_id(document["member_id"], user_id)
        if not member:
            raise AppError("Document not found.", 404)

        return document

    @staticmethod
    def _get_absolute_path(relative_path):
        return os.path.abspath(os.path.join(current_app.root_path, "..", relative_path))

    @staticmethod
    def _get_extension(file_name):
        if "." not in file_name:
            return ""
        return file_name.rsplit(".", 1)[1].lower()

    @staticmethod
    def _serialize_document(document):
        return {
            "id": document["id"],
            "memberId": document["member_id"],
            "fileName": document["file_name"],
            "title": document.get("title") or document["file_name"],
            "filePath": document["file_path"],
            "fileType": document["file_type"],
            "documentType": document.get("document_type") or "prescription",
            "isActive": bool(document.get("is_active", 1)),
            "uploadedAt": document["uploaded_at"].isoformat() if document.get("uploaded_at") else None,
        }

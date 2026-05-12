import io
import json

import pandas as pd
from flask import send_file

from app.models.family_member_model import FamilyMemberModel
from app.models.document_model import DocumentModel
from app.schemas.family_member import validate_member_payload
from app.utils.errors import AppError


class FamilyMemberService:
    def create_member(self, user_id, payload):
        data = validate_member_payload(payload)
        member_id = FamilyMemberModel.create_member(
            user_id,
            data["name"],
            data["age"],
            data["gender"],
            data["relation"],
            data["medical_notes"],
        )
        member = FamilyMemberModel.find_by_id_and_user_id(member_id, user_id)
        return self._serialize_member(member)

    def list_members(self, user_id):
        members = FamilyMemberModel.find_all_by_user_id(user_id)
        return [self._serialize_member(member) for member in members]

    def update_member(self, member_id, user_id, payload):
        data = validate_member_payload(payload)
        member = FamilyMemberModel.find_by_id_and_user_id(member_id, user_id)
        if not member:
            raise AppError("Family member not found.", 404)

        FamilyMemberModel.update_member(
            member_id,
            user_id,
            data["name"],
            data["age"],
            data["gender"],
            data["relation"],
            data["medical_notes"],
        )
        updated_member = FamilyMemberModel.find_by_id_and_user_id(member_id, user_id)
        return self._serialize_member(updated_member)

    def delete_member(self, member_id, user_id):
        member = FamilyMemberModel.find_by_id_and_user_id(member_id, user_id)
        if not member:
            raise AppError("Family member not found.", 404)

        FamilyMemberModel.delete_member(member_id, user_id)
        return {"id": member_id}

    def get_member_records(self, member_id, user_id):
        member = FamilyMemberModel.find_by_id_and_user_id(member_id, user_id)
        if not member:
            raise AppError("Family member not found.", 404)

        documents = DocumentModel.find_records_with_analysis_by_member_id(member_id)

        return {
            "member": self._serialize_member(member),
            "documents": [self._serialize_document(document) for document in documents],
        }

    def get_member_summary(self, member_id, user_id):
        member = FamilyMemberModel.find_by_id_and_user_id(member_id, user_id)
        if not member:
            raise AppError("Family member not found.", 404)

        records = DocumentModel.find_records_with_analysis_by_member_id(member_id)
        ai_count = DocumentModel.count_ai_enhanced_by_member_id(member_id)["total_ai_enhanced_reports"]

        medicine_count = 0
        reminder_count = 0
        for record in records:
            medicines = self._safe_json_list(record.get("medicines_detected"))
            medicine_count += len(medicines)
            is_active = self._is_active_document(record)

            if record.get("next_visit_date"):
                reminder_count += 1
            if self._safe_json_list(record.get("tests_recommended")):
                reminder_count += 1
            if is_active and medicines:
                reminder_count += 1

        return {
            "total_reports": len(records),
            "total_ai_enhanced_reports": ai_count,
            "total_medicines_detected": medicine_count,
            "total_upcoming_reminders": reminder_count,
        }

    def get_member_reminders(self, member_id, user_id):
        member = FamilyMemberModel.find_by_id_and_user_id(member_id, user_id)
        if not member:
            raise AppError("Family member not found.", 404)

        records = DocumentModel.find_records_with_analysis_by_member_id(member_id)
        upcoming_visits = []
        pending_tests = []
        medicine_reminders = []

        for record in records:
            title = self._get_document_title(record)
            is_active = self._is_active_document(record)

            if record.get("next_visit_date"):
                upcoming_visits.append(
                    {
                        "documentId": record["id"],
                        "title": title,
                        "nextVisitDate": record["next_visit_date"].isoformat(),
                    }
                )

            for test_name in self._safe_json_list(record.get("tests_recommended")):
                pending_tests.append(
                    {
                        "documentId": record["id"],
                        "title": title,
                        "test": test_name,
                    }
                )

            if not is_active:
                continue

            medicines = []
            for med in self._safe_json_list(record.get("medicines_detected")):
                if isinstance(med, dict):
                    medicines.append(
                        {
                            "name": med.get("medicine_name") or "Uncertain medicine",
                            "frequency": med.get("frequency"),
                            "duration": med.get("duration"),
                        }
                    )

            if medicines:
                medicine_reminders.append(
                    {
                        "documentId": record["id"],
                        "title": title,
                        "medicines": medicines,
                    }
                )

        return {
            "upcoming_visits": upcoming_visits,
            "pending_tests": pending_tests,
            "medicine_reminders": medicine_reminders,
        }

    def export_member_records(self, member_id, user_id):
        member = FamilyMemberModel.find_by_id_and_user_id(member_id, user_id)
        if not member:
            raise AppError("Family member not found.", 404)

        rows = DocumentModel.find_export_rows_by_member_id(member_id)
        workbook_stream = io.BytesIO()

        member_frame = pd.DataFrame(
            [
                {
                    "Name": member["name"],
                    "Age": member["age"],
                    "Gender": member["gender"],
                    "Relation": member["relation"],
                    "Medical Notes": member["medical_notes"],
                    "Created At": member["created_at"].isoformat() if member.get("created_at") else None,
                }
            ]
        )

        history_frame = pd.DataFrame(
            [
                {
                    "Member Name": self._clean_export_value(member["name"]),
                    "Doctor Name": self._clean_export_value(row.get("doctor_name")),
                    "Visit Date": self._clean_export_value(
                        row["visit_date"].isoformat()
                        if row.get("visit_date")
                        else (row["uploaded_at"].isoformat() if row.get("uploaded_at") else "")
                    ),
                    "Next Visit Date": self._clean_export_value(
                        row["next_visit_date"].isoformat() if row.get("next_visit_date") else ""
                    ),
                    "Disease": self._clean_export_value(row.get("disease")),
                    "Tests Recommended": self._clean_export_value(
                        self._serialize_string_list(row.get("tests_recommended"))
                    ),
                    "Medicines": self._clean_export_value(
                        self._serialize_export_medicines(row.get("medicines_detected"))
                    ),
                    "Summary": self._clean_export_value(row.get("summary")),
                    "Document Type": self._clean_export_value(row.get("document_type") or "prescription"),
                }
                for row in rows
                if row.get("document_id")
            ]
        )

        if history_frame.empty:
            history_frame = pd.DataFrame(
                [
                    {
                        "Member Name": self._clean_export_value(member["name"]),
                        "Doctor Name": "",
                        "Visit Date": "",
                        "Next Visit Date": "",
                        "Disease": "",
                        "Tests Recommended": "",
                        "Medicines": "",
                        "Summary": "",
                        "Document Type": "",
                    }
                ]
            )

        with pd.ExcelWriter(workbook_stream, engine="openpyxl") as writer:
            member_frame.to_excel(writer, sheet_name="Member Details", index=False)
            history_frame.to_excel(writer, sheet_name="Upload History", index=False)

        workbook_stream.seek(0)
        file_name = f"carevault_member_{member_id}_records.xlsx"

        return send_file(
            workbook_stream,
            as_attachment=True,
            download_name=file_name,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

    @staticmethod
    def _serialize_member(member):
        return {
            "id": member["id"],
            "userId": member["user_id"],
            "name": member["name"],
            "age": member["age"],
            "gender": member["gender"],
            "relation": member["relation"],
            "medicalNotes": member["medical_notes"],
            "createdAt": member["created_at"].isoformat() if member.get("created_at") else None,
        }

    @staticmethod
    def _serialize_document(document):
        return {
            "id": document.get("id"),
            "memberId": document.get("member_id"),
            "fileName": document.get("file_name"),
            "title": document.get("title") or document.get("file_name"),
            "filePath": document.get("file_path") or document.get("filePath"),
            "fileType": document.get("file_type"),
            "documentType": document.get("document_type") or "prescription",
            "isActive": FamilyMemberService._is_active_document(document),
            "uploadedAt": document.get("uploaded_at").isoformat() if document.get("uploaded_at") else None,
            "summary": document.get("summary"),
            "methodUsed": document.get("method_used") or "free_ocr",
        }

    @staticmethod
    def _serialize_medicines(raw_value):
        if not raw_value:
            return None

        try:
            items = json.loads(raw_value)
        except json.JSONDecodeError:
            return raw_value

        if not items:
            return None

        if isinstance(items[0], str):
            return "; ".join(items)

        formatted = []
        for item in items:
            parts = [
                item.get("medicine_name"),
                item.get("strength"),
                item.get("frequency"),
                item.get("duration"),
            ]
            formatted.append(" | ".join(part for part in parts if part))

        return "; ".join(formatted)

    @staticmethod
    def _serialize_export_medicines(raw_value):
        items = FamilyMemberService._safe_json_list(raw_value)
        if not items:
            return ""

        if isinstance(items[0], str):
            return ", ".join(str(item).strip() for item in items if str(item).strip())

        medicines = []
        for item in items:
            if not isinstance(item, dict):
                continue

            medicine_name = str(item.get("medicine_name") or "").strip()
            if medicine_name:
                medicines.append(medicine_name)

        return ", ".join(medicines)

    @staticmethod
    def _serialize_string_list(raw_value):
        items = FamilyMemberService._safe_json_list(raw_value)
        return ", ".join(str(item).strip() for item in items if str(item).strip()) if items else ""

    @staticmethod
    def _safe_json_list(raw_value):
        if not raw_value:
            return []

        if isinstance(raw_value, list):
            return raw_value

        try:
            parsed = json.loads(raw_value)
        except json.JSONDecodeError:
            return []

        return parsed if isinstance(parsed, list) else []

    @staticmethod
    def _clean_export_value(value):
        if value is None:
            return ""

        text = str(value).strip()
        if text.lower() in {"none", "undefined", "[object object]"}:
            return ""

        return text

    @staticmethod
    def _get_document_title(document):
        return document.get("title") or document.get("file_name") or "Untitled prescription"

    @staticmethod
    def _is_active_document(document):
        value = document.get("is_active", 1)
        return bool(value) if value is not None else True

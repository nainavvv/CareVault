import json
from datetime import datetime, timezone

from app.models.document_analysis_model import DocumentAnalysisModel
from app.models.document_model import DocumentModel
from app.models.family_member_model import FamilyMemberModel
from app.services.analysis_service import AnalysisService
from app.services.ai_vision_service import AiVisionService
from app.services.ocr_service import OcrService
from app.utils.errors import AppError


class DocumentAnalysisService:
    minimum_ai_text_length = 30

    def __init__(self):
        self.ocr_service = OcrService()
        self.analysis_service = AnalysisService()
        self.ai_vision_service = AiVisionService()

    def generate_for_document(self, document, absolute_path, next_visit_date=None, no_next_visit=False):
        document_type = document.get("document_type") or "prescription"
        extracted_text = self._safe_extract_text(absolute_path, document["file_type"])
        print("TEXT LENGTH:", len(extracted_text))
        print("DOC TYPE:", document_type)

        try:
            analysis = self._analyze_document(document_type, extracted_text)
        except Exception as exc:
            print("INITIAL ANALYSIS ERROR:", str(exc))
            analysis = self._build_safe_analysis(document_type)

        self._save_analysis(
            document["id"],
            extracted_text,
            analysis,
            visit_date=document.get("uploaded_at"),
            next_visit_date=None if no_next_visit else next_visit_date,
            method_used="free_ocr",
            enhanced_at=None,
        )

    def get_analysis(self, user_id, document_id):
        document = DocumentModel.find_by_id(document_id)
        if not document:
            raise AppError("Document not found.", 404)

        member = FamilyMemberModel.find_by_id_and_user_id(document["member_id"], user_id)
        if not member:
            raise AppError("Document not found.", 404)

        analysis = DocumentAnalysisModel.find_by_document_id(document_id)
        if not analysis:
            return None

        return self._serialize_analysis(analysis)

    def update_medicines(self, user_id, document_id, medicines):
        document = self._get_owned_document(user_id, document_id)
        existing = DocumentAnalysisModel.find_by_document_id(document_id)
        normalized_medicines = self._normalize_manual_medicines(medicines)

        if existing:
            DocumentAnalysisModel.update_analysis(
                existing["id"],
                existing.get("extracted_text") or "",
                existing.get("summary") or "No analysis available.",
                normalized_medicines,
                self._safe_json_list(existing.get("dosage_lines")),
                self._safe_json_list(existing.get("possible_risks")),
                self._safe_json_list(existing.get("precautions")),
                doctor_name=existing.get("doctor_name"),
                disease=existing.get("disease"),
                tests_recommended=self._safe_json_list(existing.get("tests_recommended")),
                visit_date=existing.get("visit_date") or document.get("uploaded_at"),
                next_visit_date=existing.get("next_visit_date"),
                method_used=existing.get("method_used") or "free_ocr",
                enhanced_at=existing.get("enhanced_at"),
            )
        else:
            DocumentAnalysisModel.create_analysis(
                document_id,
                "",
                "No analysis available.",
                normalized_medicines,
                [],
                [],
                [],
                doctor_name=None,
                disease=None,
                tests_recommended=[],
                visit_date=document.get("uploaded_at"),
                next_visit_date=None,
                method_used="free_ocr",
                enhanced_at=None,
            )

        return self.get_analysis(user_id, document_id)

    def enhance_with_ai(self, user_id, document_id, absolute_path, file_name):
        document = self._get_owned_document(user_id, document_id)
        document_type = document.get("document_type") or "prescription"
        existing = DocumentAnalysisModel.find_by_document_id(document["id"])

        extracted_text = self._get_stored_extracted_text(existing)
        if not extracted_text:
            extracted_text = self._safe_extract_text(absolute_path, document["file_type"])

        print("TEXT LENGTH:", len(extracted_text))
        print("DOC TYPE:", document_type)

        if not self._has_sufficient_text(extracted_text):
            fallback_analysis = self._build_insufficient_text_analysis(document_type)
            self._save_analysis(
                document["id"],
                extracted_text,
                fallback_analysis,
                visit_date=existing.get("visit_date") if existing else document.get("uploaded_at"),
                next_visit_date=existing.get("next_visit_date") if existing else None,
                method_used="rule_based",
                enhanced_at=existing.get("enhanced_at") if existing else None,
            )
            return {
                "analysis": self.get_analysis(user_id, document_id),
                "status": "insufficient_text",
            }

        try:
            if document_type == "lab_report":
                analysis, method_used = self._enhance_lab_report(extracted_text, absolute_path, file_name)
            else:
                analysis, method_used = self._enhance_prescription(extracted_text, absolute_path, file_name)
            enhanced_at = datetime.now(timezone.utc)
            status = "ai_enhanced" if method_used == "ai_vision" else "rule_based_fallback"
        except Exception as exc:
            print("AI ENHANCEMENT ERROR:", str(exc))
            try:
                analysis = self._analyze_document(document_type, extracted_text)
            except Exception as fallback_exc:
                print("FALLBACK ANALYSIS ERROR:", str(fallback_exc))
                analysis = self._build_safe_analysis(document_type)
            method_used = "rule_based"
            enhanced_at = existing.get("enhanced_at") if existing else None
            status = "rule_based_fallback"

        self._save_analysis(
            document["id"],
            extracted_text,
            analysis,
            visit_date=existing.get("visit_date") if existing else document.get("uploaded_at"),
            next_visit_date=existing.get("next_visit_date") if existing else None,
            method_used=method_used,
            enhanced_at=enhanced_at,
        )

        return {
            "analysis": self.get_analysis(user_id, document_id),
            "status": status,
        }

    def build_safe_serialized_response(self, document_id, document_type="prescription", summary=None):
        fallback_analysis = self._build_empty_text_analysis(document_type, summary=summary)
        return self._serialize_analysis_row(
            {
                "id": 0,
                "document_id": document_id,
                "extracted_text": "",
                "summary": fallback_analysis["summary"],
                "medicines_detected": json.dumps(fallback_analysis["medicines_detected"]),
                "dosage_lines": json.dumps(fallback_analysis["dosage_lines"]),
                "possible_risks": json.dumps(fallback_analysis["possible_risks"]),
                "precautions": json.dumps(fallback_analysis["precautions"]),
                "doctor_name": fallback_analysis.get("doctor_name"),
                "disease": fallback_analysis.get("disease"),
                "tests_recommended": json.dumps(fallback_analysis["tests_recommended"]),
                "visit_date": None,
                "next_visit_date": None,
                "method_used": "rule_based",
                "enhanced_at": None,
                "created_at": None,
            }
        )

    def _enhance_prescription(self, extracted_text, absolute_path, file_name):
        base_analysis = self.analyze_prescription(extracted_text)
        trimmed_text = extracted_text[:12000]
        ai_result = self._safe_gemini_call(
            self.ai_vision_service.analyze_prescription_document,
            absolute_path,
            file_name,
            trimmed_text,
        )

        if ai_result is None:
            ai_result = self._safe_gemini_call(self.ai_vision_service.analyze_prescription_text, trimmed_text)

        if ai_result is None:
            return base_analysis, "rule_based"

        medicines = self._merge_medicines(
            ai_result.get("medicines") or [],
            base_analysis["medicines_detected"],
        )

        return (
            {
                "summary": (ai_result.get("summary") or "").strip() or base_analysis["summary"],
                "doctor_name": (ai_result.get("doctor_name") or "").strip() or base_analysis.get("doctor_name"),
                "disease": (ai_result.get("disease") or "").strip() or base_analysis.get("disease"),
                "medicines_detected": medicines,
                "dosage_lines": base_analysis["dosage_lines"],
                "tests_recommended": self._merge_unique_lists(
                    ai_result.get("tests_recommended") or [],
                    base_analysis["tests_recommended"],
                ),
                "possible_risks": self._merge_unique_lists(
                    ai_result.get("risks") or [],
                    base_analysis["possible_risks"],
                ),
                "precautions": self._merge_unique_lists(
                    ai_result.get("precautions") or [],
                    base_analysis["precautions"],
                ),
            },
            "ai_vision",
        )

    def _enhance_lab_report(self, extracted_text, absolute_path, file_name):
        base_analysis = self.analyze_lab_report(extracted_text)
        trimmed_text = extracted_text[:12000]
        ai_result = self._safe_gemini_call(
            self.ai_vision_service.analyze_lab_report_document,
            absolute_path,
            file_name,
            trimmed_text,
        )

        if ai_result is None:
            ai_result = self._safe_gemini_call(self.ai_vision_service.analyze_lab_report_text, trimmed_text)

        if ai_result is None:
            return base_analysis, "rule_based"

        return (
            {
                "summary": (ai_result.get("summary") or "").strip() or base_analysis["summary"],
                "doctor_name": None,
                "disease": None,
                "medicines_detected": [],
                "dosage_lines": [],
                "tests_recommended": [],
                "possible_risks": self._merge_lab_abnormalities(
                    ai_result.get("abnormalities") or [],
                    base_analysis["possible_risks"],
                ),
                "precautions": self._merge_unique_lists(
                    ai_result.get("recommendations") or [],
                    base_analysis["precautions"],
                ),
            },
            "ai_vision",
        )

    def _analyze_document(self, document_type, extracted_text):
        if document_type == "lab_report":
            return self.analyze_lab_report(extracted_text)
        return self.analyze_prescription(extracted_text)

    def analyze_prescription(self, extracted_text):
        try:
            base_analysis = self.analysis_service.analyze_text(extracted_text or "")
        except Exception as exc:
            print("PRESCRIPTION ANALYSIS ERROR:", str(exc))
            return self._build_safe_analysis("prescription")

        return {
            "summary": base_analysis.get("summary") or "No analysis available.",
            "doctor_name": None,
            "disease": None,
            "medicines_detected": base_analysis.get("medicines_detected") or [],
            "dosage_lines": base_analysis.get("dosage_lines") or [],
            "tests_recommended": [],
            "possible_risks": base_analysis.get("possible_risks") or [],
            "precautions": base_analysis.get("precautions") or [],
        }

    def analyze_lab_report(self, extracted_text):
        try:
            base_analysis = self.analysis_service.analyze_lab_report(extracted_text or "")
        except Exception as exc:
            print("LAB REPORT ANALYSIS ERROR:", str(exc))
            return self._build_safe_analysis("lab_report")

        return {
            "summary": base_analysis.get("summary") or "No analysis available.",
            "doctor_name": None,
            "disease": None,
            "medicines_detected": [],
            "dosage_lines": [],
            "tests_recommended": [],
            "possible_risks": base_analysis.get("possible_risks") or [],
            "precautions": base_analysis.get("precautions") or [],
        }

    # def _safe_gemini_call(self, callback, text):
    #     try:
    #         return callback(text)
    #     except Exception as exc:
    #         print("GEMINI FAILED:", str(exc))
    #         return None

    def _safe_gemini_call(self, callback, *args, **kwargs):
        try:
            return callback(*args, **kwargs)
        except Exception as exc:
            print("GEMINI FAILED:", str(exc))
            return None

    def _get_owned_document(self, user_id, document_id):
        document = DocumentModel.find_by_id(document_id)
        if not document:
            raise AppError("Document not found.", 404)

        member = FamilyMemberModel.find_by_id_and_user_id(document["member_id"], user_id)
        if not member:
            raise AppError("Document not found.", 404)

        return document

    def _save_analysis(
        self,
        document_id,
        extracted_text,
        analysis,
        visit_date,
        next_visit_date,
        method_used,
        enhanced_at,
    ):
        safe_analysis = self._sanitize_analysis_payload(analysis)
        existing = DocumentAnalysisModel.find_by_document_id(document_id)

        if existing:
            DocumentAnalysisModel.update_analysis(
                existing["id"],
                extracted_text if extracted_text is not None else "",
                safe_analysis["summary"],
                safe_analysis["medicines_detected"],
                safe_analysis["dosage_lines"],
                safe_analysis["possible_risks"],
                safe_analysis["precautions"],
                doctor_name=safe_analysis.get("doctor_name"),
                disease=safe_analysis.get("disease"),
                tests_recommended=safe_analysis.get("tests_recommended"),
                visit_date=visit_date,
                next_visit_date=next_visit_date,
                method_used=method_used,
                enhanced_at=enhanced_at,
            )
            return

        DocumentAnalysisModel.create_analysis(
            document_id,
            extracted_text if extracted_text is not None else "",
            safe_analysis["summary"],
            safe_analysis["medicines_detected"],
            safe_analysis["dosage_lines"],
            safe_analysis["possible_risks"],
            safe_analysis["precautions"],
            doctor_name=safe_analysis.get("doctor_name"),
            disease=safe_analysis.get("disease"),
            tests_recommended=safe_analysis.get("tests_recommended"),
            visit_date=visit_date,
            next_visit_date=next_visit_date,
            method_used=method_used,
            enhanced_at=enhanced_at,
        )

    def _safe_extract_text(self, absolute_path, file_type):
        try:
            return self.analysis_service.normalize_ocr_text(
                self.ocr_service.extract_text(absolute_path, file_type) or ""
            )
        except Exception as exc:
            print("OCR EXTRACTION ERROR:", str(exc))
            return ""

    @staticmethod
    def _get_stored_extracted_text(existing):
        if not existing or not existing.get("extracted_text"):
            return ""
        return existing.get("extracted_text", "").strip()

    def _build_empty_text_analysis(self, document_type, summary=None):
        fallback = self._build_safe_analysis(document_type)
        fallback["summary"] = summary or "Unable to extract text from document"
        return fallback

    def _build_insufficient_text_analysis(self, document_type):
        fallback = self._build_safe_analysis(document_type)
        fallback["summary"] = "Insufficient text for AI analysis"
        return fallback

    @staticmethod
    def _build_safe_analysis(document_type):
        return {
            "summary": "No analysis available." if document_type != "lab_report" else "No lab report analysis available.",
            "doctor_name": None,
            "disease": None,
            "medicines_detected": [],
            "dosage_lines": [],
            "tests_recommended": [],
            "possible_risks": [],
            "precautions": [],
        }

    def _has_sufficient_text(self, extracted_text):
        return bool(extracted_text and len(extracted_text.strip()) >= self.minimum_ai_text_length)

    def _sanitize_analysis_payload(self, analysis):
        safe_analysis = self._build_safe_analysis("prescription")
        safe_analysis.update(analysis or {})
        safe_analysis["summary"] = str(safe_analysis.get("summary") or "No analysis available.")
        safe_analysis["doctor_name"] = self._clean_nullable_text(safe_analysis.get("doctor_name"))
        safe_analysis["disease"] = self._clean_nullable_text(safe_analysis.get("disease"))
        safe_analysis["medicines_detected"] = safe_analysis.get("medicines_detected") or []
        safe_analysis["dosage_lines"] = safe_analysis.get("dosage_lines") or []
        safe_analysis["tests_recommended"] = safe_analysis.get("tests_recommended") or []
        safe_analysis["possible_risks"] = safe_analysis.get("possible_risks") or []
        safe_analysis["precautions"] = safe_analysis.get("precautions") or []
        return safe_analysis

    def _merge_medicines(self, ai_medicines, parsed_medicines):
        normalized_ai = [self._normalize_ai_medicine(item) for item in ai_medicines if isinstance(item, dict)]
        normalized_ai = [item for item in normalized_ai if item]
        merged = normalized_ai or (parsed_medicines or [])
        return self.analysis_service.filter_medicine_candidates(merged)

    def _merge_lab_abnormalities(self, ai_abnormalities, fallback_abnormalities):
        normalized_ai = [
            self._normalize_lab_abnormality(item)
            for item in (ai_abnormalities or [])
        ]
        normalized_ai = [item for item in normalized_ai if item]

        if normalized_ai:
            return normalized_ai

        return self._merge_unique_lists([], fallback_abnormalities or [])

    @staticmethod
    def _normalize_ai_medicine(item):
        medicine_name = (item.get("medicine_name") or "").strip()
        if not medicine_name:
            return None

        confidence = item.get("confidence_score")
        try:
            confidence = float(confidence)
        except (TypeError, ValueError):
            confidence = 0.5

        return {
            "form": (item.get("form") or "unknown").strip().lower(),
            "medicine_name": medicine_name,
            "strength": (item.get("strength") or "").strip() or None,
            "frequency": (item.get("frequency") or "").strip() or None,
            "duration": (item.get("duration") or "").strip() or None,
            "confidence_score": round(max(0.0, min(confidence, 1.0)), 2),
            "source_line": (item.get("source_line") or "").strip() or None,
        }

    @staticmethod
    def _normalize_lab_abnormality(item):
        if isinstance(item, str):
            text = item.strip()
            if not text:
                return None
            return text

        if not isinstance(item, dict):
            return None

        test_name = str(item.get("test_name") or "").strip()
        observed_value = str(item.get("observed_value") or "").strip()
        reference_range = str(item.get("reference_range") or "").strip()
        status = str(item.get("status") or "").strip()
        interpretation = str(item.get("interpretation") or "").strip()

        if not any([test_name, observed_value, reference_range, status, interpretation]):
            return None

        return {
            "test_name": test_name or "Abnormal finding",
            "observed_value": observed_value,
            "reference_range": reference_range,
            "status": status or "Abnormal",
            "interpretation": interpretation,
        }

    @staticmethod
    def _merge_unique_lists(primary, fallback):
        results = []
        for item in [*(primary or []), *(fallback or [])]:
            if item and item not in results:
                results.append(item)
        return results

    @staticmethod
    def _clean_nullable_text(value):
        text = (value or "").strip() if isinstance(value, str) else value
        return text or None

    @staticmethod
    def _safe_json_list(raw_value):
        if not raw_value:
            return []

        if isinstance(raw_value, list):
            return raw_value

        try:
            parsed = json.loads(raw_value)
        except (TypeError, json.JSONDecodeError):
            return []

        return parsed if isinstance(parsed, list) else []

    def _normalize_manual_medicines(self, medicines):
        if not isinstance(medicines, list):
            raise AppError("medicines must be a list.", 400)

        normalized = []
        for item in medicines:
            if not isinstance(item, dict):
                continue

            medicine_name = (item.get("medicine_name") or "").strip()
            if not medicine_name:
                continue

            confidence = item.get("confidence_score", 1.0)
            try:
                confidence = float(confidence)
            except (TypeError, ValueError):
                confidence = 1.0

            normalized.append(
                {
                    "form": (item.get("form") or "unknown").strip().lower(),
                    "medicine_name": medicine_name,
                    "strength": self._clean_nullable_text(item.get("strength")),
                    "frequency": self._clean_nullable_text(item.get("frequency")),
                    "duration": self._clean_nullable_text(item.get("duration")),
                    "confidence_score": round(max(0.0, min(confidence, 1.0)), 2),
                    "source_line": self._clean_nullable_text(item.get("source_line")) or "user_confirmed",
                }
            )

        return normalized

    def _serialize_analysis(self, analysis):
        return self._serialize_analysis_row(analysis)

    @staticmethod
    def _serialize_analysis_row(analysis):
        return {
            "id": analysis.get("id"),
            "documentId": analysis["document_id"],
            "extractedText": analysis.get("extracted_text") or "",
            "summary": analysis.get("summary") or "",
            "medicinesDetected": json.loads(analysis.get("medicines_detected") or "[]"),
            "dosageLines": json.loads(analysis.get("dosage_lines") or "[]"),
            "possibleRisks": json.loads(analysis.get("possible_risks") or "[]"),
            "precautions": json.loads(analysis.get("precautions") or "[]"),
            "doctorName": analysis.get("doctor_name"),
            "disease": analysis.get("disease"),
            "testsRecommended": json.loads(analysis.get("tests_recommended") or "[]"),
            "visitDate": analysis["visit_date"].isoformat() if analysis.get("visit_date") else None,
            "nextVisitDate": analysis["next_visit_date"].isoformat() if analysis.get("next_visit_date") else None,
            "methodUsed": analysis.get("method_used") or "free_ocr",
            "enhancedAt": analysis["enhanced_at"].isoformat() if analysis.get("enhanced_at") else None,
            "createdAt": analysis["created_at"].isoformat() if analysis.get("created_at") else None,
        }

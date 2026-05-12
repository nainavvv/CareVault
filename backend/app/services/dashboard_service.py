import json
from collections import Counter

from app.models.document_analysis_model import DocumentAnalysisModel
from app.models.document_model import DocumentModel
from app.models.family_member_model import FamilyMemberModel
from app.services.ai_vision_service import AiVisionService


class DashboardService:
    def __init__(self):
        self.ai_vision_service = AiVisionService()

    def get_summary(self, user_id):
        family_member_count = FamilyMemberModel.count_by_user_id(user_id)
        document_count = DocumentModel.count_by_user_id(user_id)
        ai_enhanced_count = DocumentModel.count_ai_enhanced_by_user_id(user_id)
        analysed_count = DocumentModel.count_with_analysis_by_user_id(user_id)
        recent_uploads = DocumentModel.find_recent_uploads_by_user_id(user_id, limit=5)

        return {
            "total_family_members": family_member_count["total_family_members"],
            "total_documents": document_count["total_documents"],
            "total_ai_enhanced_documents": ai_enhanced_count["total_ai_enhanced_documents"],
            "total_reports_with_analysis": analysed_count["total_reports_with_analysis"],
            "recent_uploads": [self._serialize_recent_upload(row) for row in recent_uploads],
        }

    def get_family_insights(self, user_id):
        members = FamilyMemberModel.find_all_by_user_id(user_id)
        analyses = DocumentAnalysisModel.find_by_user_id(user_id)

        if not members or not analyses:
            return {
                "patterns": [],
                "risks": [],
                "suggestions": [],
                "methodUsed": "rule_based",
            }

        diseases = []
        risks = []
        tests = []

        for analysis in analyses:
            disease = (analysis.get("disease") or "").strip()
            if disease:
                diseases.append(disease)

            risks.extend(self._safe_json_list(analysis.get("possible_risks")))
            tests.extend(self._safe_json_list(analysis.get("tests_recommended")))

        if self.ai_vision_service.is_configured():
            try:
                result = self.ai_vision_service.analyze_family_health_data(
                    {
                        "diseases": diseases,
                        "risks": risks,
                        "tests": tests,
                    }
                )
                return {
                    "patterns": self._normalize_string_list(result.get("patterns")),
                    "risks": self._normalize_string_list(result.get("risks")),
                    "suggestions": self._normalize_string_list(result.get("suggestions")),
                    "methodUsed": "ai_vision",
                }
            except Exception:
                pass

        return self._build_fallback_insights(diseases, risks, tests)

    @staticmethod
    def _serialize_recent_upload(row):
        return {
            "id": row["id"],
            "memberId": row["member_id"],
            "memberName": row["member_name"],
            "fileName": row["file_name"],
            "title": row.get("title") or row["file_name"],
            "fileType": row["file_type"],
            "documentType": row.get("document_type") or "prescription",
            "isActive": bool(row.get("is_active", 1)),
            "uploadedAt": row["uploaded_at"].isoformat() if row.get("uploaded_at") else None,
            "methodUsed": row.get("method_used") or "free_ocr",
        }

    def _build_fallback_insights(self, diseases, risks, tests):
        top_diseases = [item for item, _count in Counter(self._normalize_string_list(diseases)).most_common(3)]
        top_risks = [item for item, _count in Counter(self._normalize_string_list(risks)).most_common(3)]
        top_tests = [item for item, _count in Counter(self._normalize_string_list(tests)).most_common(3)]

        suggestions = []
        if top_tests:
            suggestions.append(f"Review follow-up planning for tests such as {', '.join(top_tests[:2])}.")
        if top_risks:
            suggestions.append("Regular checkups recommended for recurring flagged risks.")
        if not suggestions:
            suggestions.append("Regular checkups recommended.")

        return {
            "patterns": top_diseases,
            "risks": top_risks,
            "suggestions": suggestions,
            "methodUsed": "rule_based",
        }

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

    @staticmethod
    def _normalize_string_list(items):
        results = []
        for item in items:
            text = str(item).strip() if item is not None else ""
            if text and text not in results:
                results.append(text)
        return results

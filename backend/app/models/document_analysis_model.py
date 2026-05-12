import json

from app.db.mysql import execute_insert, execute_query, fetch_all, fetch_one


class DocumentAnalysisModel:
    @staticmethod
    def create_analysis(
        document_id,
        extracted_text,
        summary,
        medicines_detected,
        dosage_lines,
        possible_risks,
        precautions,
        doctor_name=None,
        disease=None,
        tests_recommended=None,
        visit_date=None,
        next_visit_date=None,
        method_used="free_ocr",
        enhanced_at=None,
    ):
        query = """
            INSERT INTO document_analysis (
                document_id,
                extracted_text,
                summary,
                medicines_detected,
                dosage_lines,
                possible_risks,
                precautions,
                doctor_name,
                disease,
                tests_recommended,
                visit_date,
                next_visit_date,
                method_used,
                enhanced_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        return execute_insert(
            query,
            (
                document_id,
                extracted_text,
                summary,
                json.dumps(medicines_detected),
                json.dumps(dosage_lines),
                json.dumps(possible_risks),
                json.dumps(precautions),
                doctor_name,
                disease,
                json.dumps(tests_recommended or []),
                visit_date,
                next_visit_date,
                method_used,
                enhanced_at,
            ),
        )

    @staticmethod
    def update_analysis(
        analysis_id,
        extracted_text,
        summary,
        medicines_detected,
        dosage_lines,
        possible_risks,
        precautions,
        doctor_name=None,
        disease=None,
        tests_recommended=None,
        visit_date=None,
        next_visit_date=None,
        method_used="free_ocr",
        enhanced_at=None,
    ):
        query = """
            UPDATE document_analysis
            SET extracted_text = %s,
                summary = %s,
                medicines_detected = %s,
                dosage_lines = %s,
                possible_risks = %s,
                precautions = %s,
                doctor_name = %s,
                disease = %s,
                tests_recommended = %s,
                visit_date = %s,
                next_visit_date = %s,
                method_used = %s,
                enhanced_at = %s
            WHERE id = %s
        """
        return execute_query(
            query,
            (
                extracted_text,
                summary,
                json.dumps(medicines_detected),
                json.dumps(dosage_lines),
                json.dumps(possible_risks),
                json.dumps(precautions),
                doctor_name,
                disease,
                json.dumps(tests_recommended or []),
                visit_date,
                next_visit_date,
                method_used,
                enhanced_at,
                analysis_id,
            ),
        )

    @staticmethod
    def find_by_document_id(document_id):
        query = """
            SELECT id, document_id, extracted_text, summary, medicines_detected,
                   dosage_lines, possible_risks, precautions, doctor_name,
                   disease, tests_recommended, visit_date, next_visit_date, method_used,
                   enhanced_at, created_at
            FROM document_analysis
            WHERE document_id = %s
            LIMIT 1
        """
        return fetch_one(query, (document_id,))

    @staticmethod
    def find_by_user_id(user_id):
        query = """
            SELECT da.id,
                   da.document_id,
                   da.summary,
                   da.possible_risks,
                   da.tests_recommended,
                   da.disease,
                   fm.id AS member_id,
                   fm.name AS member_name
            FROM document_analysis da
            INNER JOIN documents d ON d.id = da.document_id
            INNER JOIN family_members fm ON fm.id = d.member_id
            WHERE fm.user_id = %s
            ORDER BY da.created_at DESC, da.id DESC
        """
        return fetch_all(query, (user_id,))

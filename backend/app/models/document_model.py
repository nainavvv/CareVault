from app.db.mysql import execute_insert, execute_query, fetch_all, fetch_one


class DocumentModel:
    @staticmethod
    def create_document(member_id, file_name, file_path, file_type, title, document_type, is_active=True):
        query = """
            INSERT INTO documents (member_id, file_name, file_path, file_type, title, document_type, is_active)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        return execute_insert(
            query,
            (member_id, file_name, file_path, file_type, title, document_type, int(bool(is_active))),
        )

    @staticmethod
    def find_by_id(document_id):
        query = """
            SELECT id, member_id, file_name, file_path, file_type, title, document_type, is_active, uploaded_at
            FROM documents
            WHERE id = %s
            LIMIT 1
        """
        return fetch_one(query, (document_id,))

    @staticmethod
    def find_by_member_id(member_id):
        query = """
            SELECT id, member_id, file_name, file_path, file_type, title, document_type, is_active, uploaded_at
            FROM documents
            WHERE member_id = %s
            ORDER BY uploaded_at DESC, id DESC
        """
        return fetch_all(query, (member_id,))

    @staticmethod
    def update_status(document_id, is_active):
        query = "UPDATE documents SET is_active = %s WHERE id = %s"
        return execute_query(query, (int(bool(is_active)), document_id))

    @staticmethod
    def delete_by_id(document_id):
        query = "DELETE FROM documents WHERE id = %s"
        return execute_query(query, (document_id,))

    @staticmethod
    def count_by_user_id(user_id):
        query = """
            SELECT COUNT(*) AS total_documents
            FROM documents d
            INNER JOIN family_members fm ON fm.id = d.member_id
            WHERE fm.user_id = %s
        """
        return fetch_one(query, (user_id,))

    @staticmethod
    def count_ai_enhanced_by_user_id(user_id):
        query = """
            SELECT COUNT(*) AS total_ai_enhanced_documents
            FROM documents d
            INNER JOIN family_members fm ON fm.id = d.member_id
            INNER JOIN document_analysis da ON da.document_id = d.id
            WHERE fm.user_id = %s AND da.method_used = 'ai_vision'
        """
        return fetch_one(query, (user_id,))

    @staticmethod
    def count_with_analysis_by_user_id(user_id):
        query = """
            SELECT COUNT(*) AS total_reports_with_analysis
            FROM documents d
            INNER JOIN family_members fm ON fm.id = d.member_id
            INNER JOIN document_analysis da ON da.document_id = d.id
            WHERE fm.user_id = %s
        """
        return fetch_one(query, (user_id,))

    @staticmethod
    def find_recent_uploads_by_user_id(user_id, limit=5):
        query = """
            SELECT d.id, d.member_id, d.file_name, d.title, d.document_type, d.is_active, d.file_type, d.uploaded_at,
                   fm.name AS member_name,
                   da.method_used
            FROM documents d
            INNER JOIN family_members fm ON fm.id = d.member_id
            LEFT JOIN document_analysis da ON da.document_id = d.id
            WHERE fm.user_id = %s
            ORDER BY d.uploaded_at DESC, d.id DESC
            LIMIT %s
        """
        return fetch_all(query, (user_id, limit))

    @staticmethod
    def find_export_rows_by_member_id(member_id):
        query = """
            SELECT fm.name AS member_name,
                   fm.age,
                   fm.gender,
                   fm.relation,
                   fm.medical_notes,
                   d.id AS document_id,
                   d.file_name,
                   d.title,
                   d.document_type,
                   d.is_active,
                   d.file_type,
                   d.uploaded_at,
                   da.summary,
                   da.medicines_detected,
                   da.method_used,
                   da.doctor_name,
                   da.disease,
                   da.tests_recommended,
                   da.visit_date,
                   da.next_visit_date
            FROM family_members fm
            LEFT JOIN documents d ON d.member_id = fm.id
            LEFT JOIN document_analysis da ON da.document_id = d.id
            WHERE fm.id = %s
            ORDER BY d.uploaded_at DESC, d.id DESC
        """
        return fetch_all(query, (member_id,))

    @staticmethod
    def find_records_with_analysis_by_member_id(member_id):
        query = """
            SELECT d.id, d.member_id, d.file_name, d.file_path, d.file_type, d.title, d.document_type, d.is_active, d.uploaded_at,
                   da.summary, da.medicines_detected, da.dosage_lines,
                   da.possible_risks, da.precautions, da.doctor_name, da.disease,
                   da.tests_recommended, da.visit_date, da.next_visit_date,
                   da.method_used
            FROM documents d
            LEFT JOIN document_analysis da ON da.document_id = d.id
            WHERE d.member_id = %s
            ORDER BY d.uploaded_at DESC, d.id DESC
        """
        return fetch_all(query, (member_id,))

    @staticmethod
    def count_ai_enhanced_by_member_id(member_id):
        query = """
            SELECT COUNT(*) AS total_ai_enhanced_reports
            FROM documents d
            INNER JOIN document_analysis da ON da.document_id = d.id
            WHERE d.member_id = %s AND da.method_used = 'ai_vision'
        """
        return fetch_one(query, (member_id,))

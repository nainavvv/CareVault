from app.db.mysql import execute_insert, execute_query, fetch_all, fetch_one


class FamilyMemberModel:
    @staticmethod
    def create_member(user_id, name, age, gender, relation, medical_notes):
        query = """
            INSERT INTO family_members (user_id, name, age, gender, relation, medical_notes)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        return execute_insert(query, (user_id, name, age, gender, relation, medical_notes))

    @staticmethod
    def find_all_by_user_id(user_id):
        query = """
            SELECT id, user_id, name, age, gender, relation, medical_notes, created_at
            FROM family_members
            WHERE user_id = %s
            ORDER BY created_at DESC, id DESC
        """
        return fetch_all(query, (user_id,))

    @staticmethod
    def find_by_id_and_user_id(member_id, user_id):
        query = """
            SELECT id, user_id, name, age, gender, relation, medical_notes, created_at
            FROM family_members
            WHERE id = %s AND user_id = %s
            LIMIT 1
        """
        return fetch_one(query, (member_id, user_id))

    @staticmethod
    def count_by_user_id(user_id):
        query = """
            SELECT COUNT(*) AS total_family_members
            FROM family_members
            WHERE user_id = %s
        """
        return fetch_one(query, (user_id,))

    @staticmethod
    def update_member(member_id, user_id, name, age, gender, relation, medical_notes):
        query = """
            UPDATE family_members
            SET name = %s,
                age = %s,
                gender = %s,
                relation = %s,
                medical_notes = %s
            WHERE id = %s AND user_id = %s
        """
        return execute_query(
            query,
            (name, age, gender, relation, medical_notes, member_id, user_id),
        )

    @staticmethod
    def delete_member(member_id, user_id):
        query = "DELETE FROM family_members WHERE id = %s AND user_id = %s"
        return execute_query(query, (member_id, user_id))

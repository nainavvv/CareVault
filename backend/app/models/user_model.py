from app.db.mysql import execute_insert, fetch_one


class UserModel:
    @staticmethod
    def find_by_email(email):
        query = """
            SELECT id, full_name, email, password_hash, created_at
            FROM users
            WHERE email = %s
            LIMIT 1
        """
        return fetch_one(query, (email,))

    @staticmethod
    def find_by_id(user_id):
        query = """
            SELECT id, full_name, email, created_at
            FROM users
            WHERE id = %s
            LIMIT 1
        """
        return fetch_one(query, (user_id,))

    @staticmethod
    def create_user(full_name, email, password_hash):
        query = """
            INSERT INTO users (full_name, email, password_hash)
            VALUES (%s, %s, %s)
        """
        return execute_insert(query, (full_name, email, password_hash))

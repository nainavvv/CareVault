from app.models.user_model import UserModel
from app.schemas.auth import validate_login_payload, validate_registration_payload
from app.utils.security import create_token, decode_token, hash_password, verify_password


class AuthService:
    def register(self, payload):
        data = validate_registration_payload(payload)

        existing_user = UserModel.find_by_email(data["email"])
        if existing_user:
            raise ValueError("An account with this email already exists.")

        password_hash = hash_password(data["password"])
        user_id = UserModel.create_user(data["full_name"], data["email"], password_hash)

        user = UserModel.find_by_id(user_id)
        return self._serialize_user(user)

    def login(self, payload):
        data = validate_login_payload(payload)
        user = UserModel.find_by_email(data["email"])

        if not user or not verify_password(data["password"], user["password_hash"]):
            raise ValueError("Invalid email or password.")

        serialized_user = self._serialize_user(user)
        token = create_token({"sub": str(user["id"]), "email": user["email"]})

        return {
            "token": token,
            "user": serialized_user,
        }

    def get_current_user(self, token):
        payload = decode_token(token)
        user_id = payload.get("sub")

        if not user_id:
            raise ValueError("Invalid token payload.")

        user = UserModel.find_by_id(int(user_id))
        if not user:
            raise ValueError("User no longer exists.")

        return self._serialize_user(user)

    @staticmethod
    def _serialize_user(user):
        return {
            "id": user["id"],
            "fullName": user["full_name"],
            "email": user["email"],
            "createdAt": user["created_at"].isoformat() if user.get("created_at") else None,
        }

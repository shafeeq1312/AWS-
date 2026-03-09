from datetime import datetime
import bcrypt
import uuid

from models.dynamodb_base import DynamoBaseModel


class UserModel(DynamoBaseModel):
    """User model backed by DynamoDB."""

    def __init__(self, dynamodb_resource, table_name):
        super().__init__(dynamodb_resource, table_name)

    def _post_process_user(self, user):
        if not user:
            return None
        expires = user.get("reset_token_expires")
        if isinstance(expires, str):
            try:
                user["reset_token_expires"] = datetime.fromisoformat(expires.replace("Z", "+00:00")).replace(tzinfo=None)
            except ValueError:
                pass
        return user

    def create_user(self, name, email, password):
        hashed_password = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        user_id = str(uuid.uuid4())
        user = {
            "id": user_id,
            "name": name,
            "email": email.lower(),
            "password": hashed_password,
            "created_at": datetime.utcnow().isoformat() + "Z",
            "reset_token": None,
            "reset_token_expires": None,
        }
        self._put_item(user)
        return user_id

    def find_by_email(self, email):
        target = email.lower()
        for user in self._scan_all():
            if user.get("email") == target:
                return self._post_process_user(user)
        return None

    def find_by_id(self, user_id):
        return self._post_process_user(self._get_item(user_id))

    def verify_password(self, email, password):
        user = self.find_by_email(email)
        if user and bcrypt.checkpw(password.encode("utf-8"), user["password"].encode("utf-8")):
            return user
        return None

    def update_user(self, user_id, data):
        user = self.find_by_id(user_id)
        if not user:
            return False
        user.update(data)
        self._put_item(user)
        return True

    def email_exists(self, email):
        return self.find_by_email(email) is not None

    def update_password(self, user_id, new_password):
        user = self.find_by_id(user_id)
        if not user:
            return False
        user["password"] = bcrypt.hashpw(new_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        self._put_item(user)
        return True

    def set_reset_token(self, email, token, expires_at):
        user = self.find_by_email(email)
        if not user:
            return False
        user["reset_token"] = token
        user["reset_token_expires"] = (expires_at.isoformat() + "Z") if expires_at else None
        self._put_item(user)
        return True

    def find_by_reset_token(self, token):
        for user in self._scan_all():
            if user.get("reset_token") == token:
                return self._post_process_user(user)
        return None

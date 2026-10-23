import json
import uuid
from datetime import datetime
from typing import Optional
from user_base import UserBase
from storage import storage, FileStorage

class User(UserBase):
    """
    Concrete implementation of UserBase for managing users.
    Persists data using FileStorage in db/users.json.
    """

    def __init__(self, file_storage: Optional[FileStorage] = None):
        self.storage = file_storage or storage

    def create_user(self, request: str) -> str:
        """
        Creates a new user adhering to the constraints.
        """
        try:
            data = json.loads(request)
        except Exception as e:
            raise ValueError(f"Invalid JSON format: {e}")

        if not isinstance(data, dict):
            raise ValueError("Request body must be a JSON object")

        name = data.get("name")
        display_name = data.get("display_name")

        if not name or not isinstance(name, str):
            raise ValueError("Field 'name' is required and must be a non-empty string")
        if not display_name or not isinstance(display_name, str):
            raise ValueError("Field 'display_name' is required and must be a non-empty string")

        if len(name) > 64:
            raise ValueError(f"User name exceeds maximum length of 64 characters (got {len(name)})")
        if len(display_name) > 64:
            raise ValueError(f"Display name exceeds maximum length of 64 characters (got {len(display_name)})")

        all_users = self.storage.get_all("users")
        for u in all_users.values():
            if u.get("name") == name:
                raise ValueError(f"User name '{name}' already exists")

        user_id = str(uuid.uuid4())
        creation_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        user_record = {
            "id": user_id,
            "name": name,
            "display_name": display_name,
            "creation_time": creation_time
        }

        self.storage.save("users", user_id, user_record)
        return json.dumps({"id": user_id})

    def list_users(self) -> str:
        """
        Lists all users.
        """
        all_users = self.storage.get_all("users")
        result = [
            {
                "name": u["name"],
                "display_name": u["display_name"],
                "creation_time": u["creation_time"]
            }
            for u in all_users.values()
        ]
        return json.dumps(result)

    def describe_user(self, request: str) -> str:
        """
        Describes a user by id.
        """
        try:
            data = json.loads(request)
        except Exception as e:
            raise ValueError(f"Invalid JSON format: {e}")

        user_id = data.get("id")
        if not user_id:
            raise ValueError("Field 'id' is required")

        user = self.storage.get_by_id("users", str(user_id))
        if not user:
            raise ValueError(f"User with id '{user_id}' does not exist")

        return json.dumps({
            "name": user["name"],
            "description": user.get("display_name", ""),
            "creation_time": user["creation_time"]
        })

    def update_user(self, request: str) -> str:
        """
        Updates user details.
        Constraints:
          - user name cannot be updated
          - name can be max 64 characters
          - display name can be max 128 characters
        """
        try:
            data = json.loads(request)
        except Exception as e:
            raise ValueError(f"Invalid JSON format: {e}")

        user_id = data.get("id")
        user_data = data.get("user")

        if not user_id:
            raise ValueError("Field 'id' is required")
        if not user_data or not isinstance(user_data, dict):
            raise ValueError("Field 'user' is required and must be an object")

        user = self.storage.get_by_id("users", str(user_id))
        if not user:
            raise ValueError(f"User with id '{user_id}' does not exist")

        new_name = user_data.get("name")
        new_display_name = user_data.get("display_name")

        if new_name is not None and new_name != user["name"]:
            raise ValueError("User name cannot be updated")
        if new_name is not None and len(new_name) > 64:
            raise ValueError(f"User name exceeds maximum length of 64 characters (got {len(new_name)})")

        if new_display_name is not None:
            if not isinstance(new_display_name, str):
                raise ValueError("Field 'display_name' must be a string")
            if len(new_display_name) > 128:
                raise ValueError(f"Display name exceeds maximum length of 128 characters (got {len(new_display_name)})")
            user["display_name"] = new_display_name

        self.storage.save("users", str(user_id), user)
        return json.dumps({"status": "success", "id": str(user_id)})

    def get_user_teams(self, request: str) -> str:
        """
        Retrieves all teams the user belongs to.
        """
        try:
            data = json.loads(request)
        except Exception as e:
            raise ValueError(f"Invalid JSON format: {e}")

        user_id = str(data.get("id", ""))
        if not user_id:
            raise ValueError("Field 'id' is required")

        user = self.storage.get_by_id("users", user_id)
        if not user:
            raise ValueError(f"User with id '{user_id}' does not exist")

        all_teams = self.storage.get_all("teams")
        user_teams = []
        for team in all_teams.values():
            members = team.get("users", [])
            admin = team.get("admin")
            if user_id in members or user_id == admin:
                user_teams.append({
                    "name": team["name"],
                    "description": team.get("description", ""),
                    "creation_time": team.get("creation_time", "")
                })

        return json.dumps(user_teams)

# Alias for flexible importing
UserManager = User

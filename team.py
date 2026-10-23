import json
import uuid
from datetime import datetime
from typing import Optional
from team_base import TeamBase
from storage import storage, FileStorage

class Team(TeamBase):
    """
    Concrete implementation of TeamBase for managing teams.
    Persists data using FileStorage in db/teams.json.
    """

    def __init__(self, file_storage: Optional[FileStorage] = None):
        self.storage = file_storage or storage

    def create_team(self, request: str) -> str:
        """
        Creates a new team.
        Constraints:
          - Team name must be unique
          - Name can be max 64 characters
          - Description can be max 128 characters
          - Admin user must exist
        """
        try:
            data = json.loads(request)
        except Exception as e:
            raise ValueError(f"Invalid JSON format: {e}")

        if not isinstance(data, dict):
            raise ValueError("Request body must be a JSON object")

        name = data.get("name")
        description = data.get("description", "")
        admin = data.get("admin")

        if not name or not isinstance(name, str):
            raise ValueError("Field 'name' is required and must be a non-empty string")
        if not admin or not isinstance(admin, str):
            raise ValueError("Field 'admin' is required and must be a user ID")

        if len(name) > 64:
            raise ValueError(f"Team name exceeds maximum length of 64 characters (got {len(name)})")
        if len(description) > 128:
            raise ValueError(f"Team description exceeds maximum length of 128 characters (got {len(description)})")

        # Verify admin exists
        admin_user = self.storage.get_by_id("users", admin)
        if not admin_user:
            raise ValueError(f"Admin user with id '{admin}' does not exist")

        # Check unique team name
        all_teams = self.storage.get_all("teams")
        for t in all_teams.values():
            if t.get("name") == name:
                raise ValueError(f"Team name '{name}' already exists")

        team_id = str(uuid.uuid4())
        creation_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        team_record = {
            "id": team_id,
            "name": name,
            "description": description,
            "creation_time": creation_time,
            "admin": admin,
            "users": [admin]  # Admin is added as an initial team member
        }

        self.storage.save("teams", team_id, team_record)
        return json.dumps({"id": team_id})

    def list_teams(self) -> str:
        """
        Lists all teams.
        """
        all_teams = self.storage.get_all("teams")
        result = [
            {
                "name": t["name"],
                "description": t.get("description", ""),
                "creation_time": t.get("creation_time", ""),
                "admin": t.get("admin", "")
            }
            for t in all_teams.values()
        ]
        return json.dumps(result)

    def describe_team(self, request: str) -> str:
        """
        Describes a team by id.
        """
        try:
            data = json.loads(request)
        except Exception as e:
            raise ValueError(f"Invalid JSON format: {e}")

        team_id = str(data.get("id", ""))
        if not team_id:
            raise ValueError("Field 'id' is required")

        team = self.storage.get_by_id("teams", team_id)
        if not team:
            raise ValueError(f"Team with id '{team_id}' does not exist")

        return json.dumps({
            "name": team["name"],
            "description": team.get("description", ""),
            "creation_time": team.get("creation_time", ""),
            "admin": team.get("admin", "")
        })

    def update_team(self, request: str) -> str:
        """
        Updates team details.
        Constraints:
          - Team name must be unique
          - Name can be max 64 characters
          - Description can be max 128 characters
        """
        try:
            data = json.loads(request)
        except Exception as e:
            raise ValueError(f"Invalid JSON format: {e}")

        team_id = str(data.get("id", ""))
        team_data = data.get("team")

        if not team_id:
            raise ValueError("Field 'id' is required")
        if not team_data or not isinstance(team_data, dict):
            raise ValueError("Field 'team' is required and must be an object")

        team = self.storage.get_by_id("teams", team_id)
        if not team:
            raise ValueError(f"Team with id '{team_id}' does not exist")

        new_name = team_data.get("name")
        new_description = team_data.get("description")
        new_admin = team_data.get("admin")

        if new_name is not None:
            if not isinstance(new_name, str) or not new_name.strip():
                raise ValueError("Team name must be a non-empty string")
            if len(new_name) > 64:
                raise ValueError(f"Team name exceeds maximum length of 64 characters (got {len(new_name)})")

            all_teams = self.storage.get_all("teams")
            for tid, t in all_teams.items():
                if tid != team_id and t.get("name") == new_name:
                    raise ValueError(f"Team name '{new_name}' already exists")
            team["name"] = new_name

        if new_description is not None:
            if not isinstance(new_description, str):
                raise ValueError("Description must be a string")
            if len(new_description) > 128:
                raise ValueError(f"Team description exceeds maximum length of 128 characters (got {len(new_description)})")
            team["description"] = new_description

        if new_admin is not None:
            admin_user = self.storage.get_by_id("users", str(new_admin))
            if not admin_user:
                raise ValueError(f"Admin user with id '{new_admin}' does not exist")
            team["admin"] = str(new_admin)
            if str(new_admin) not in team.get("users", []):
                if len(team.get("users", [])) >= 50:
                    raise ValueError("Adding new admin exceeds team capacity limit of 50 users")
                team["users"].append(str(new_admin))

        self.storage.save("teams", team_id, team)
        return json.dumps({"status": "success", "id": team_id})

    def add_users_to_team(self, request: str):
        """
        Adds users to a team.
        Constraints:
          - Cap the max users that can be added to 50
        """
        try:
            data = json.loads(request)
        except Exception as e:
            raise ValueError(f"Invalid JSON format: {e}")

        team_id = str(data.get("id", ""))
        users_to_add = data.get("users")

        if not team_id:
            raise ValueError("Field 'id' is required")
        if users_to_add is None or not isinstance(users_to_add, list):
            raise ValueError("Field 'users' is required and must be a list of user IDs")
        if len(users_to_add) > 50:
            raise ValueError(f"Cannot add more than 50 users in a single request (got {len(users_to_add)})")

        team = self.storage.get_by_id("teams", team_id)
        if not team:
            raise ValueError(f"Team with id '{team_id}' does not exist")

        # Verify all users exist
        for u_id in users_to_add:
            if not self.storage.get_by_id("users", str(u_id)):
                raise ValueError(f"User with id '{u_id}' does not exist")

        current_users = list(team.get("users", []))
        for u_id in users_to_add:
            u_str = str(u_id)
            if u_str not in current_users:
                current_users.append(u_str)

        if len(current_users) > 50:
            raise ValueError(f"Adding these users exceeds the team limit of 50 users (total: {len(current_users)})")

        team["users"] = current_users
        self.storage.save("teams", team_id, team)
        return json.dumps({"status": "success"})

    def remove_users_from_team(self, request: str):
        """
        Removes users from a team.
        """
        try:
            data = json.loads(request)
        except Exception as e:
            raise ValueError(f"Invalid JSON format: {e}")

        team_id = str(data.get("id", ""))
        users_to_remove = data.get("users")

        if not team_id:
            raise ValueError("Field 'id' is required")
        if users_to_remove is None or not isinstance(users_to_remove, list):
            raise ValueError("Field 'users' is required and must be a list of user IDs")

        team = self.storage.get_by_id("teams", team_id)
        if not team:
            raise ValueError(f"Team with id '{team_id}' does not exist")

        current_users = list(team.get("users", []))
        for u_id in users_to_remove:
            u_str = str(u_id)
            if u_str not in current_users:
                raise ValueError(f"User with id '{u_str}' is not in team '{team_id}'")
            current_users.remove(u_str)

        team["users"] = current_users
        self.storage.save("teams", team_id, team)
        return json.dumps({"status": "success"})

    def list_team_users(self, request: str):
        """
        Lists users of a team.
        """
        try:
            data = json.loads(request)
        except Exception as e:
            raise ValueError(f"Invalid JSON format: {e}")

        team_id = str(data.get("id", ""))
        if not team_id:
            raise ValueError("Field 'id' is required")

        team = self.storage.get_by_id("teams", team_id)
        if not team:
            raise ValueError(f"Team with id '{team_id}' does not exist")

        result = []
        for u_id in team.get("users", []):
            user = self.storage.get_by_id("users", str(u_id))
            if user:
                result.append({
                    "id": user["id"],
                    "name": user["name"],
                    "display_name": user.get("display_name", "")
                })

        return json.dumps(result)

# Alias for flexible importing
TeamManager = Team

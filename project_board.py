import json
import os
import uuid
from datetime import datetime
from typing import Optional
from project_board_base import ProjectBoardBase
from storage import storage, FileStorage

class ProjectBoard(ProjectBoardBase):
    """
    Concrete implementation of ProjectBoardBase for managing project boards and tasks.
    Persists data using FileStorage in db/boards.json and db/tasks.json.
    """

    def __init__(self, file_storage: Optional[FileStorage] = None, out_dir: Optional[str] = None):
        self.storage = file_storage or storage
        if out_dir is None:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            self.out_dir = os.path.join(base_dir, "out")
        else:
            self.out_dir = out_dir
        os.makedirs(self.out_dir, exist_ok=True)

    def create_board(self, request: str) -> str:
        """
        Creates a new project board.
        Constraints:
          - Board name must be unique for a team
          - Board name can be max 64 characters
          - Description can be max 128 characters
          - Team must exist
        """
        try:
            data = json.loads(request)
        except Exception as e:
            raise ValueError(f"Invalid JSON format: {e}")

        if not isinstance(data, dict):
            raise ValueError("Request body must be a JSON object")

        name = data.get("name")
        description = data.get("description", "")
        team_id = data.get("team_id")
        creation_time = data.get("creation_time") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if not name or not isinstance(name, str):
            raise ValueError("Field 'name' is required and must be a non-empty string")
        if not team_id or not isinstance(team_id, str):
            raise ValueError("Field 'team_id' is required and must be a team ID")

        if len(name) > 64:
            raise ValueError(f"Board name exceeds maximum length of 64 characters (got {len(name)})")
        if len(description) > 128:
            raise ValueError(f"Board description exceeds maximum length of 128 characters (got {len(description)})")

        # Verify team exists
        team = self.storage.get_by_id("teams", str(team_id))
        if not team:
            raise ValueError(f"Team with id '{team_id}' does not exist")

        # Verify board name is unique for the team
        all_boards = self.storage.get_all("boards")
        for b in all_boards.values():
            if str(b.get("team_id")) == str(team_id) and b.get("name") == name:
                raise ValueError(f"Board with name '{name}' already exists for team '{team_id}'")

        board_id = str(uuid.uuid4())
        board_record = {
            "id": board_id,
            "name": name,
            "description": description,
            "team_id": str(team_id),
            "creation_time": creation_time,
            "status": "OPEN",
            "end_time": None
        }

        self.storage.save("boards", board_id, board_record)
        return json.dumps({"id": board_id})

    def close_board(self, request: str) -> str:
        """
        Closes a board.
        Constraints:
          - Set the board status to CLOSED and record the end_time date:time
          - You can only close boards with all tasks marked as COMPLETE
        """
        try:
            data = json.loads(request)
        except Exception as e:
            raise ValueError(f"Invalid JSON format: {e}")

        board_id = str(data.get("id", ""))
        if not board_id:
            raise ValueError("Field 'id' is required")

        board = self.storage.get_by_id("boards", board_id)
        if not board:
            raise ValueError(f"Board with id '{board_id}' does not exist")

        if board.get("status") == "CLOSED":
            raise ValueError(f"Board '{board_id}' is already CLOSED")

        # Verify all tasks are COMPLETE
        all_tasks = self.storage.get_all("tasks")
        for t in all_tasks.values():
            if str(t.get("board_id")) == board_id:
                if t.get("status") != "COMPLETE":
                    raise ValueError(
                        f"Cannot close board '{board_id}': task '{t.get('title')}' is still in status '{t.get('status')}'"
                    )

        end_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        board["status"] = "CLOSED"
        board["end_time"] = end_time

        self.storage.save("boards", board_id, board)
        return json.dumps({"id": board_id, "status": "CLOSED", "end_time": end_time})

    def add_task(self, request: str) -> str:
        """
        Adds a task to a board.
        Constraints:
          - Task title must be unique for a board
          - Title name can be max 64 characters
          - Description can be max 128 characters
          - Can only add task to an OPEN board
          - User must exist
        """
        try:
            data = json.loads(request)
        except Exception as e:
            raise ValueError(f"Invalid JSON format: {e}")

        if not isinstance(data, dict):
            raise ValueError("Request body must be a JSON object")

        title = data.get("title")
        description = data.get("description", "")
        user_id = data.get("user_id")
        creation_time = data.get("creation_time") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        board_id = data.get("board_id") or data.get("id")

        if not board_id:
            raise ValueError("Field 'board_id' is required to associate task with a board")
        board_id = str(board_id)

        board = self.storage.get_by_id("boards", board_id)
        if not board:
            raise ValueError(f"Board with id '{board_id}' does not exist")

        if board.get("status") != "OPEN":
            raise ValueError(f"Cannot add task: Board '{board_id}' is not OPEN (status: {board.get('status')})")

        if not title or not isinstance(title, str):
            raise ValueError("Field 'title' is required and must be a non-empty string")
        if not user_id or not isinstance(user_id, str):
            raise ValueError("Field 'user_id' is required and must be a user ID")

        if len(title) > 64:
            raise ValueError(f"Task title exceeds maximum length of 64 characters (got {len(title)})")
        if len(description) > 128:
            raise ValueError(f"Task description exceeds maximum length of 128 characters (got {len(description)})")

        # Verify user exists
        user = self.storage.get_by_id("users", str(user_id))
        if not user:
            raise ValueError(f"User with id '{user_id}' does not exist")

        # Check unique task title for this board
        all_tasks = self.storage.get_all("tasks")
        for t in all_tasks.values():
            if str(t.get("board_id")) == board_id and t.get("title") == title:
                raise ValueError(f"Task with title '{title}' already exists on board '{board_id}'")

        task_id = str(uuid.uuid4())
        task_record = {
            "id": task_id,
            "board_id": board_id,
            "title": title,
            "description": description,
            "user_id": str(user_id),
            "creation_time": creation_time,
            "status": "OPEN"
        }

        self.storage.save("tasks", task_id, task_record)
        return json.dumps({"id": task_id})

    def update_task_status(self, request: str):
        """
        Updates task status.
        Status must be one of: OPEN, IN_PROGRESS, COMPLETE
        """
        try:
            data = json.loads(request)
        except Exception as e:
            raise ValueError(f"Invalid JSON format: {e}")

        task_id = str(data.get("id", ""))
        status = data.get("status")

        if not task_id:
            raise ValueError("Field 'id' is required")

        valid_statuses = {"OPEN", "IN_PROGRESS", "COMPLETE"}
        if not status or status.upper() not in valid_statuses:
            raise ValueError(f"Invalid status '{status}'. Must be one of: {', '.join(valid_statuses)}")

        task = self.storage.get_by_id("tasks", task_id)
        if not task:
            raise ValueError(f"Task with id '{task_id}' does not exist")

        board = self.storage.get_by_id("boards", str(task.get("board_id")))
        if board and board.get("status") == "CLOSED":
            raise ValueError(f"Cannot update task '{task_id}': board '{task.get('board_id')}' is already CLOSED")

        task["status"] = status.upper()
        self.storage.save("tasks", task_id, task)
        return json.dumps({"status": "success", "id": task_id, "new_status": task["status"]})

    def list_boards(self, request: str) -> str:
        """
        Lists all open boards for a team.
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

        all_boards = self.storage.get_all("boards")
        open_boards = [
            {
                "id": b["id"],
                "name": b["name"]
            }
            for b in all_boards.values()
            if str(b.get("team_id")) == team_id and b.get("status") == "OPEN"
        ]

        return json.dumps(open_boards)

    def export_board(self, request: str) -> str:
        """
        Exports a presentable view of the board and its tasks into a text file in out/.
        """
        try:
            data = json.loads(request)
        except Exception as e:
            raise ValueError(f"Invalid JSON format: {e}")

        board_id = str(data.get("id", ""))
        if not board_id:
            raise ValueError("Field 'id' is required")

        board = self.storage.get_by_id("boards", board_id)
        if not board:
            raise ValueError(f"Board with id '{board_id}' does not exist")

        team = self.storage.get_by_id("teams", str(board.get("team_id")))
        team_name = team.get("name", "Unknown Team") if team else "Unknown Team"

        all_tasks = self.storage.get_all("tasks")
        board_tasks = [t for t in all_tasks.values() if str(t.get("board_id")) == board_id]

        # Counts
        open_count = sum(1 for t in board_tasks if t.get("status") == "OPEN")
        in_prog_count = sum(1 for t in board_tasks if t.get("status") == "IN_PROGRESS")
        complete_count = sum(1 for t in board_tasks if t.get("status") == "COMPLETE")

        out_filename = f"board_{board_id}.txt"
        out_filepath = os.path.join(self.out_dir, out_filename)

        lines = [
            "=" * 80,
            "PROJECT BOARD REPORT".center(80),
            "=" * 80,
            f"Board ID      : {board['id']}",
            f"Board Name    : {board['name']}",
            f"Description   : {board.get('description', '')}",
            f"Team          : {team_name} (ID: {board.get('team_id')})",
            f"Status        : {board.get('status')}",
            f"Created At    : {board.get('creation_time')}",
            f"Closed At     : {board.get('end_time') or 'N/A'}",
            f"Total Tasks   : {len(board_tasks)} [OPEN: {open_count} | IN_PROGRESS: {in_prog_count} | COMPLETE: {complete_count}]",
            "-" * 80,
            "TASKS LIST".center(80),
            "-" * 80,
            f"{'Title':<25} | {'Status':<12} | {'Assigned User':<18} | {'Created At':<19}",
            "-" * 80,
        ]

        if not board_tasks:
            lines.append("No tasks found on this board.")
        else:
            for t in board_tasks:
                user = self.storage.get_by_id("users", str(t.get("user_id")))
                user_name = user.get("name", t.get("user_id")) if user else t.get("user_id", "")
                title_clipped = (t.get("title", "")[:22] + "...") if len(t.get("title", "")) > 25 else t.get("title", "")
                user_clipped = (user_name[:15] + "...") if len(user_name) > 18 else user_name
                lines.append(f"{title_clipped:<25} | {t.get('status', ''):<12} | {user_clipped:<18} | {t.get('creation_time', ''):<19}")

        lines.extend([
            "-" * 80,
            "TASK DETAILS & DESCRIPTIONS:",
            "-" * 80,
        ])

        if not board_tasks:
            lines.append("No task details available.")
        else:
            for idx, t in enumerate(board_tasks, 1):
                user = self.storage.get_by_id("users", str(t.get("user_id")))
                user_display = f"{user.get('display_name')} (@{user.get('name')})" if user else t.get("user_id")
                lines.append(f"[{idx}] {t.get('title')}")
                lines.append(f"    Status     : {t.get('status')}")
                lines.append(f"    Assigned To: {user_display}")
                lines.append(f"    Description: {t.get('description') or 'None'}")
                lines.append(f"    Created At : {t.get('creation_time')}")
                lines.append("")

        lines.append("=" * 80)

        with open(out_filepath, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")

        return json.dumps({"out_file": out_filename})

# Alias for flexible importing
ProjectBoardManager = ProjectBoard

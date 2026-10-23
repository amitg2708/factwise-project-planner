import json
import os
import threading
from typing import Any, Dict, Optional

class FileStorage:
    """
    Thread-safe, atomic local file storage implementation.
    Persists data as JSON files inside the db directory.
    """
    _instance = None
    _lock = threading.Lock()

    def __init__(self, db_dir: Optional[str] = None):
        if db_dir is None:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            self.db_dir = os.path.join(base_dir, "db")
        else:
            self.db_dir = db_dir

        os.makedirs(self.db_dir, exist_ok=True)
        self._file_locks = {
            "users": threading.Lock(),
            "teams": threading.Lock(),
            "boards": threading.Lock(),
            "tasks": threading.Lock(),
        }

    def _get_file_path(self, entity: str) -> str:
        return os.path.join(self.db_dir, f"{entity}.json")

    def _get_lock(self, entity: str) -> threading.Lock:
        if entity not in self._file_locks:
            with self._lock:
                if entity not in self._file_locks:
                    self._file_locks[entity] = threading.Lock()
        return self._file_locks[entity]

    def get_all(self, entity: str) -> Dict[str, Dict[str, Any]]:
        lock = self._get_lock(entity)
        file_path = self._get_file_path(entity)
        with lock:
            if not os.path.exists(file_path):
                return {}
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                    if not content:
                        return {}
                    return json.loads(content)
            except Exception:
                return {}

    def get_by_id(self, entity: str, entity_id: str) -> Optional[Dict[str, Any]]:
        data = self.get_all(entity)
        return data.get(str(entity_id))

    def save(self, entity: str, entity_id: str, record: Dict[str, Any]) -> None:
        lock = self._get_lock(entity)
        file_path = self._get_file_path(entity)
        with lock:
            data = {}
            if os.path.exists(file_path):
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = f.read().strip()
                        if content:
                            data = json.loads(content)
                except Exception:
                    data = {}

            data[str(entity_id)] = record

            temp_path = f"{file_path}.tmp"
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            os.replace(temp_path, file_path)

    def delete(self, entity: str, entity_id: str) -> bool:
        lock = self._get_lock(entity)
        file_path = self._get_file_path(entity)
        with lock:
            if not os.path.exists(file_path):
                return False
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                    data = json.loads(content) if content else {}
            except Exception:
                return False

            if str(entity_id) in data:
                del data[str(entity_id)]
                temp_path = f"{file_path}.tmp"
                with open(temp_path, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
                os.replace(temp_path, file_path)
                return True
            return False

    def clear(self, entity: Optional[str] = None) -> None:
        if entity:
            lock = self._get_lock(entity)
            file_path = self._get_file_path(entity)
            with lock:
                if os.path.exists(file_path):
                    os.remove(file_path)
        else:
            for ent in ["users", "teams", "boards", "tasks"]:
                self.clear(ent)

# Default singleton instance for application usage
storage = FileStorage()

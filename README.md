# Team Project Planner Tool

A lightweight, modular team project planner built in Python with **Django**, providing core APIs for managing users, teams, project boards, and tasks.

---

## 1. Project Overview

This tool implements concrete implementations extending the provided base interface classes:
- **`User`** (`user.py`): Extends `UserBase` to manage user registration, listing, describing, profile updates, and retrieving teams.
- **`Team`** (`team.py`): Extends `TeamBase` to manage team creation, member management (up to 50 members), admin assignments, and team queries.
- **`ProjectBoard`** (`project_board.py`): Extends `ProjectBoardBase` to manage board lifecycles, task additions, status transitions (`OPEN`, `IN_PROGRESS`, `COMPLETE`), board closure validations, and formatted text exports into `out/`.
- **`project_planner`** (Django): Provides HTTP REST endpoints mapping directly to the core service APIs.

---

## 2. Architecture & Design Decisions

### A. Local File Storage Persistence
- Data is persisted locally within the **`db/`** directory using clean JSON files:
  - `db/users.json`
  - `db/teams.json`
  - `db/boards.json`
  - `db/tasks.json`
- **Thread Safety**: Uses fine-grained thread locks per entity to ensure safe concurrent operations.
- **Atomic Writes**: Writes changes to `.tmp` files and swaps them via `os.replace` to prevent data corruption during crashes or interrupts.
- **Zero Overhead**: Does not require any external database server setup or manual migrations to run.

### B. Dual Interface Support
- **Direct Python Class Import**: Classes can be imported directly (`from user import User`, `from team import Team`, `from project_board import ProjectBoard`, or `from factwise_python import ...`), taking and returning JSON strings as specified in the base class definitions.
- **Django Web API**: Built with Django views (`project_planner/views.py`) and URLs (`project_planner/urls.py`) exposing standard HTTP endpoints.

### C. Creative Board Export
- Exports boards to `out/board_<board_id>.txt` with a visual ASCII table layout displaying:
  - Board metadata (ID, Name, Description, Team, Status, Timestamps)
  - Aggregate status counts (`OPEN`, `IN_PROGRESS`, `COMPLETE`)
  - Formatted tabular task summary
  - Detailed task section with descriptions and assigned users.

---

## 3. Assumptions & Rationale

1. **`add_task` Board Association**:
   - The docstring in `project_board_base.py` for `add_task` omitted the target board identifier. We support `board_id` (or `id`) in the request JSON to associate each task with its respective board.
2. **User `describe_user` Schema**:
   - The method docstring specifies returning `"description"`. We map the user's `display_name` to `"description"`.
3. **Closing a Board with No Tasks**:
   - If a board has no tasks, it is considered vacuously complete and can be closed. If tasks exist, all must be `COMPLETE`.
4. **Team Capacity Limit**:
   - Capped at a maximum of 50 unique users per team (including admin).
5. **Name Immutability**:
   - In accordance with the constraints, user names cannot be updated after creation.

---

## 4. Setup and Execution

### Requirements
- Python 3.10+
- Django (`django>=5.0`)

Install dependencies:
```bash
pip install -r requirements.txt
```

### Running Tests
Execute the comprehensive test suite (27 unit & integration tests):

```bash
# Using Python's standard unittest runner
python -m unittest tests.py

# Or using Django's test runner
python manage.py test
```

### Running the Django Server
```bash
python manage.py runserver
```

Endpoints will be available under `/api/...`:
- Users: `/api/users/create/`, `/api/users/list/`, `/api/users/describe/`, `/api/users/update/`, `/api/users/teams/`
- Teams: `/api/teams/create/`, `/api/teams/list/`, `/api/teams/describe/`, `/api/teams/update/`, `/api/teams/add_users/`, `/api/teams/remove_users/`, `/api/teams/users/`
- Boards: `/api/boards/create/`, `/api/boards/close/`, `/api/boards/add_task/`, `/api/boards/update_task_status/`, `/api/boards/list/`, `/api/boards/export/`

### Creating Submission Zip
Per the problem statement, db files and imported libraries are excluded:
```bash
python -c "import zipfile, os; z = zipfile.ZipFile('../factwise-python-submission.zip', 'w', zipfile.ZIP_DEFLATED); [z.write(os.path.join(root, f), os.path.relpath(os.path.join(root, f), '.')) for root, dirs, files in os.walk('.') for f in files if not any(x in root.replace('\\\\', '/') for x in ['__pycache__', '.git', 'db', 'out']) and not f.endswith(('.pyc', '.tmp'))]; z.close(); print('Created submission zip successfully.')"
```

---

## 5. File Structure
```
factwise-python/
├── db/                     # Local JSON storage directory (empty on submission)
├── out/                    # Exported board reports directory
├── project_planner/        # Django project configuration & API views
│   ├── settings.py
│   ├── urls.py
│   ├── views.py
│   ├── wsgi.py
│   └── asgi.py
├── storage.py              # Thread-safe atomic file storage manager
├── user.py                 # Concrete User class extending UserBase
├── user_base.py            # Base abstract class for Users
├── team.py                 # Concrete Team class extending TeamBase
├── team_base.py            # Base abstract class for Teams
├── project_board.py        # Concrete ProjectBoard class extending ProjectBoardBase
├── project_board_base.py   # Base abstract class for Project Boards
├── tests.py                # Comprehensive test suite covering all constraints
├── requirements.txt        # Project dependencies (Django)
├── manage.py               # Django management script
├── .gitignore              # Git ignore configuration
└── README.md               # Project documentation
```

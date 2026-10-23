import os
import json
import uuid
import shutil
import tempfile
import unittest

from storage import FileStorage
from user import User
from team import Team
from project_board import ProjectBoard

class TestProjectPlanner(unittest.TestCase):
    def setUp(self):
        # Create an isolated temporary directory for test storage and output
        self.test_dir = tempfile.mkdtemp()
        self.test_db_dir = os.path.join(self.test_dir, "db")
        self.test_out_dir = os.path.join(self.test_dir, "out")
        os.makedirs(self.test_db_dir, exist_ok=True)
        os.makedirs(self.test_out_dir, exist_ok=True)

        self.storage = FileStorage(db_dir=self.test_db_dir)
        self.user_client = User(file_storage=self.storage)
        self.team_client = Team(file_storage=self.storage)
        self.board_client = ProjectBoard(file_storage=self.storage, out_dir=self.test_out_dir)

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    # -------------------------------------------------------------
    # User Tests
    # -------------------------------------------------------------
    def test_create_user_success(self):
        req = json.dumps({"name": "alice", "display_name": "Alice Wonder"})
        res = self.user_client.create_user(req)
        res_data = json.loads(res)
        self.assertIn("id", res_data)

        # Check in storage
        user = self.storage.get_by_id("users", res_data["id"])
        self.assertIsNotNone(user)
        self.assertEqual(user["name"], "alice")
        self.assertEqual(user["display_name"], "Alice Wonder")

    def test_create_user_duplicate_name(self):
        req = json.dumps({"name": "alice", "display_name": "Alice Wonder"})
        self.user_client.create_user(req)
        with self.assertRaises(ValueError):
            self.user_client.create_user(req)

    def test_create_user_name_too_long(self):
        long_name = "a" * 65
        req = json.dumps({"name": long_name, "display_name": "Alice"})
        with self.assertRaises(ValueError):
            self.user_client.create_user(req)

    def test_create_user_display_name_too_long(self):
        long_display = "a" * 65
        req = json.dumps({"name": "alice", "display_name": long_display})
        with self.assertRaises(ValueError):
            self.user_client.create_user(req)

    def test_list_users(self):
        self.user_client.create_user(json.dumps({"name": "user1", "display_name": "User One"}))
        self.user_client.create_user(json.dumps({"name": "user2", "display_name": "User Two"}))
        res = json.loads(self.user_client.list_users())
        self.assertEqual(len(res), 2)
        names = [u["name"] for u in res]
        self.assertIn("user1", names)
        self.assertIn("user2", names)

    def test_describe_user(self):
        created = json.loads(self.user_client.create_user(json.dumps({"name": "bob", "display_name": "Bob Builder"})))
        desc = json.loads(self.user_client.describe_user(json.dumps({"id": created["id"]})))
        self.assertEqual(desc["name"], "bob")
        self.assertEqual(desc["description"], "Bob Builder")
        self.assertIn("creation_time", desc)

    def test_update_user_name_cannot_be_updated(self):
        created = json.loads(self.user_client.create_user(json.dumps({"name": "bob", "display_name": "Bob Builder"})))
        req = json.dumps({
            "id": created["id"],
            "user": {
                "name": "bob_new",
                "display_name": "Bob New"
            }
        })
        with self.assertRaises(ValueError):
            self.user_client.update_user(req)

    def test_update_user_display_name_success(self):
        created = json.loads(self.user_client.create_user(json.dumps({"name": "bob", "display_name": "Bob Builder"})))
        new_display = "B" * 128
        req = json.dumps({
            "id": created["id"],
            "user": {
                "name": "bob",
                "display_name": new_display
            }
        })
        self.user_client.update_user(req)
        desc = json.loads(self.user_client.describe_user(json.dumps({"id": created["id"]})))
        self.assertEqual(desc["description"], new_display)

    def test_update_user_display_name_exceeds_128(self):
        created = json.loads(self.user_client.create_user(json.dumps({"name": "bob", "display_name": "Bob Builder"})))
        too_long = "B" * 129
        req = json.dumps({
            "id": created["id"],
            "user": {
                "name": "bob",
                "display_name": too_long
            }
        })
        with self.assertRaises(ValueError):
            self.user_client.update_user(req)

    # -------------------------------------------------------------
    # Team Tests
    # -------------------------------------------------------------
    def test_create_team_success(self):
        u = json.loads(self.user_client.create_user(json.dumps({"name": "admin_u", "display_name": "Admin User"})))
        req = json.dumps({"name": "Alpha Team", "description": "Core dev team", "admin": u["id"]})
        res = json.loads(self.team_client.create_team(req))
        self.assertIn("id", res)

        team = self.storage.get_by_id("teams", res["id"])
        self.assertEqual(team["name"], "Alpha Team")
        self.assertEqual(team["admin"], u["id"])
        self.assertIn(u["id"], team["users"])

    def test_create_team_non_existent_admin(self):
        req = json.dumps({"name": "Alpha Team", "description": "Core dev team", "admin": "invalid_id"})
        with self.assertRaises(ValueError):
            self.team_client.create_team(req)

    def test_create_team_duplicate_name(self):
        u = json.loads(self.user_client.create_user(json.dumps({"name": "admin_u", "display_name": "Admin User"})))
        req = json.dumps({"name": "Alpha Team", "description": "Core dev team", "admin": u["id"]})
        self.team_client.create_team(req)
        with self.assertRaises(ValueError):
            self.team_client.create_team(req)

    def test_team_capacity_limit_50(self):
        u_admin = json.loads(self.user_client.create_user(json.dumps({"name": "admin", "display_name": "Admin"})))
        t = json.loads(self.team_client.create_team(json.dumps({"name": "LimitTeam", "description": "desc", "admin": u_admin["id"]})))

        # Create 49 more users (total 50 with admin)
        users = []
        for i in range(49):
            u = json.loads(self.user_client.create_user(json.dumps({"name": f"usr_{i}", "display_name": f"User {i}"})))
            users.append(u["id"])

        self.team_client.add_users_to_team(json.dumps({"id": t["id"], "users": users}))
        members = json.loads(self.team_client.list_team_users(json.dumps({"id": t["id"]})))
        self.assertEqual(len(members), 50)

        # 51st user should fail
        u_extra = json.loads(self.user_client.create_user(json.dumps({"name": "extra", "display_name": "Extra"})))
        with self.assertRaises(ValueError):
            self.team_client.add_users_to_team(json.dumps({"id": t["id"], "users": [u_extra["id"]]}))

    def test_remove_users_from_team(self):
        u_admin = json.loads(self.user_client.create_user(json.dumps({"name": "admin", "display_name": "Admin"})))
        u1 = json.loads(self.user_client.create_user(json.dumps({"name": "u1", "display_name": "User 1"})))
        t = json.loads(self.team_client.create_team(json.dumps({"name": "DevTeam", "description": "desc", "admin": u_admin["id"]})))

        self.team_client.add_users_to_team(json.dumps({"id": t["id"], "users": [u1["id"]]}))
        self.team_client.remove_users_from_team(json.dumps({"id": t["id"], "users": [u1["id"]]}))

        members = json.loads(self.team_client.list_team_users(json.dumps({"id": t["id"]})))
        member_ids = [m["id"] for m in members]
        self.assertNotIn(u1["id"], member_ids)

    def test_get_user_teams(self):
        u_admin = json.loads(self.user_client.create_user(json.dumps({"name": "admin", "display_name": "Admin"})))
        t1 = json.loads(self.team_client.create_team(json.dumps({"name": "Team 1", "description": "desc1", "admin": u_admin["id"]})))
        t2 = json.loads(self.team_client.create_team(json.dumps({"name": "Team 2", "description": "desc2", "admin": u_admin["id"]})))

        user_teams = json.loads(self.user_client.get_user_teams(json.dumps({"id": u_admin["id"]})))
        self.assertEqual(len(user_teams), 2)

    def test_list_teams(self):
        u = json.loads(self.user_client.create_user(json.dumps({"name": "admin_lt", "display_name": "Admin LT"})))
        self.team_client.create_team(json.dumps({"name": "Team Alpha", "description": "d1", "admin": u["id"]}))
        self.team_client.create_team(json.dumps({"name": "Team Beta", "description": "d2", "admin": u["id"]}))
        teams = json.loads(self.team_client.list_teams())
        self.assertEqual(len(teams), 2)
        names = [t["name"] for t in teams]
        self.assertIn("Team Alpha", names)
        self.assertIn("Team Beta", names)

    def test_describe_team(self):
        u = json.loads(self.user_client.create_user(json.dumps({"name": "admin_dt", "display_name": "Admin DT"})))
        t = json.loads(self.team_client.create_team(json.dumps({"name": "Team Desc", "description": "Description DT", "admin": u["id"]})))
        desc = json.loads(self.team_client.describe_team(json.dumps({"id": t["id"]})))
        self.assertEqual(desc["name"], "Team Desc")
        self.assertEqual(desc["description"], "Description DT")
        self.assertEqual(desc["admin"], u["id"])
        self.assertIn("creation_time", desc)

    def test_update_team(self):
        u1 = json.loads(self.user_client.create_user(json.dumps({"name": "admin_ut1", "display_name": "Admin 1"})))
        u2 = json.loads(self.user_client.create_user(json.dumps({"name": "admin_ut2", "display_name": "Admin 2"})))
        t = json.loads(self.team_client.create_team(json.dumps({"name": "Team Upd", "description": "Initial", "admin": u1["id"]})))
        
        # Update name and description
        self.team_client.update_team(json.dumps({
            "id": t["id"],
            "team": {
                "name": "Team Upd New",
                "description": "Updated Desc",
                "admin": u2["id"]
            }
        }))

        desc = json.loads(self.team_client.describe_team(json.dumps({"id": t["id"]})))
        self.assertEqual(desc["name"], "Team Upd New")
        self.assertEqual(desc["description"], "Updated Desc")
        self.assertEqual(desc["admin"], u2["id"])

    # -------------------------------------------------------------
    # Project Board & Tasks Tests
    # -------------------------------------------------------------
    def test_create_board_success(self):
        u = json.loads(self.user_client.create_user(json.dumps({"name": "admin", "display_name": "Admin"})))
        t = json.loads(self.team_client.create_team(json.dumps({"name": "Team A", "description": "desc", "admin": u["id"]})))
        b = json.loads(self.board_client.create_board(json.dumps({
            "name": "Sprint 1",
            "description": "First sprint",
            "team_id": t["id"]
        })))
        self.assertIn("id", b)

    def test_create_board_duplicate_name_same_team(self):
        u = json.loads(self.user_client.create_user(json.dumps({"name": "admin", "display_name": "Admin"})))
        t = json.loads(self.team_client.create_team(json.dumps({"name": "Team A", "description": "desc", "admin": u["id"]})))
        self.board_client.create_board(json.dumps({
            "name": "Sprint 1",
            "description": "First sprint",
            "team_id": t["id"]
        }))
        with self.assertRaises(ValueError):
            self.board_client.create_board(json.dumps({
                "name": "Sprint 1",
                "description": "Another sprint",
                "team_id": t["id"]
            }))

    def test_add_task_and_update_status(self):
        u = json.loads(self.user_client.create_user(json.dumps({"name": "dev", "display_name": "Dev"})))
        t = json.loads(self.team_client.create_team(json.dumps({"name": "Team B", "description": "desc", "admin": u["id"]})))
        b = json.loads(self.board_client.create_board(json.dumps({
            "name": "Sprint 2",
            "description": "Second sprint",
            "team_id": t["id"]
        })))

        task_res = json.loads(self.board_client.add_task(json.dumps({
            "board_id": b["id"],
            "title": "Build Auth",
            "description": "Implement authentication",
            "user_id": u["id"]
        })))
        self.assertIn("id", task_res)

        # Update status
        self.board_client.update_task_status(json.dumps({
            "id": task_res["id"],
            "status": "IN_PROGRESS"
        }))
        t_data = self.storage.get_by_id("tasks", task_res["id"])
        self.assertEqual(t_data["status"], "IN_PROGRESS")

    def test_close_board_requires_all_complete(self):
        u = json.loads(self.user_client.create_user(json.dumps({"name": "dev", "display_name": "Dev"})))
        t = json.loads(self.team_client.create_team(json.dumps({"name": "Team C", "description": "desc", "admin": u["id"]})))
        b = json.loads(self.board_client.create_board(json.dumps({
            "name": "Sprint 3",
            "description": "Sprint",
            "team_id": t["id"]
        })))

        task_res = json.loads(self.board_client.add_task(json.dumps({
            "board_id": b["id"],
            "title": "Task 1",
            "description": "desc",
            "user_id": u["id"]
        })))

        # Attempt closing board while task is OPEN -> should fail
        with self.assertRaises(ValueError):
            self.board_client.close_board(json.dumps({"id": b["id"]}))

        # Complete task
        self.board_client.update_task_status(json.dumps({
            "id": task_res["id"],
            "status": "COMPLETE"
        }))

        # Now closing should succeed
        close_res = json.loads(self.board_client.close_board(json.dumps({"id": b["id"]})))
        self.assertEqual(close_res["status"], "CLOSED")
        self.assertIn("end_time", close_res)

        # Adding task to closed board should fail
        with self.assertRaises(ValueError):
            self.board_client.add_task(json.dumps({
                "board_id": b["id"],
                "title": "Task 2",
                "description": "desc",
                "user_id": u["id"]
            }))

        # Updating task on closed board should fail
        with self.assertRaises(ValueError):
            self.board_client.update_task_status(json.dumps({
                "id": task_res["id"],
                "status": "OPEN"
            }))

    def test_list_open_boards(self):
        u = json.loads(self.user_client.create_user(json.dumps({"name": "dev", "display_name": "Dev"})))
        t = json.loads(self.team_client.create_team(json.dumps({"name": "Team D", "description": "desc", "admin": u["id"]})))
        b1 = json.loads(self.board_client.create_board(json.dumps({"name": "Board 1", "description": "d", "team_id": t["id"]})))
        b2 = json.loads(self.board_client.create_board(json.dumps({"name": "Board 2", "description": "d", "team_id": t["id"]})))

        # Close board 1
        self.board_client.close_board(json.dumps({"id": b1["id"]}))

        open_boards = json.loads(self.board_client.list_boards(json.dumps({"id": t["id"]})))
        self.assertEqual(len(open_boards), 1)
        self.assertEqual(open_boards[0]["id"], b2["id"])

    def test_export_board(self):
        u = json.loads(self.user_client.create_user(json.dumps({"name": "dev", "display_name": "Dev"})))
        t = json.loads(self.team_client.create_team(json.dumps({"name": "Team E", "description": "desc", "admin": u["id"]})))
        b = json.loads(self.board_client.create_board(json.dumps({"name": "Board Export", "description": "Export test", "team_id": t["id"]})))
        self.board_client.add_task(json.dumps({"board_id": b["id"], "title": "Doc write", "description": "Writing docs", "user_id": u["id"]}))

        export_res = json.loads(self.board_client.export_board(json.dumps({"id": b["id"]})))
        self.assertIn("out_file", export_res)
        out_path = os.path.join(self.test_out_dir, export_res["out_file"])
        self.assertTrue(os.path.exists(out_path))

        with open(out_path, "r", encoding="utf-8") as f:
            content = f.read()
        self.assertIn("PROJECT BOARD REPORT", content)
        self.assertIn("Board Export", content)
        self.assertIn("Doc write", content)

class TestDjangoEndpoints(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import os
        import django
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", "project_planner.settings")
        django.setup()
        from django.test import Client
        cls.client = Client()

        # Isolate default storage to temporary directory so tests don't leave db files in repo
        from storage import storage
        cls.test_dir = tempfile.mkdtemp()
        cls.test_db_dir = os.path.join(cls.test_dir, "db")
        os.makedirs(cls.test_db_dir, exist_ok=True)
        cls.orig_db_dir = storage.db_dir
        storage.db_dir = cls.test_db_dir

    @classmethod
    def tearDownClass(cls):
        from storage import storage
        storage.db_dir = cls.orig_db_dir
        shutil.rmtree(cls.test_dir, ignore_errors=True)

    def test_http_user_flow(self):
        uname = f"http_u_{uuid.uuid4().hex[:8]}"
        # Create user via HTTP POST
        res = self.client.post(
            "/api/users/create/",
            data=json.dumps({"name": uname, "display_name": "HTTP User"}),
            content_type="application/json"
        )
        self.assertEqual(res.status_code, 201)
        user_id = res.json()["id"]

        # List users via HTTP GET
        res = self.client.get("/api/users/list/")
        self.assertEqual(res.status_code, 200)

        # Describe user via HTTP POST
        res = self.client.post(
            "/api/users/describe/",
            data=json.dumps({"id": user_id}),
            content_type="application/json"
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["name"], uname)

    def test_http_team_flow(self):
        # Create user for admin
        uname = f"http_admin_{uuid.uuid4().hex[:8]}"
        res = self.client.post(
            "/api/users/create/",
            data=json.dumps({"name": uname, "display_name": "HTTP Admin"}),
            content_type="application/json"
        )
        self.assertEqual(res.status_code, 201)
        user_id = res.json()["id"]

        # Create team via HTTP POST
        tname = f"HTTP Team {uuid.uuid4().hex[:6]}"
        res = self.client.post(
            "/api/teams/create/",
            data=json.dumps({"name": tname, "description": "HTTP team desc", "admin": user_id}),
            content_type="application/json"
        )
        self.assertEqual(res.status_code, 201)
        team_id = res.json()["id"]

        # List teams via HTTP GET
        res = self.client.get("/api/teams/list/")
        self.assertEqual(res.status_code, 200)

        # Describe team via HTTP POST
        res = self.client.post(
            "/api/teams/describe/",
            data=json.dumps({"id": team_id}),
            content_type="application/json"
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["name"], tname)

    def test_http_board_flow(self):
        # Create user & team
        uname = f"http_board_u_{uuid.uuid4().hex[:8]}"
        u_res = self.client.post(
            "/api/users/create/",
            data=json.dumps({"name": uname, "display_name": "Board User"}),
            content_type="application/json"
        )
        uid = u_res.json()["id"]

        tname = f"HTTP Board Team {uuid.uuid4().hex[:6]}"
        t_res = self.client.post(
            "/api/teams/create/",
            data=json.dumps({"name": tname, "description": "Board team desc", "admin": uid}),
            content_type="application/json"
        )
        tid = t_res.json()["id"]

        # Create board via HTTP POST
        b_res = self.client.post(
            "/api/boards/create/",
            data=json.dumps({"name": "HTTP Board", "description": "desc", "team_id": tid}),
            content_type="application/json"
        )
        self.assertEqual(b_res.status_code, 201)
        bid = b_res.json()["id"]

        # Add task via HTTP POST
        t_add_res = self.client.post(
            "/api/boards/add_task/",
            data=json.dumps({"board_id": bid, "title": "HTTP Task", "description": "desc", "user_id": uid}),
            content_type="application/json"
        )
        self.assertEqual(t_add_res.status_code, 201)
        task_id = t_add_res.json()["id"]

        # Update task status
        res = self.client.post(
            "/api/boards/update_task_status/",
            data=json.dumps({"id": task_id, "status": "COMPLETE"}),
            content_type="application/json"
        )
        self.assertEqual(res.status_code, 200)

        # List open boards
        res = self.client.post(
            "/api/boards/list/",
            data=json.dumps({"id": tid}),
            content_type="application/json"
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()), 1)

if __name__ == "__main__":
    unittest.main()


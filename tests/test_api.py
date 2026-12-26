import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.app import activities, app


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.activities = patch.dict(
            activities,
            {
                "Chess Club": {
                    "description": "Chess",
                    "schedule": "Fridays",
                    "max_participants": 1,
                    "participants": ["alice@example.com"],
                },
                "Art Club": {
                    "description": "Art",
                    "schedule": "Mondays",
                    "max_participants": 2,
                    "participants": [],
                },
            },
            clear=True,
        )
        self.activities.start()
        self.addCleanup(self.activities.stop)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_root_redirects_to_index(self):
        response = self.client.get("/", follow_redirects=False)

        self.assertEqual(response.status_code, 307)
        self.assertEqual(response.headers["location"], "/static/index.html")

    def test_list_activities(self):
        response = self.client.get("/activities")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), activities)

    def test_signup_adds_participant(self):
        response = self.client.post(
            "/activities/Art%20Club/signup",
            params={"email": "bob@example.com"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(), {"message": "Signed up bob@example.com for Art Club"}
        )
        self.assertEqual(
            self.client.get("/activities").json()["Art Club"]["participants"],
            ["bob@example.com"],
        )

    def test_signup_errors_do_not_change_participants(self):
        cases = [
            ("Unknown", "bob@example.com", 404, "Activity not found"),
            ("Chess%20Club", "alice@example.com", 400, "Student already signed up"),
            ("Chess%20Club", "bob@example.com", 400, "Activity is full"),
        ]

        for activity, email, status, detail in cases:
            with self.subTest(activity=activity, email=email):
                response = self.client.post(
                    f"/activities/{activity}/signup", params={"email": email}
                )
                self.assertEqual(response.status_code, status)
                self.assertEqual(response.json()["detail"], detail)
                self.assertEqual(
                    activities["Chess Club"]["participants"], ["alice@example.com"]
                )

    def test_signup_requires_email(self):
        response = self.client.post("/activities/Art%20Club/signup")

        self.assertEqual(response.status_code, 422)
        self.assertEqual(activities["Art Club"]["participants"], [])

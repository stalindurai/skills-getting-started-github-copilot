import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.app import activities, app


class UnregisterTests(unittest.TestCase):
    def setUp(self):
        self.activities = patch.dict(
            activities,
            {
                "Chess Club": {
                    "participants": ["alice+chess@example.com", "bob@example.com",
                                     "alice+chess@example.com"]
                },
                "Art Club": {"participants": ["alice+chess@example.com"]},
            },
            clear=True,
        )
        self.activities.start()
        self.addCleanup(self.activities.stop)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_unregister_removes_all_matching_entries_only_from_selected_activity(self):
        response = self.client.delete(
            "/activities/Chess%20Club/signup",
            params={"email": "alice+chess@example.com"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(activities["Chess Club"]["participants"], ["bob@example.com"])
        self.assertEqual(activities["Art Club"]["participants"], ["alice+chess@example.com"])
        self.assertEqual(self.client.get("/activities").json()["Chess Club"]["participants"],
                         ["bob@example.com"])

    def test_unknown_activity_or_participant_returns_404(self):
        for activity, email in [("Unknown", "bob@example.com"),
                                ("Chess%20Club", "unknown@example.com")]:
            with self.subTest(activity=activity):
                response = self.client.delete(
                    f"/activities/{activity}/signup", params={"email": email}
                )
                self.assertEqual(response.status_code, 404)
        self.assertEqual(len(activities["Chess Club"]["participants"]), 3)

    def test_missing_email_returns_422(self):
        response = self.client.delete("/activities/Chess%20Club/signup")
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()

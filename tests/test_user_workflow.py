"""Acceptance automation for the documented web todo workflow.

Run with: python3 -m unittest discover -s tests
"""

import json
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from wsgiref.util import setup_testing_defaults

from todo_web import create_app


HOST = "127.0.0.1:3000"


class TodoWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.store_path = Path(self.temporary.name) / "todos.json"
        self.app = create_app(self.store_path, hosts={HOST})

    def request(self, method="GET", path="/api/tasks", payload=None):
        body = b"" if payload is None else json.dumps(payload).encode("utf-8")
        environ = {
            "REQUEST_METHOD": method,
            "PATH_INFO": path,
            "HTTP_HOST": HOST,
            "HTTP_ORIGIN": f"http://{HOST}",
            "CONTENT_TYPE": "application/json",
            "CONTENT_LENGTH": str(len(body)),
            "wsgi.input": BytesIO(body),
        }
        setup_testing_defaults(environ)
        response = []
        response_body = b"".join(
            self.app(environ, lambda status, headers: response.extend((status, headers)))
        )
        status, headers = response
        content_type = dict(headers)["Content-Type"]
        parsed = json.loads(response_body) if content_type == "application/json" else response_body
        return int(status.split()[0]), parsed

    def test_add_complete_list_and_delete_task_lifecycle(self):
        """AC-1..AC-4: add, list, complete, and delete a task through the web API."""
        status, created = self.request("POST", payload={"title": "  Buy groceries  "})
        self.assertEqual(status, 201)
        self.assertEqual(
            created,
            {"id": 1, "title": "Buy groceries", "completed": False},
        )

        status, listing = self.request()
        self.assertEqual(status, 200)
        self.assertEqual(listing, {"tasks": [created], "demo": False})

        status, completed = self.request("PATCH", "/api/tasks/1")
        self.assertEqual(status, 200)
        self.assertEqual(
            completed,
            {"id": 1, "title": "Buy groceries", "completed": True},
        )

        # A fresh app instance proves the state was persisted to the isolated store.
        self.app = create_app(self.store_path, hosts={HOST})
        self.assertEqual(
            self.request(), (200, {"tasks": [completed], "demo": False})
        )

        status, deleted = self.request("DELETE", "/api/tasks/1")
        self.assertEqual((status, deleted), (200, {"id": 1}))
        self.assertEqual(self.request(), (200, {"tasks": [], "demo": False}))

    def test_invalid_add_does_not_create_or_mutate_task_store(self):
        """Invalid blank titles are rejected and do not persist data."""
        status, error = self.request("POST", payload={"title": "  "})
        self.assertEqual(status, 400)
        self.assertIn("error", error)
        self.assertFalse(self.store_path.exists())


if __name__ == "__main__":
    unittest.main()

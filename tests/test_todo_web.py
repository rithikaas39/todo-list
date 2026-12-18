import json
import os
import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from wsgiref.util import setup_testing_defaults

from todo import add_task, load_store, save_store
from todo_web import create_app, main

HOST = "127.0.0.1:3000"


class TodoWebTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "todos.json"
        self.app = create_app(self.path, hosts={HOST})

    def request(self, method="GET", path="/api/tasks", body=b"", **overrides):
        environ = {
            "REQUEST_METHOD": method,
            "PATH_INFO": path,
            "HTTP_HOST": HOST,
            "HTTP_ORIGIN": f"http://{HOST}",
            "CONTENT_TYPE": "application/json",
            "CONTENT_LENGTH": str(len(body)),
            "wsgi.input": BytesIO(body),
            **overrides,
        }
        setup_testing_defaults(environ)
        response = []
        payload = b"".join(self.app(environ, lambda *args: response.extend(args)))
        status, headers = response
        return int(status.split()[0]), dict(headers)["Content-Type"], payload

    def api(self, *args, **kwargs):
        status, content_type, body = self.request(*args, **kwargs)
        self.assertEqual(content_type, "application/json")
        return status, json.loads(body)

    def test_web_serves_only_named_assets(self):
        for path, content_type in (
            ("/", "text/html"),
            ("/styles.css", "text/css"),
            ("/app.js", "text/javascript"),
        ):
            with self.subTest(path=path):
                status, actual_type, body = self.request(path=path)
                self.assertEqual(status, 200)
                self.assertEqual(actual_type, f"{content_type}; charset=utf-8")
                self.assertTrue(body)
        self.assertEqual(self.api(path="/todos.json")[0], 404)

    def test_reads_existing_store_and_persists_all_web_actions(self):
        store = load_store(self.path)
        task = add_task(store, "From the CLI")
        save_store(self.path, store)
        self.assertEqual(self.api(), (200, {"tasks": [task], "demo": False}))

        status, added = self.api("POST", body=b'{"title":" <b>Literal title</b> "}')
        self.assertEqual(status, 201)
        self.assertEqual(
            added, {"id": 2, "title": "<b>Literal title</b>", "completed": False}
        )
        self.assertEqual(load_store(self.path)["tasks"], [task, added])

        for _ in range(2):
            status, completed = self.api("PATCH", "/api/tasks/2")
            self.assertEqual(status, 200)
            self.assertTrue(completed["completed"])
            self.assertEqual(load_store(self.path)["tasks"][1], completed)

        self.assertEqual(self.api("DELETE", "/api/tasks/1"), (200, {"id": 1}))
        self.app = create_app(self.path, hosts={HOST})
        self.assertEqual(self.api(), (200, {"tasks": [completed], "demo": False}))

    def test_invalid_requests_do_not_write(self):
        for body, status in ((b'{"title":" "}', 400), (b"{", 400), (b" " * 8193, 413)):
            with self.subTest(status=status, body_size=len(body)):
                self.assertEqual(self.api("POST", body=body)[0], status)
        valid = b'{"title":"Sample"}'
        self.assertEqual(
            self.api("POST", body=valid, CONTENT_TYPE="text/plain")[0], 415
        )
        self.assertEqual(
            self.api("POST", body=valid, HTTP_ORIGIN="https://other.example")[0], 403
        )
        self.assertEqual(self.api(HTTP_HOST="other.example")[0], 400)
        self.assertEqual(self.api("PATCH", "/api/tasks/42")[0], 404)
        self.assertEqual(self.api("DELETE", "/api/tasks/42")[0], 404)
        self.assertFalse(self.path.exists())

    def test_corrupt_store_is_not_overwritten(self):
        self.path.write_text("{", encoding="utf-8")
        self.assertEqual(self.api("POST", body=b'{"title":"Sample"}')[0], 500)
        self.assertEqual(self.path.read_text(encoding="utf-8"), "{")

    def test_demo_uses_a_fresh_store_and_never_touches_local_tasks(self):
        store = load_store(self.path)
        add_task(store, "Private sample")
        save_store(self.path, store)
        original = self.path.read_bytes()

        def check_demo(address, port, path, *, demo):
            self.assertEqual((address, port, demo), ("0.0.0.0", 3000, True))
            self.app = create_app(path, hosts={HOST}, demo=demo)
            self.assertEqual(self.api(), (200, {"tasks": [], "demo": True}))
            self.assertEqual(self.api("POST", body=b'{"title":"Demo sample"}')[0], 201)

        cwd = Path.cwd()
        self.addCleanup(os.chdir, cwd)
        os.chdir(self.path.parent)
        with (
            patch("todo_web.serve", side_effect=check_demo),
            patch("sys.argv", ["todo_web.py", "--demo"]),
        ):
            main()
            main()
        self.assertEqual(self.path.read_bytes(), original)

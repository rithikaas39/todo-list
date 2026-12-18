import json
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from todo import main


class TodoTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        directory = Path(temporary.name)
        os.chdir(directory)
        self.path = directory / "todos.json"

    def command(self, *args):
        stdout, stderr = StringIO(), StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            result = main(list(args))
        return result, stdout.getvalue(), stderr.getvalue()

    def test_list_empty_store_without_creating_file(self):
        self.assertEqual(self.command("list"), (0, "No tasks yet.\n", ""))
        self.assertFalse(self.path.exists())

    def test_add_persists_tasks_and_list_reads_them(self):
        self.assertEqual(self.command("add", " Buy café "), (0, "Added task 1.\n", ""))
        self.assertEqual(self.command("add", "Call Sam"), (0, "Added task 2.\n", ""))
        self.assertEqual(
            self.command("list"), (0, "1. [ ] Buy café\n2. [ ] Call Sam\n", "")
        )
        store = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(
            store["tasks"][0], {"id": 1, "title": "Buy café", "completed": False}
        )

    def test_complete_updates_status_in_saved_list(self):
        self.command("add", "Buy milk")
        self.assertEqual(self.command("complete", "1"), (0, "Completed task 1.\n", ""))
        self.assertEqual(self.command("list"), (0, "1. [x] Buy milk\n", ""))

    def test_delete_removes_task_without_reusing_id(self):
        self.command("add", "Buy milk")
        self.assertEqual(self.command("delete", "1"), (0, "Deleted task 1.\n", ""))
        self.assertEqual(self.command("list"), (0, "No tasks yet.\n", ""))
        self.assertEqual(self.command("add", "Call Sam"), (0, "Added task 2.\n", ""))

    def test_mutations_reject_invalid_input_without_writing(self):
        self.assertEqual(
            self.command("add", " "), (1, "", "Error: task title cannot be blank\n")
        )
        for command in ("complete", "delete"):
            with self.subTest(command=command):
                self.assertEqual(
                    self.command(command, "1"), (1, "", "Error: no task with ID 1\n")
                )
        self.assertFalse(self.path.exists())

    def test_invalid_store_is_not_overwritten(self):
        for contents in ("{", '{"next_id": 1, "tasks": [{}]}'):
            with self.subTest(contents=contents):
                self.path.write_text(contents, encoding="utf-8")
                result, _, error = self.command("add", "Buy milk")
                self.assertEqual(result, 1)
                self.assertTrue(error.startswith("Error"))
                self.assertEqual(self.path.read_text(encoding="utf-8"), contents)

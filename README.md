# Todo List

Manage a local task list in your browser. Requires Python 3.10 or newer and
has no runtime dependencies.

## Quick start

From this folder, start the app:

```sh
python3 todo_web.py
```

Open `http://127.0.0.1:3000`. Enter a task such as “Buy groceries” and select
**Add task**. Use **Complete** to mark it done or **Delete** to remove it
permanently. The list shows both pending and completed tasks.

Local mode uses `todos.json` in the directory where you start the server, so
your existing CLI tasks appear without any migration. The file is ignored by
Git. Only one local server should write to it, and avoid running CLI write
commands while that server is running.

## Revolte Preview

Open the **Preview** tab for a shared demo that does not read your local
`todos.json`. Use sample tasks only: anyone with access can edit the demo list,
and it resets when the preview server restarts.

## Terminal usage

The original CLI still works. This example assumes an empty list:

```sh
python3 todo.py add "Buy groceries"
python3 todo.py list
# 1. [ ] Buy groceries
python3 todo.py complete 1
python3 todo.py list
# 1. [x] Buy groceries
python3 todo.py delete 1
```

Use the ID shown by `list` to complete or permanently delete a task. `list`
shows both pending (`[ ]`) and completed (`[x]`) tasks. Run
`python3 todo.py --help` for command help.

## Development

Run the unit tests with Python's standard library:

```sh
python3 -m unittest discover -s tests
```

Install the development-only linter and formatter in a virtual environment:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m ruff check .
.venv/bin/python -m ruff format --check .
```

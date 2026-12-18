import argparse
import json
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import TypedDict


class Task(TypedDict):
    id: int
    title: str
    completed: bool


class Store(TypedDict):
    next_id: int
    tasks: list[Task]


def load_store(path: Path) -> Store:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"next_id": 1, "tasks": []}

    invalid = ValueError("unexpected todo data format")
    if (
        not isinstance(data, dict)
        or type(data.get("next_id")) is not int
        or data["next_id"] < 1
        or not isinstance(data.get("tasks"), list)
    ):
        raise invalid

    ids = set()
    for task in data["tasks"]:
        if (
            not isinstance(task, dict)
            or type(task.get("id")) is not int
            or not 1 <= task["id"] < data["next_id"]
            or task["id"] in ids
            or not isinstance(task.get("title"), str)
            or not isinstance(task.get("completed"), bool)
        ):
            raise invalid
        ids.add(task["id"])
    return data


def save_store(path: Path, store: Store) -> None:
    temporary_path = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False
        ) as file:
            temporary_path = Path(file.name)
            json.dump(store, file, indent=2)
            file.write("\n")
        temporary_path.replace(path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def add_task(store: Store, title: str) -> Task:
    title = title.strip()
    if not title:
        raise ValueError("task title cannot be blank")
    task = Task(id=store["next_id"], title=title, completed=False)
    store["tasks"].append(task)
    store["next_id"] += 1
    return task


def find_task(store: Store, task_id: int) -> Task:
    for task in store["tasks"]:
        if task["id"] == task_id:
            return task
    raise LookupError(f"no task with ID {task_id}")


def complete_task(store: Store, task_id: int) -> Task:
    task = find_task(store, task_id)
    task["completed"] = True
    return task


def delete_task(store: Store, task_id: int) -> None:
    store["tasks"].remove(find_task(store, task_id))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Manage a local todo list.")
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add", help="Add a task")
    add.add_argument("title", help="Task title")
    commands.add_parser("list", help="List all tasks and their status")
    complete = commands.add_parser("complete", help="Mark a task complete")
    complete.add_argument("id", type=int, help="Task ID from list")
    delete = commands.add_parser("delete", help="Delete a task")
    delete.add_argument("id", type=int, help="Task ID from list")
    args = parser.parse_args(argv)
    path = Path("todos.json")

    try:
        store = load_store(path)
        tasks = store["tasks"]

        if args.command == "list":
            if not tasks:
                print("No tasks yet.")
            for task in tasks:
                status = "x" if task["completed"] else " "
                print(f"{task['id']}. [{status}] {task['title']}")
            return 0

        if args.command == "add":
            task = add_task(store, args.title)
            message = f"Added task {task['id']}."
        elif args.command == "complete":
            complete_task(store, args.id)
            message = f"Completed task {args.id}."
        else:
            delete_task(store, args.id)
            message = f"Deleted task {args.id}."

        save_store(path, store)
    except OSError as error:
        print(f"Error accessing {path}: {error}", file=sys.stderr)
        return 1
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        print(f"Error reading {path}: {error}", file=sys.stderr)
        return 1
    except (LookupError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(message)
    return 0


if __name__ == "__main__":
    sys.exit(main())

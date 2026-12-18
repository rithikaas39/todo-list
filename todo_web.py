import argparse
import json
import os
import re
from http import HTTPStatus
from pathlib import Path
from tempfile import TemporaryDirectory
from wsgiref.simple_server import make_server

from todo import add_task, complete_task, delete_task, load_store, save_store

WEB = Path(__file__).resolve().parent / "web"
ASSETS = {
    "/": ("index.html", "text/html"),
    "/styles.css": ("styles.css", "text/css"),
    "/app.js": ("app.js", "text/javascript"),
}
TASK_PATH = re.compile(r"/api/tasks/([0-9]{1,20})")


class RequestError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def read_title(environ):
    if environ.get("CONTENT_TYPE", "").split(";", 1)[0] != "application/json":
        raise RequestError(415, "Send the task title as JSON.")
    try:
        size = int(environ.get("CONTENT_LENGTH") or 0)
    except ValueError:
        raise RequestError(400, "Invalid request length.") from None
    if size > 8192:
        raise RequestError(413, "The task is too long.")
    if size < 1:
        raise RequestError(400, "Enter a task title.")
    try:
        payload = json.loads(environ["wsgi.input"].read(size))
    except (ValueError, RecursionError):
        raise RequestError(400, "Invalid JSON.") from None
    title = payload.get("title") if isinstance(payload, dict) else None
    if not isinstance(title, str) or not title.strip():
        raise RequestError(400, "Enter a task title.")
    if len(title.strip()) > 500:
        raise RequestError(400, "Use no more than 500 characters for the task title.")
    return title


def create_app(store_path, *, hosts, demo=False):
    def dispatch(environ):
        host = environ.get("HTTP_HOST", "")
        if host not in hosts:
            raise RequestError(400, "Invalid host.")
        method = environ["REQUEST_METHOD"]
        path = environ["PATH_INFO"]
        if method == "GET" and path in ASSETS:
            filename, content_type = ASSETS[path]
            return 200, f"{content_type}; charset=utf-8", (WEB / filename).read_bytes()

        item = TASK_PATH.fullmatch(path)
        if path == "/api/tasks":
            allowed = {"GET", "POST"}
        elif item:
            allowed = {"PATCH", "DELETE"}
        else:
            raise RequestError(404, "Not found.")
        if method not in allowed:
            raise RequestError(405, "Method not allowed.")
        if method != "GET":
            origin = environ.get("HTTP_ORIGIN")
            if origin not in {f"http://{host}", f"https://{host}"}:
                raise RequestError(403, "Open the todo page to make changes.")
        title = read_title(environ) if method == "POST" else None
        store = load_store(store_path)
        if method == "GET":
            return json_response(200, {"tasks": store["tasks"], "demo": demo})
        if method == "POST":
            if demo and len(store["tasks"]) >= 200:
                raise RequestError(409, "The demo list is full. Delete a task first.")
            task = add_task(store, title)
            save_store(store_path, store)
            return json_response(201, task)

        task_id = int(item[1])
        try:
            if method == "PATCH":
                task = complete_task(store, task_id)
                save_store(store_path, store)
                return json_response(200, task)
            delete_task(store, task_id)
        except LookupError:
            raise RequestError(404, "This task no longer exists.") from None
        save_store(store_path, store)
        return json_response(200, {"id": task_id})

    def app(environ, start_response):
        try:
            status, content_type, body = dispatch(environ)
        except RequestError as error:
            status, content_type, body = json_response(
                error.status, {"error": str(error)}
            )
        except (OSError, ValueError, RecursionError):
            status, content_type, body = json_response(
                500,
                {
                    "error": "Could not open the task list. Check the JSON file or try again."
                },
            )
        start_response(
            f"{status} {HTTPStatus(status).phrase}",
            [
                ("Content-Type", content_type),
                ("Content-Length", str(len(body))),
                ("Cache-Control", "no-store"),
                ("X-Content-Type-Options", "nosniff"),
                (
                    "Content-Security-Policy",
                    "default-src 'self'; base-uri 'none'; form-action 'self'",
                ),
            ],
        )
        return [body]

    return app


def json_response(status, payload):
    return status, "application/json", json.dumps(payload).encode("utf-8")


def serve(address, port, store_path, *, demo=False):
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
    if demo and (domain := os.environ.get("REVOLTE_PREVIEW_DOMAIN")):
        hosts.add(f"4173-{domain}")
    app = create_app(store_path, hosts=hosts, demo=demo)
    with make_server(address, port, app) as server:
        print(f"Todo UI listening on {address}:{port}", flush=True)
        server.serve_forever()


def main():
    parser = argparse.ArgumentParser(description="Run the todo web app.")
    parser.add_argument("--port", type=int, default=3000)
    parser.add_argument(
        "--demo", action="store_true", help="Serve a disposable shared list"
    )
    args = parser.parse_args()
    try:
        if args.demo:
            with TemporaryDirectory(prefix="todo-demo-") as directory:
                serve("0.0.0.0", args.port, Path(directory) / "todos.json", demo=True)
        else:
            serve("127.0.0.1", args.port, Path("todos.json"))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()

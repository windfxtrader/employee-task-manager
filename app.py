from contextlib import closing
from datetime import date
from pathlib import Path
import sqlite3

from flask import Flask, g, jsonify, request

STATUSES = ("Pending", "In Progress", "Completed")
FIELDS = ("title", "description", "due_date", "status")


def create_app(database_path=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config["DATABASE"] = Path(database_path or Path(app.instance_path) / "tasks.sqlite3")
    app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
    app.config["DATABASE"].parent.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(app.config["DATABASE"])) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                due_date TEXT NOT NULL,
                status TEXT NOT NULL CHECK (status IN ('Pending', 'In Progress', 'Completed'))
            )
        """)
        connection.commit()

    def db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DATABASE"])
            g.db.row_factory = sqlite3.Row
            g.db.create_function("casefold", 1, str.casefold)
        return g.db

    @app.teardown_appcontext
    def close_connection(_error):
        connection = g.pop("db", None)
        if connection is not None:
            connection.close()

    def task_payload():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise ValueError("Send the task as a JSON object.")
        values = {}
        for field in FIELDS:
            value = data.get(field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field.replace('_', ' ').capitalize()} is required.")
            values[field] = value.strip()
        if len(values["title"]) > 120 or len(values["description"]) > 2000:
            raise ValueError("Use at most 120 characters for the title and 2,000 for the description.")
        if values["status"] not in STATUSES:
            raise ValueError("Choose Pending, In Progress, or Completed.")
        try:
            if date.fromisoformat(values["due_date"]).isoformat() != values["due_date"]:
                raise ValueError
        except ValueError:
            raise ValueError("Enter a valid due date in YYYY-MM-DD format.") from None
        return values

    @app.errorhandler(ValueError)
    def validation_error(error):
        return jsonify(error=str(error)), 400

    @app.get("/")
    def index():
        return app.send_static_file("index.html")

    @app.get("/api/tasks")
    def list_tasks():
        query = request.args.get("q", "").strip().casefold()
        connection = db()
        connection.execute("BEGIN")
        total = connection.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
        rows = connection.execute(
            """SELECT * FROM tasks
               WHERE instr(casefold(title), ?) > 0 OR instr(casefold(description), ?) > 0
               ORDER BY due_date, id""",
            (query, query),
        ).fetchall()
        return jsonify(tasks=[dict(row) for row in rows], total=total)

    @app.post("/api/tasks")
    def create_task():
        task = task_payload()
        connection = db()
        with connection:
            cursor = connection.execute(
                """INSERT INTO tasks (title, description, due_date, status)
                   VALUES (:title, :description, :due_date, :status)""",
                task,
            )
        return jsonify(id=cursor.lastrowid, **task), 201

    @app.put("/api/tasks/<int:task_id>")
    def update_task(task_id):
        task = task_payload()
        connection = db()
        with connection:
            cursor = connection.execute(
                """UPDATE tasks SET title=:title, description=:description,
                   due_date=:due_date, status=:status WHERE id=:id""",
                dict(task, id=task_id),
            )
        if cursor.rowcount == 0:
            return jsonify(error="Task not found."), 404
        return jsonify(id=task_id, **task)

    @app.delete("/api/tasks/<int:task_id>")
    def delete_task(task_id):
        connection = db()
        with connection:
            cursor = connection.execute("DELETE FROM tasks WHERE id=?", (task_id,))
        if cursor.rowcount == 0:
            return jsonify(error="Task not found."), 404
        return "", 204

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000)

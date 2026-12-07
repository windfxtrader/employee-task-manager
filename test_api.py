import json
from pathlib import Path
import shutil
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import unittest
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class TaskAPITest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        shutil.copy(Path(__file__).with_name("app.py"), self.root)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            self.port = sock.getsockname()[1]

    def request(self, method="GET", suffix="", body=None):
        request = Request(
            f"http://127.0.0.1:{self.port}/api/tasks{suffix}",
            method=method,
            data=json.dumps(body).encode() if body is not None else None,
            headers={"Content-Type": "application/json"},
        )
        try:
            response = urlopen(request, timeout=2)
        except HTTPError as error:
            response = error
        with response:
            data = response.read()
            return response.status, json.loads(data) if data else None

    def start_server(self):
        server = subprocess.Popen(
            [sys.executable, "-c", f"from app import create_app; create_app().run(port={self.port})"],
            cwd=self.root,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        self.addCleanup(self.stop_server, server)
        for _ in range(100):
            if server.poll() is not None:
                self.fail("Flask server exited during startup.")
            try:
                if self.request()[0] == 200:
                    return server
            except URLError:
                time.sleep(0.05)
        self.fail("Flask server did not start.")

    @staticmethod
    def stop_server(server):
        if server.poll() is None:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=5)

    def test_task_workflow_and_restart(self):
        first_server = self.start_server()
        self.assertEqual(self.request(), (200, {"tasks": [], "total": 0}))
        task = dict(title="Review user access", description="Check fictional permissions",
                    due_date="2026-12-15", status="Pending")
        for invalid in ({"title": " "}, {"due_date": "2026-02-30"}, {"status": "Open"}):
            self.assertEqual(self.request("POST", body=task | invalid)[0], 400)
        status, saved = self.request("POST", body=task)
        self.assertEqual(status, 201)
        suffix = f"/{saved['id']}"
        self.stop_server(first_server)
        self.start_server()
        self.assertEqual(self.request(), (200, {"tasks": [saved], "total": 1}))
        for query in ("ACCESS", "permissions"):
            self.assertEqual(self.request(suffix=f"?q={query}")[1]["tasks"], [saved])
        for query in ("payroll", "%25"):
            self.assertEqual(self.request(suffix=f"?q={query}")[1], {"tasks": [], "total": 1})
        for status in ("In Progress", "Completed"):
            task["status"] = status
            self.assertEqual(self.request("PUT", suffix, task)[1]["status"], status)
        self.assertEqual(self.request()[1]["total"], 1)
        self.assertEqual(self.request("DELETE", suffix), (204, None))
        self.assertEqual(self.request("DELETE", suffix)[0], 404)
        self.assertEqual(self.request(), (200, {"tasks": [], "total": 0}))


if __name__ == "__main__":
    unittest.main()

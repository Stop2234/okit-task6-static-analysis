import os
import time
import socket
import pytest
import requests
from subprocess import Popen, PIPE, TimeoutExpired
from pathlib import Path
from uuid import uuid4
from tempfile import TemporaryFile
from shutil import which

from ru.hse.client.Client import Client


def _wait_port(host: str, port: int, timeout_s: float = 10.0) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with socket.create_connection((host, port), timeout=0.3):
                return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError(f"Server did not start on {host}:{port} within {timeout_s}s")


def _wait_api(timeout_s: float = 12.0) -> None:
    # Javalin opens its port before this server registers the HTTP routes.
    # Probe the last route with an unknown account: no user or balance is changed.
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            response = requests.post(
                "http://127.0.0.1:7000/account/balance",
                json={"login": "__readiness_probe__", "session": -1},
                timeout=0.5,
            )
            if response.status_code == 200:
                return
        except requests.RequestException:
            time.sleep(0.1)
            continue
        time.sleep(0.1)
    raise RuntimeError("Server port opened but API routes did not become ready")


class TestServerClientSystem:
    @pytest.fixture(scope="module", autouse=True)
    def server_for_tests(self, tmp_path_factory):
        server_url = os.getenv("SERVER_URL")
        if server_url:
            yield "external-server"
            return

        project_root = Path(__file__).resolve().parents[4]
        server_dir = project_root / "server"
        jar_path = server_dir / "HomeTask04Java.jar"
        work_dir = tmp_path_factory.mktemp("java-server")

        java = which("java")
        if java is None:
            raise RuntimeError("Java must be installed to run system tests")
        with TemporaryFile(mode="w+", encoding="utf-8", errors="replace") as log:
            process = Popen(
                [java, "-jar", str(jar_path)],
                cwd=str(work_dir),
                stdin=PIPE,
                stdout=log,
                stderr=log,
                text=True,
            )
            try:
                _wait_port("127.0.0.1", 7000, timeout_s=12)
                _wait_api()
                yield "local-server"
            finally:
                self._stop_server(process)
                log.seek(0)
                print(log.read())

    @staticmethod
    def _stop_server(process):
        try:
            if process.stdin and process.poll() is None:
                process.stdin.write("stop\n")
                process.stdin.flush()
        except OSError:
            if process.poll() is None:
                process.terminate()
        try:
            process.wait(timeout=5)
        except TimeoutExpired:
            process.terminate()
            try:
                process.wait(timeout=3)
            except TimeoutExpired:
                process.kill()
                process.wait(timeout=3)
        finally:
            if process.stdin:
                process.stdin.close()

    def setup_method(self):
        self.client = Client(os.getenv("SERVER_URL", "http://localhost:7000"), None)

    def test_client_register_success(self):
        # arrange
        rand_value = uuid4().hex[:24]
        login = f"loginRegisterCorrect_{rand_value}"

        # act
        account = self.client.register(login, "somePassword")

        # assert
        assert account is not None
        assert account.active_session is not None

        self.client.logout(account)

    def test_client_login_success(self):
        # arrange
        rand_value = uuid4().hex[:24]
        login = f"loginCorrectForRelogin_{rand_value}"
        account = self.client.register(login, "somePassword")
        self.client.logout(account)

        # act
        account = self.client.login(login, "somePassword")

        # assert
        assert account is not None
        assert account.active_session

        self.client.logout(account)

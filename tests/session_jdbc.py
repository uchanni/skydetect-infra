#!/usr/bin/env python3
"""Run an isolated, local two-instance session test. Emits a redacted JSON result."""
import http.client
import json
import os
import secrets
import subprocess
import time
import uuid
from datetime import datetime, timezone
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[1]
LOGIN = "/api/auth/login"
ME = "/api/auth/me"
LOGOUT = "/api/auth/logout"


def docker(*args, env=None):
    return subprocess.check_output(
        ["docker", *args], env=env, text=True
    ).strip()


def request(port, method, path, cookies=None, form=None, csrf=None):
    headers = {}
    if cookies:
        headers["Cookie"] = "; ".join(f"{k}={v}" for k, v in cookies.items())
    if csrf:
        headers["X-XSRF-TOKEN"] = csrf
    if form:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.request(method, path, urlencode(form) if form else None, headers)
        response = conn.getresponse()
        jar = SimpleCookie()
        for header, value in response.getheaders():
            if header.lower() == "set-cookie":
                jar.load(value)
        return response.status, response.read(), {k: v.value for k, v in jar.items()}
    finally:
        conn.close()


def wait_until(check, description, seconds=150):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if check():
            return
        time.sleep(1)
    raise RuntimeError(f"Timed out waiting for {description}")


def main():
    sha = next(line.split()[2] for line in (ROOT / "app/sources.lock").read_text().splitlines()
               if line.startswith("skydetect-backend "))
    image = f"skydetect-local/backend:{sha[:7]}"
    net = "skydetect-session-" + uuid.uuid4().hex[:12]
    db = net + "-db"
    containers = []
    db_password = secrets.token_hex(24)
    user = "session-test"
    password = secrets.token_hex(24)
    checks = []
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")

    def launch(name, options, environment, container_image):
        env_flags = [arg for key in environment for arg in ("-e", key)]
        docker("run", "--detach", "--name", name, "--network", net, *options,
               *env_flags, container_image, env={**os.environ, **environment})
        containers.append(name)

    def sql(query):
        return docker("exec", "-e", "MYSQL_PWD", db, "mysql", "-h127.0.0.1", "-uapp",
                      "-N", "-B", "skydetect", "-e", query,
                      env={**os.environ, "MYSQL_PWD": db_password})

    def application(suffix):
        name = net + "-" + suffix
        launch(name, ["--platform", "linux/amd64", "-p", "127.0.0.1::8080"], {
            "SPRING_DATASOURCE_URL": f"jdbc:mysql://{db}:3306/skydetect?allowPublicKeyRetrieval=true&sslMode=DISABLED",
            "SPRING_DATASOURCE_USERNAME": "app",
            "SPRING_DATASOURCE_PASSWORD": db_password,
            "SKYDETECT_AUTH_INITIAL_OPERATOR_USERNAME": user,
            "SKYDETECT_AUTH_INITIAL_OPERATOR_PASSWORD": password,
        }, image)
        port = int(docker("port", name, "8080/tcp").split(":")[-1])

        def ready():
            try:
                return request(port, "GET", ME)[0] == 401
            except (OSError, http.client.HTTPException):
                return False

        wait_until(ready, f"app {suffix}")
        return port

    def check(label, actual, expected):
        checks.append({"check": label, "actual": actual, "expected": expected})
        if actual != expected:
            raise RuntimeError(f"{label}: expected {expected}, received {actual}")

    docker("network", "create", net)
    try:
        launch(db, [], {"MYSQL_DATABASE": "skydetect", "MYSQL_USER": "app",
                        "MYSQL_PASSWORD": db_password, "MYSQL_RANDOM_ROOT_PASSWORD": "yes"}, "mysql:8.4")

        def database_ready():
            return subprocess.run(
                ["docker", "exec", "-e", "MYSQL_PWD", db, "mysql", "-h127.0.0.1", "-uapp",
                 "skydetect", "-e", "SELECT 1"], env={**os.environ, "MYSQL_PWD": db_password},
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0

        wait_until(database_ready, "MySQL")
        a = application("a")
        b = application("b")
        check("B anonymous GET /me", request(b, "GET", ME)[0], 401)
        status, _, cookies = request(a, "GET", ME)
        check("A anonymous GET /me", status, 401)
        status, body, auth = request(a, "POST", LOGIN, cookies,
                                     {"username": user, "password": password}, cookies["XSRF-TOKEN"])
        check("A login", status, 200)
        check("A authenticated test user", json.loads(body)["username"] == user, True)
        session = {"JSESSIONID": auth["JSESSIONID"]}
        check("DB security context rows", int(sql(
            "SELECT COUNT(*) FROM SPRING_SESSION_ATTRIBUTES WHERE ATTRIBUTE_NAME='SPRING_SECURITY_CONTEXT'")), 1)
        status, body, b_cookies = request(b, "GET", ME, session)
        check("B GET /me with only A session cookie", status, 200)
        check("B authenticated same principal and role", json.loads(body) ==
              {"username": user, "role": "ROLE_OPERATOR"}, True)
        token = b_cookies["XSRF-TOKEN"]
        status, _, _ = request(b, "POST", LOGOUT, {**session, "XSRF-TOKEN": token}, csrf=token)
        check("B logout", status, 204)
        check("A GET /me after B logout", request(a, "GET", ME, session)[0], 401)
        print(json.dumps({"started_utc": started, "finished_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                          "source_commit": sha, "backend_image_id": docker("image", "inspect", "--format", "{{.Id}}", image),
                          "mysql_version": sql("SELECT VERSION()"), "app_instances": 2, "checks": checks}, indent=2))
    finally:
        for name in reversed(containers):
            subprocess.run(["docker", "rm", "-f", "-v", name], stdout=subprocess.DEVNULL, check=True)
        docker("network", "rm", net)


if __name__ == "__main__":
    main()

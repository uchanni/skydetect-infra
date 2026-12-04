#!/usr/bin/env python3
"""Test the CP1 gateway against real Spring, MySQL and MultiRocket containers."""
from datetime import datetime
from hashlib import sha256
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import secrets
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import urlencode
from uuid import uuid4
from zoneinfo import ZoneInfo

from session_jdbc import ROOT, docker, request, wait_until

NGINX = "nginx@sha256:552e7481ca93ffccd046aa658dbbed22caefbc09c66fa7cd247cbb90b8a5c609"
KST = ZoneInfo("Asia/Seoul")


def main():
    started = datetime.now(KST).isoformat(timespec="seconds")
    net = "skyd-gate-" + uuid4().hex[:10]
    containers = []
    checks = []
    template = (ROOT / "terraform/startup/gateway.conf.tftpl").read_text()
    password = secrets.token_hex(20)
    images = {}
    for line in (ROOT / "app/sources.lock").read_text().splitlines():
        if line.startswith(("skydetect-backend ", "skydetect-ai ")):
            source, _, sha, _ = line.split()
            image = "backend" if source == "skydetect-backend" else "ai-multirocket"
            images[image] = f"skydetect-local/{image}:{sha[:7]}"

    def launch(role, image, options=(), environment=None, namespace=None):
        environment = environment or {}
        name = net + "-" + role
        flags = [arg for key in environment for arg in ("-e", key)]
        network = ["--network", "container:" + namespace] if namespace else ["--network", net, "--network-alias", role]
        docker("run", "-d", "--name", name, *network,
               *options, *flags, image, env={**os.environ, **environment})
        containers.append(name)
        return name

    def check(label, actual, expected):
        checks.append({"check": label, "actual": actual, "expected": expected})
        if actual != expected:
            raise AssertionError(f"{label}: {actual!r} != {expected!r}")

    with TemporaryDirectory() as tmp:
        config = Path(tmp) / "default.conf"
        config.write_text(template.replace("${ai_ip}", "worker"))
        docker("network", "create", net)
        try:
            db = launch("db", "mysql:8.4", environment={
                "MYSQL_DATABASE": "skydetect", "MYSQL_USER": "app",
                "MYSQL_PASSWORD": password, "MYSQL_RANDOM_ROOT_PASSWORD": "yes"})
            def mysql_ready():
                return subprocess.run(["docker", "exec", "-e", "MYSQL_PWD", db, "mysql",
                    "-h127.0.0.1", "-uapp", "skydetect", "-e", "SELECT 1"],
                    env={**os.environ, "MYSQL_PWD": password}, stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL).returncode == 0
            wait_until(mysql_ready, "MySQL")
            launch("worker", images["ai-multirocket"], ["--platform", "linux/amd64"])
            gateway = launch("gateway", NGINX, ["-p", "127.0.0.1::80",
                "-v", f"{config}:/etc/nginx/conf.d/default.conf:ro"])
            app = launch("app", images["backend"], ["--platform", "linux/amd64"], {
                "SPRING_DATASOURCE_URL": "jdbc:mysql://db:3306/skydetect?sslMode=REQUIRED",
                "SPRING_DATASOURCE_USERNAME": "app", "SPRING_DATASOURCE_PASSWORD": password,
                "SKYDETECT_AUTH_INITIAL_OPERATOR_USERNAME": "operator",
                "SKYDETECT_AUTH_INITIAL_OPERATOR_PASSWORD": password,
                "SERVER_SERVLET_SESSION_COOKIE_SECURE": "true", "SERVER_FORWARD_HEADERS_STRATEGY": "framework"}, namespace=gateway)
            port = int(docker("port", gateway, "80/tcp").split(":")[-1])
            wait_until(lambda: request(port, "GET", "/healthz")[0] == 200, "Spring via gateway")
            check("Spring ready", request(port, "GET", "/healthz")[0], 200)
            for prefix in ["/ai", "/ai-minirocket"]:
                check(prefix + " anonymous", request(port, "GET", prefix + "/health")[0], 401)
            check("Public signup disabled", request(port, "POST", "/api/auth/signup")[0], 403)
            status, _, csrf = request(port, "GET", "/api/auth/me")
            check("Anonymous session", status, 401)
            conn = HTTPConnection("127.0.0.1", port, timeout=10)
            try:
                token = csrf["XSRF-TOKEN"]
                conn.request("POST", "/api/auth/login", urlencode({"username": "operator", "password": password}),
                             {"Content-Type": "application/x-www-form-urlencoded",
                              "Cookie": "XSRF-TOKEN=" + token, "X-XSRF-TOKEN": token})
                login = conn.getresponse()
                check("Operator login", login.status, 200)
                cookie = next(v for k,v in login.getheaders()
                              if k.lower() == "set-cookie" and v.startswith("JSESSIONID="))
                attrs = [s.strip().lower() for s in cookie.split(";")[1:]]
                check("JSESSIONID Secure and HttpOnly", {"secure", "httponly"}.issubset(attrs), True)
                session = {"JSESSIONID": cookie.split(";",1)[0].split("=",1)[1]}
            finally:
                conn.close()
            for authenticated in (False, True):
                conn = HTTPConnection("127.0.0.1", port, timeout=10)
                try:
                    headers = {"Cookie": "JSESSIONID=" + session["JSESSIONID"]} if authenticated else {}
                    conn.request("GET", "/api/auth/me", headers=headers)
                    me = conn.getresponse()
                    check("Session probe status auth=" + str(authenticated), me.status, 200 if authenticated else 401)
                    check("App identity header auth=" + str(authenticated), bool(me.getheader("X-SkyDetect-App")), authenticated)
                    check("Session probe no-store auth=" + str(authenticated), "no-store" in (me.getheader("Cache-Control") or ""), True)
                    me.read()
                finally:
                    conn.close()
            wait_until(lambda: request(port, "GET", "/ai/health", session)[0] == 200, "MultiRocket")
            for prefix in ["/ai", "/ai-minirocket"]:
                check(prefix + " operator GET", request(port, "GET", prefix + "/health", session)[0], 200)
                check(prefix + " operator POST empty upload reaches FastAPI validation",
                      request(port, "POST", prefix + "/api/videos/upload", session)[0], 422)
            docker("stop", "-t", "1", app)
            check("Spring stopped, readiness fails", request(port, "GET", "/healthz")[0], 502)
            print(json.dumps({"started_kst": started, "finished_kst": datetime.now(KST).isoformat(timespec="seconds"),
                "gateway_template_sha256": sha256(template.encode()).hexdigest(), "nginx": NGINX,
                "images": {name: docker("image","inspect","--format","{{.Descriptor.digest}}",tag)
                           for name,tag in images.items()}, "checks": checks}, indent=2))
        finally:
            for name in reversed(containers):
                subprocess.run(["docker","rm","-fv",name], stdout=subprocess.DEVNULL, check=True)
            docker("network","rm",net)


if __name__ == "__main__":
    main()

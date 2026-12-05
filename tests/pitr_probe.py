"""Read a single rehearsal run from the restored MySQL instance over loopback."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
import subprocess


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/markers":
            self.send_error(404)
            return
        # The launcher supplies a generated hex run ID and SELECT-only credentials.
        run_id = os.environ["MARKER_RUN"]
        sql = ("SELECT @@server_uuid,seq,DATE_FORMAT(written,'%Y-%m-%dT%H:%i:%s.%fZ') "
               f"FROM rehearsal.markers WHERE run_id=UNHEX('{run_id}') ORDER BY seq")
        result = subprocess.run(["mysql", "--no-defaults", "--protocol=TCP", "-h127.0.0.1",
                                 "-P", os.environ["DB_PORT"], "-uprobe", "-BN", "-e", sql],
                                capture_output=True, text=True, timeout=5)
        if result.returncode:
            self.send_error(503)
            return
        rows = [line.split("\t") for line in result.stdout.splitlines()]
        data = json.dumps({"run_id": run_id, "rows": rows}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        print(server.server_port, flush=True)
        server.serve_forever()

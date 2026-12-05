"""Restore a local 8.4 snapshot plus binlog to a UTC target and verify via HTTP."""
import argparse
from contextlib import ExitStack
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen
from uuid import uuid4

IMAGE = "mysql:8.4"
PROBE = Path(__file__).with_name("pitr_probe.py")


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def command(args, *, data=None, env=None, timeout=90):
    res = subprocess.run(args, input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         env=env, timeout=timeout)
    if res.returncode:
        # Do not include SQL text, generated credentials or replay payload in the report.
        raise RuntimeError(f"{args[0]} failed ({res.returncode}): " +
                           re.sub(r"[a-f0-9]{32,}", "[masked]", res.stderr.decode()[-500:]))
    return res.stdout


def main(out):
    out.mkdir(exist_ok=False)
    run_id = uuid4().hex
    source, restored = [f"cp3-{run_id[:12]}-{s}" for s in ("source", "restore")]
    password, reader = secrets.token_hex(24), secrets.token_hex(24)
    env = {**os.environ, "MYSQL_PWD": password, "MYSQL_ROOT_PASSWORD": password, "TZ": "UTC"}
    report = {"started_utc": utc(), "run_id": run_id, "events": {}, "ledger_interval_s": 10,
              "harness_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
              "probe_sha256": sha256(PROBE.read_bytes()).hexdigest()}
    ledger = []

    def docker(*args, data=None):
        return command(["docker", *args], data=data, env=env)

    def sql(db, statement):
        return docker("exec", "-i", "-e", "MYSQL_PWD", db, "mysql", "--no-defaults",
                      "--protocol=TCP", "-h127.0.0.1", "-uroot", "-BN", "--binary-mode",
                      data=statement if isinstance(statement, bytes) else statement.encode()).decode().strip()

    def launch(stack, name, network):
        docker("run", "--pull=never", "-d", "--name", name, *network, "-e", "MYSQL_ROOT_PASSWORD",
               IMAGE, "--log-bin=binlog", "--server-id=1", "--default-time-zone=+00:00",
               "--gtid-mode=OFF")
        stack.callback(docker, "rm", "-fv", name)
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            try:
                if sql(name, "SELECT 1") == "1":
                    return
            except RuntimeError:
                pass
            time.sleep(0.25)
        raise RuntimeError("MySQL readiness timed out")

    def record_file(path):
        return {"bytes": path.stat().st_size, "sha256": sha256(path.read_bytes()).hexdigest()}

    try:
        with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
            root = Path(tmp)
            report["image"] = docker("image", "inspect", "--format", "{{.Id}}", IMAGE).decode().strip()
            report["mysqlbinlog"] = command(["mysqlbinlog", "--version"]).decode().strip()
            launch(stack, source, ["--network", "none"])
            report["mysql_version"] = sql(source, "SELECT VERSION()")
            report["source_uuid"] = sql(source, "SELECT @@server_uuid")
            sql(source, "CREATE DATABASE rehearsal; CREATE TABLE rehearsal.markers "
                "(run_id BINARY(16), seq INT, written DATETIME(6), PRIMARY KEY(run_id,seq)) ENGINE=InnoDB")
            snapshot = root / "base.sql"
            zero = time.monotonic()
            for seq in range(1, 5):
                time.sleep(max(0, zero + (seq - 1)*10 - time.monotonic()))
                sql(source, f"INSERT INTO rehearsal.markers VALUES(UNHEX('{run_id}'),{seq},UTC_TIMESTAMP(6))")
                ack = utc()
                written = sql(source, "SELECT DATE_FORMAT(written,'%Y-%m-%dT%H:%i:%s.%fZ') "
                              f"FROM rehearsal.markers WHERE run_id=UNHEX('{run_id}') AND seq={seq}")
                ledger.append({"run_id": run_id, "seq": seq, "written_utc": written, "ack_utc": ack})
                with (out/"ledger.jsonl").open("a") as log:
                    log.write(json.dumps(ledger[-1])+"\n")
                if seq == 1:
                    sql(source, "FLUSH BINARY LOGS")
                    snapshot.write_bytes(docker("exec", "-e", "MYSQL_PWD", source, "mysqldump",
                                                "-uroot", "--single-transaction", "--source-data=2",
                                                "--set-gtid-purged=OFF", "--databases", "rehearsal"))
                    pos = re.search(rb"SOURCE_LOG_FILE='(binlog\.\d+)', SOURCE_LOG_POS=(\d+)", snapshot.read_bytes())
                    if not pos:
                        raise RuntimeError("Snapshot lacks source coordinates")
                    filename, position = pos[1].decode(), pos[2].decode()
                    report["snapshot"] = {**record_file(snapshot), "file": filename, "position": int(position)}
                if seq == 2:
                    time.sleep(2)
                    target = sql(source, "SELECT DATE_FORMAT(UTC_TIMESTAMP(),'%Y-%m-%d %H:%i:%s')")
                    report["target_utc"] = target.replace(" ","T")+"Z"
            report["events"]["incident_utc"] = utc()
            # Close and archive the complete segment, including the two post-target writes.
            if sql(source, "SHOW BINARY LOG STATUS").split("\t")[0] != filename:
                raise RuntimeError("Multiple segments require explicit replay")
            sql(source, "FLUSH BINARY LOGS")
            binlog = root / filename
            docker("cp", f"{source}:/var/lib/mysql/{filename}", str(binlog))
            report["binlog"] = record_file(binlog)
            report["events"]["archive_ready_utc"] = utc()
            report["events"]["recovery_start_utc"] = utc()
            begin = time.monotonic()
            launch(stack, restored, ["-p", "127.0.0.1::3306"])
            report["events"]["restore_db_ready_utc"] = utc()
            sql(restored, snapshot.read_bytes())
            base_rows = sql(restored, "SELECT seq FROM rehearsal.markers ORDER BY seq")
            report["base_sequences"] = base_rows.splitlines()
            if base_rows != "1":
                raise RuntimeError("Unexpected snapshot markers")
            replay = command(["mysqlbinlog", "--no-defaults", "--verify-binlog-checksum",
                              f"--start-position={position}", f"--stop-datetime={target}", str(binlog)], env=env)
            sql(restored, replay)
            report["events"]["replay_complete_utc"] = utc()
            report["restored_uuid"] = sql(restored, "SELECT @@server_uuid")
            sql(restored, f"CREATE USER 'probe'@'%' IDENTIFIED BY '{reader}'; "
                "GRANT SELECT ON rehearsal.markers TO 'probe'@'%'")
            port = docker("port", restored, "3306/tcp").decode().strip().split(":")[-1]
            probe_env = {"PATH": os.environ["PATH"], "MYSQL_PWD": reader, "MARKER_RUN": run_id, "DB_PORT": port}
            proc = subprocess.Popen([sys.executable, "-I", str(PROBE)], env=probe_env,
                                    stdout=subprocess.PIPE, text=True)
            def stop_probe():
                proc.terminate()
                proc.wait(timeout=5)
            stack.callback(stop_probe)
            probe_port = int(proc.stdout.readline())
            with urlopen(f"http://127.0.0.1:{probe_port}/markers", timeout=8) as response:
                actual = json.load(response)
                report["http_status"] = response.status
            end = time.monotonic()
            report["events"]["app_read_utc"] = utc()
            report["app_response"] = actual
            target_dt = datetime.fromisoformat(target).replace(tzinfo=timezone.utc)
            keep = [m for m in ledger if datetime.fromisoformat(m["ack_utc"]) < target_dt]
            source_rows = sql(source, "SELECT seq,DATE_FORMAT(written,'%Y-%m-%dT%H:%i:%s.%fZ') "
                              f"FROM rehearsal.markers WHERE run_id=UNHEX('{run_id}') ORDER BY seq")
            report["source_rows"] = [line.split("\t") for line in source_rows.splitlines()]
            if (report["source_uuid"] == report["restored_uuid"] or len(keep) != 2 or
                    report["source_rows"] != [[str(m["seq"]), m["written_utc"]] for m in ledger] or
                    actual != {"run_id": run_id, "rows": [[report["restored_uuid"], str(m["seq"]),
                                m["written_utc"]] for m in keep]}):
                raise RuntimeError("Restored response does not match the expected database and marker boundary")
            last = datetime.fromisoformat(keep[-1]["ack_utc"])
            report["metrics"] = {"rpo_ack_seconds": (datetime.fromisoformat(ledger[-1]["ack_utc"])-last).total_seconds(),
                                 "incident_to_restored_ack_seconds": (datetime.fromisoformat(report["events"]["incident_utc"])-last).total_seconds(),
                                 "rto_app_seconds": round(end-begin, 6), "missing_sequences": [3, 4]}
        report["passed"] = True
    finally:
        report["finished_utc"] = utc()
        (out/"run.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path, help="New directory for measurements")
    main(parser.parse_args().output)

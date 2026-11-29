"""Local process lifecycle and permission-checked secret initialization."""
import argparse
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import secrets
import shutil
import signal
import stat
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import ProxyHandler, Request, build_opener

import psutil

from models import ROOT

HTTP = build_opener(ProxyHandler({}))


def assert_private(path, kind):
    info = path.lstat()
    if not kind(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
        raise ValueError(f"State must be owned by this user and private: {path}")


def write_once(path, value):
    try:
        with path.open("x") as handle:
            handle.write(value)
    except FileExistsError:
        pass
    assert_private(path, stat.S_ISREG)


def init(base, mode):
    base.mkdir(parents=True, exist_ok=True, mode=0o700)
    assert_private(base, stat.S_ISDIR)
    state = base / mode
    state.mkdir(exist_ok=True, mode=0o700)
    assert_private(state, stat.S_ISDIR)
    for name in ("store.key", "access.key"):
        write_once(state / name, secrets.token_hex(32) + "\n")
    defaults = {"thumbnail_size":128, "thumbnail_quality":75, "max_bytes":5242880,
                "retain_original":False, "shortlist_threshold":0.39, "review_threshold":0.55,
                "ambiguity_margin":0.08}
    write_once(state / "config.json", json.dumps(defaults, indent=2) + "\n")
    for name in ("spectre.sqlite", "operator.log", "process.json", "operator.lock"):
        path = state / name
        if path.exists() or path.is_symlink():
            assert_private(path, stat.S_ISREG)
    return state


@contextmanager
def locked(state):
    with (state / "operator.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def active(state):
    try:
        data = json.loads((state / "process.json").read_text())
        process = psutil.Process(data["pid"])
        if process.status() != psutil.STATUS_ZOMBIE and process.create_time() == data["created"]:
            return process, data["port"]
    except (OSError, ValueError, KeyError, psutil.NoSuchProcess):
        pass
    return None, None


def local_url(port):
    return f"http://127.0.0.1:{port}"


def request(port, action=None, token=None):
    if action is None:
        req = Request(local_url(port) + "/health")
    else:
        req = Request(local_url(port) + "/api/v1", json.dumps({"action":action}).encode(),
                      {"Content-Type":"application/json", "X-Spectre-Access":token})
    with HTTP.open(req, timeout=3) as response:
        return json.load(response)


def command_env(state, args, kujo, command=""):
    runtime = subprocess.check_output([kujo, "--version"], text=True).strip()
    if runtime.split()[-1].split(".")[:2] != ["1", "10"]:
        raise ValueError(f"This release requires Kujo 1.10.x, found {runtime}")
    return {**os.environ, "SPECTRE_STATE":str(state), "SPECTRE_MODE":args.mode,
            "SPECTRE_PORT":str(args.port), "SPECTRE_KUJO_VERSION":runtime,
            "SPECTRE_PYTHON":sys.executable, "SPECTRE_KUJO":kujo, "SPECTRE_COMMAND":command, "TMPDIR":str(state)}


def start(state, args, kujo):
    current, port = active(state)
    if current:
        print(local_url(port))
        return
    launch = [kujo,"run","server.kujo"]
    environment = command_env(state,args,kujo)
    instance = secrets.token_hex(16)
    environment["SPECTRE_INSTANCE"] = instance
    log = state / "operator.log"
    with log.open("w") as handle:
        child = subprocess.Popen(launch, cwd=ROOT, env=environment, stdin=subprocess.DEVNULL,
                                 stdout=handle, stderr=subprocess.STDOUT, start_new_session=True)
    process = psutil.Process(child.pid)
    try:
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline and child.poll() is None:
            try:
                if request(args.port).get("instance") != instance:
                    raise ValueError("A different service is using this port.")
                secret = (state / "access.key").read_text().strip()
                if request(args.port, "state", secret)["mode"] == args.mode and child.poll() is None:
                    (state / "process.json").write_text(json.dumps({
                        "pid":child.pid,"created":process.create_time(),"port":args.port}))
                    print(local_url(args.port))
                    return
            except (URLError, TimeoutError, KeyError, ValueError):
                time.sleep(0.06)
    finally:
        if not active(state)[0] and child.poll() is None:
            os.killpg(child.pid, signal.SIGTERM)
    raise ValueError(f"Workstation failed to start. Inspect {log}.")


def stop(process):
    children = process.children(recursive=True)
    try:
        process.terminate()
        process.wait(timeout=1)
    except psutil.TimeoutExpired:
        process.kill()
        process.wait(timeout=3)
    except psutil.NoSuchProcess:
        pass
    for child in children:
        try:
            if child.is_running() and child.status() != psutil.STATUS_ZOMBIE:
                child.terminate()
        except psutil.NoSuchProcess:
            pass


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("init","start","stop","status","access","open","models",
                        "seed","reset","backup","prune","integrity","diagnostics","test","bench","models-update"))
    parser.add_argument("--mode", choices=("live","demo"), default="live")
    parser.add_argument("--state-root", type=Path, default=ROOT / ".state")
    parser.add_argument("--port", type=int)
    args = parser.parse_args()
    if args.port is None:
        args.port = 8740 if args.mode == "live" else 8741
    if not 1024 <= args.port <= 65535:
        raise ValueError("Choose a port from 1024 to 65535.")
    kujo = shutil.which("kujo")
    if args.command in ("models","test","bench"):
        script = {"models":["native/models.py"],"test":["-m","unittest","discover","-s","tests","-v"],
                  "bench":["tests/benchmark.py"]}[args.command]
        return subprocess.call([sys.executable,*script], cwd=ROOT)
    state = init(args.state_root.absolute(), args.mode)
    token = (state / "access.key").read_text().strip()
    if args.command == "access":
        print(token)
        return 0
    if args.command == "init":
        print(state)
        return 0
    if kujo is None:
        raise ValueError("Install Kujo 1.10.x before running the workstation.")
    with locked(state):
        process, port = active(state)
        if args.command == "start":
            start(state,args,kujo)
        elif args.command == "stop":
            if process:
                stop(process)
            (state / "process.json").unlink(missing_ok=True)
            print("Stopped")
        elif args.command == "status":
            print(local_url(port) if process else "Stopped")
            return 0 if process else 1
        elif args.command == "open":
            if not process:
                raise ValueError("Start the workstation first.")
            subprocess.run(["open",local_url(port)], check=True)
        elif args.command in ("integrity","diagnostics"):
            if not process:
                raise ValueError("Start the workstation first.")
            value = request(port,"verify" if args.command == "integrity" else "diagnostics",token)
            print(json.dumps(value, indent=2))
            return int(args.command == "integrity" and not value["valid"])
        else:
            command = "seed" if args.command == "reset" else args.command
            if command == "models-update":
                if process:
                    raise ValueError("Stop this workstation before updating pinned models.")
                subprocess.run([sys.executable,"native/models.py","install"],cwd=ROOT,check=True)
                if not (state / "spectre.sqlite").is_file():
                    return 0
                command = "model-receipt"
            if command == "seed" and (args.mode != "demo" or process):
                raise ValueError("Seed/reset requires a stopped demo instance.")
            if command in ("backup","prune") and not (state / "spectre.sqlite").is_file():
                raise ValueError("Start the workstation once before running maintenance.")
            args.port = port or args.port
            subprocess.run([kujo,"run","server.kujo"],check=True,cwd=ROOT,
                           env=command_env(state,args,kujo,command))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))

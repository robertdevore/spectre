import base64
import json
import os
from pathlib import Path
import socket
import subprocess
from urllib.error import HTTPError
from urllib.request import Request, build_opener, ProxyHandler
import uuid

ROOT = Path(__file__).resolve().parents[1]
HTTP = build_opener(ProxyHandler({}))
PHRASE = "fixture-use-only-zulu-delta-8361"


def port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def fixture(name):
    return base64.b64encode((ROOT / "fixtures" / f"{name}.webp").read_bytes()).decode()


class Station:
    def __init__(self, directory, mode="live"):
        self.port = port()
        self.mode = mode
        self.directory = Path(directory)
        self.url = f"http://127.0.0.1:{self.port}"
        self.state = self.directory / self.mode

    def command(self, cmd, **kwargs):
        result = subprocess.run([str(ROOT / "spectre"),cmd,"--mode",self.mode,"--state-root",
                                 str(self.directory),"--port",str(self.port)],cwd=ROOT,
                                text=True,capture_output=True,**kwargs)
        if result.returncode:
            raise RuntimeError(f"{cmd}: {result.stderr.strip()}")
        return result

    def send(self, action, data=None, *, auth=True, headers=None, expected=200, timeout=32):
        request_headers = {"Content-Type":"application/json"}
        if auth:
            request_headers["X-Spectre-Access"] = (self.state / "access.key").read_text().strip()
        if headers:
            request_headers.update(headers)
        message = json.dumps({"action":action,"data":data or {}}).encode()
        request = Request(self.url + "/api/v1", message, request_headers)
        try:
            response = HTTP.open(request,timeout=timeout)
        except HTTPError as error:
            response = error
        with response:
            output = json.load(response)
            assert response.status == expected, (action,response.status,output.get("error") if isinstance(output,dict) else None)
            return output

    def job(self, name, **kwargs):
        return self.send("job", {"id":str(uuid.uuid4()),"image":fixture(name),**kwargs})

    def subject(self, **kwargs):
        return self.send("subject_create",{"name":"Fixture dossier","consent":True,
            "consent_record":"Documented synthetic enrollment for this evaluation",
            "scope":"comparison_export",**kwargs})["id"]

    def __enter__(self):
        self.command("start")
        return self

    def __exit__(self, *args):
        self.command("stop")

"""Pinned OpenCV Zoo artifacts. Network access is limited to explicit installation."""
import hashlib
import json
from pathlib import Path
import sys
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "models/manifest.json").read_text())
MODELS = MANIFEST["models"]


def verified(model):
    path = ROOT / "models" / model["file"]
    if not path.is_file() or path.stat().st_size != model["bytes"]:
        return False
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest() == model["sha256"]


def install(model):
    if verified(model):
        return
    path = ROOT / "models" / model["file"]
    url = "https://media.githubusercontent.com/media/opencv/opencv_zoo/"
    url += f"{MANIFEST['revision']}/models/{model['directory']}/{model['file']}"
    from tempfile import NamedTemporaryFile
    with NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
    try:
        with urlopen(url, timeout=60) as response, temp.open("wb") as output:
            digest = hashlib.sha256()
            remaining = model["bytes"]
            while chunk := response.read(min(1 << 20, remaining + 1)):
                remaining -= len(chunk)
                if remaining < 0:
                    raise ValueError("Model size exceeded")
                digest.update(chunk)
                output.write(chunk)
        if remaining or digest.hexdigest() != model["sha256"]:
            raise ValueError("Model checksum or size mismatch")
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["install"]:
        for item in MODELS:
            install(item)
    for item in MODELS:
        valid = verified(item)
        print(f"{item['name']} {item['version']}: {'verified' if valid else 'missing or invalid'}")
        if not valid:
            sys.exit(1)

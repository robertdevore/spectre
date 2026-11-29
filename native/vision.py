"""One bounded, offline OpenCV invocation per probe. Inputs and outputs use pipes."""
from base64 import b64decode, b64encode
import binascii
from io import BytesIO
import hashlib
import json
import math
import sys
import time
import warnings

from models import MODELS, ROOT, verified

MAX_PIXELS = 24_000_000
MAX_INPUT = 5 * 1024 * 1024
MODEL = "YuNet-2023mar / SFace-2021dec-f32"


class InputError(ValueError):
    pass


def b64(raw):
    return b64encode(raw).decode("ascii")


def webp(image, quality):
    buffer = BytesIO()
    image.save(buffer, "WEBP", quality=quality, method=4)
    return buffer.getvalue()


def decode(raw):
    from PIL import Image, ImageOps
    Image.MAX_IMAGE_PIXELS = MAX_PIXELS
    formats = ("JPEG", "PNG", "WEBP")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(raw), formats=formats) as image:
                if image.width * image.height > MAX_PIXELS:
                    raise InputError("Image exceeds the 24 megapixel limit.")
                if getattr(image, "n_frames", 1) != 1:
                    raise InputError("Select a single-frame image.")
                image.verify()
            with Image.open(BytesIO(raw), formats=formats) as image:
                image.load()
                return ImageOps.exif_transpose(image).convert("RGB"), image.format
    except InputError:
        raise
    except (OSError, ValueError, Image.DecompressionBombError, Image.DecompressionBombWarning,
            SyntaxError, OverflowError) as error:
        raise InputError("The file is corrupt or unsupported. Use JPEG, PNG or WebP.") from error


def analyze(data):
    from PIL import Image
    import cv2
    import numpy as np

    started = time.perf_counter()
    cv2.setNumThreads(2)
    limit = data.get("max_bytes", MAX_INPUT)
    try:
        raw = b64decode(data["image"], validate=True)
    except (binascii.Error, ValueError, TypeError) as error:
        raise InputError("Invalid image encoding.") from error
    if not 0 < len(raw) <= limit <= MAX_INPUT:
        raise InputError("Image is empty or exceeds the configured size limit.")
    image, source_format = decode(raw)
    width, height = image.size
    image.thumbnail((960, 960), Image.Resampling.LANCZOS)
    w, h = image.size
    rgb = np.asarray(image)
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    preview = b64(webp(image, 78))
    prepared = time.perf_counter()
    if not verified(MODELS[0]):
        raise InputError("YuNet model missing or invalid. Run the model verification command.")
    detector = cv2.FaceDetectorYN.create(
        str(ROOT / "models" / MODELS[0]["file"]), "", (w, h), 0.80, 0.3, 100, 0, 0
    )
    model_ready = time.perf_counter()
    _, detections = detector.detect(bgr)
    detected = time.perf_counter()
    faces = [] if detections is None else sorted(detections, key=lambda row: (row[0], row[1]))
    boxes = [
        {"box": [round(float(v), 6) for v in row[:4] / [w, h, w, h]],
         "points": [[round(float(x) / w, 6), round(float(y) / h, 6)]
                    for x, y in row[4:14].reshape(5, 2)],
         "confidence": round(float(row[14]), 4)}
        for row in faces
    ]
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    result = {
        "width": width, "height": height, "preview_width": w, "preview_height": h,
        "bytes": len(raw), "format": source_format, "preview": preview, "faces": boxes,
        "model": MODEL, "decode_ms": round((prepared - started) * 1000, 2),
        "detector_load_ms": round((model_ready - prepared) * 1000, 2),
        "detect_ms": round((detected - model_ready) * 1000, 2),
    }
    if not faces:
        return result | {"status": "no_face", "warnings": ["No face detected."]}
    index = data.get("face")
    if index is None and len(faces) > 1:
        return result | {"status": "select_face", "warnings": ["Select the intended face."]}
    index = 0 if index is None else index
    if type(index) is not int or not 0 <= index < len(faces):
        raise InputError("The selected face was not detected.")
    face = faces[index]
    raw_x, raw_y, fw, fh = map(int, face[:4])
    x, y = max(0, raw_x), max(0, raw_y)
    crop = gray[y:min(raw_y + fh, h), x:min(raw_x + fw, w)]
    if crop.size == 0:
        raise InputError("The detected face falls outside the usable image.")
    sharpness = float(cv2.Laplacian(crop, cv2.CV_64F).var())
    brightness = float(crop.mean())
    quality = {"sharpness": round(sharpness, 2), "brightness": round(brightness, 2),
               "face_px": min(fw, fh)}
    alerts = []
    if min(fw, fh) < 48:
        alerts.append("Face is too small for reliable comparison.")
    if sharpness < 35:
        alerts.append("Face is soft or blurred.")
    if brightness < 45 or brightness > 220:
        alerts.append("Face exposure is outside the accepted range.")
    result.update(selected=index, quality=quality, warnings=alerts)
    if alerts:
        return result | {"status": "poor_quality"}
    embed_started = time.perf_counter()
    if not verified(MODELS[1]):
        raise InputError("SFace model missing or invalid. Run the model verification command.")
    recognizer = cv2.FaceRecognizerSF.create(str(ROOT / "models" / MODELS[1]["file"]), "", 0, 0)
    loaded = time.perf_counter()
    aligned = recognizer.alignCrop(bgr, face)
    vector = recognizer.feature(aligned).ravel()
    norm = float(np.linalg.norm(vector))
    if not np.isfinite(norm) or norm <= 0 or vector.size != 128:
        raise RuntimeError("Invalid model output")
    finished = time.perf_counter()
    aligned_image = Image.fromarray(cv2.cvtColor(aligned, cv2.COLOR_BGR2RGB))
    size = data.get("thumbnail_size", 128)
    quality = data.get("thumbnail_quality", 75)
    display = aligned_image.resize((size, size), Image.Resampling.LANCZOS)
    thumbnail = webp(display, quality)
    result.update(
        status="ready", aligned=b64(thumbnail), thumbnail_bytes=len(thumbnail),
        vector=(vector / norm).round(7).tolist(),
        digest=hashlib.sha256(f"{width}x{height}|{index}|".encode() + image.tobytes()).hexdigest(),
        quality_ms=round((embed_started - detected) * 1000, 2),
        embed_load_ms=round((loaded - embed_started) * 1000, 2),
        embed_ms=round((finished - loaded) * 1000, 2),
    )
    return result


def system(state_path, check_models):
    import psutil
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage(state_path)
    result = {
        "cpu_percent": psutil.cpu_percent(interval=0.15), "memory_used": memory.used,
        "memory_total": memory.total, "disk_free": disk.free, "disk_total": disk.total,
    }
    if check_models:
        result["models"] = [{**entry, "verified": verified(entry)} for entry in MODELS]
    return result


def package_key(data):
    phrase = data["phrase"]
    salt = data["salt"]
    if not isinstance(phrase, str) or not 16 <= len(phrase) <= 256:
        raise InputError("Use an export passphrase of 16 to 256 characters.")
    if not isinstance(salt, str) or not 20 <= len(salt) <= 128:
        raise InputError("Invalid package salt.")
    return {"key": b64(hashlib.scrypt(phrase.encode(), salt=salt.encode(),
                                      n=32768, r=8, p=1, maxmem=64 << 20))}


def verify_thumbnail(data):
    raw = b64decode(data["image"], validate=True)
    image, source = decode(raw)
    if source != "WEBP" or image.width != image.height or image.width not in (96, 128, 160, 224):
        raise InputError("Invalid thumbnail dimensions or format.")
    supplied = data["quality"]
    quality = {}
    for name, maximum in (("brightness", 255), ("sharpness", 1_000_000), ("face_px", 960)):
        value = supplied.get(name)
        if type(value) not in (float, int) or not math.isfinite(value) or not 0 <= value <= maximum:
            raise InputError("Invalid quality measurement.")
        quality[name] = value
    encoded = webp(image, 80)
    return {"image": b64(encoded), "bytes": len(encoded), "quality": quality}


def main():
    try:
        action = sys.argv[1]
        if action in ("system", "telemetry"):
            result = system(sys.argv[2], action == "system")
        else:
            data = json.loads(sys.stdin.buffer.read(8 * 1024 * 1024 + 1))
            operations = {"analyze": analyze, "package_key": package_key, "thumbnail": verify_thumbnail}
            result = operations[action](data)
        print(json.dumps(result, allow_nan=False, separators=(",", ":")))
    except InputError as error:
        print(json.dumps({"error": str(error)}))
    except Exception:
        print('{"error":"The local worker failed. Check dependencies and verify models.","worker_failed":true}')


if __name__ == "__main__":
    main()

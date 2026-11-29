"""Record the approved transcript with ElevenLabs Brian. Cache each exact take."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import urllib.error
import urllib.request

PROJECT = Path(__file__).resolve().parents[1]
VOICE = "nPczCjzI2devNBz1zQrb"
MODEL = "eleven_multilingual_v2"


def paragraphs():
    return [part.strip().split("\n", 1)[1].strip() for part in re.split(r"^## ", (PROJECT / "transcript.md").read_text(), flags=re.M)[1:]]


def credentials():
    key = os.environ.get("ELEVENLABS_API_KEY")
    if key:
        return key
    result = subprocess.run(["security","find-generic-password","-w","-s","kujo-videoops-elevenlabs",
                             "-a","videoops"],text=True,capture_output=True)
    if result.returncode:
        raise RuntimeError("ElevenLabs credential unavailable.")
    return result.stdout.strip()


def duration(path):
    return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration",
                 "-of","default=noprint_wrappers=1:nokey=1",str(path)],text=True))


class DirectRequest(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def main():
    takes = PROJECT / "assets/takes"
    takes.mkdir(parents=True, exist_ok=True)
    output = []
    token = None
    opener = urllib.request.build_opener(DirectRequest())
    for index, text in enumerate(paragraphs(), 1):
        query = {"text":text,"model_id":MODEL,"voice_settings":{
            "stability":.49,"similarity_boost":.79,"style":.15,"speed":.95,"use_speaker_boost":True}}
        digest = hashlib.sha256(json.dumps([VOICE,query],sort_keys=True).encode()).hexdigest()[:14]
        path = takes / f"{index:02}-{digest}.mp3"
        if not path.is_file():
            if "--generate" not in sys.argv:
                raise RuntimeError("A cached take is missing. Use --generate for an authorized ElevenLabs call.")
            token = token or credentials()
            req = urllib.request.Request(
                f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}?output_format=mp3_44100_128",
                data=json.dumps(query).encode(),headers={"Content-Type":"application/json","xi-api-key":token,
                                                         "Accept":"audio/mpeg"})
            try:
                with opener.open(req,timeout=45) as response:
                    audio = response.read(3_000_000)
            except urllib.error.HTTPError as exc:
                result = json.loads(exc.read(8192))
                detail = result.get("detail", {})
                status = detail.get("status","unknown") if isinstance(detail,dict) else "unknown"
                raise RuntimeError(f"ElevenLabs rejected take {index}: HTTP {exc.code}, {status}") from None
            path.write_bytes(audio)
        output.append({"cue":index,"text":text,"path":str(path.relative_to(PROJECT)),
                       "seconds":round(duration(path),4),"voice":"Brian","model":MODEL})
    (PROJECT / "assets/voice-timing.json").write_text(json.dumps(output,indent=2)+"\n")
    print(json.dumps([{"cue":item["cue"],"duration":item["seconds"]} for item in output]))


if __name__ == "__main__":
    main()

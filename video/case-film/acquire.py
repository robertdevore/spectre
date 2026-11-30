"""Acquire the score and stock narration against the existing ElevenLabs quota."""
from pathlib import Path
import json
import sys
import urllib.request
import urllib.error

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "tools"))
from voice import credentials, DirectRequest, VOICE


def main(kind, root=ROOT):
    score = kind == "score"
    dest = root / ("assets/case-score.mp3" if score else f"assets/voice-{kind}.mp3")
    if dest.exists():
        return
    if score:
        payload = {
            "prompt":(root/"music-brief.txt").read_text().strip(),
            "music_length_ms":45000, "model_id":"music_v2_5", "force_instrumental":True,
        }
        endpoint = "music?output_format=mp3_48000_192"
    else:
        index = int(kind)-1
        paragraphs = (root/"transcript.md").read_text().strip().split("\n\n")[1:]
        payload = {
            "text":paragraphs[index], "model_id":"eleven_multilingual_v2",
            "voice_settings":{"stability":.56,"similarity_boost":.8,"style":.12,"speed":.97,"use_speaker_boost":True},
        }
        endpoint = f"text-to-speech/{VOICE}?output_format=mp3_44100_128"
    request = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/{endpoint}", data=json.dumps(payload).encode(),
        headers={"xi-api-key":credentials(),"Content-Type":"application/json","Accept":"audio/mpeg"},
    )
    try:
        response = urllib.request.build_opener(DirectRequest()).open(request, timeout=150)
    except urllib.error.HTTPError as error:
        detail = json.loads(error.read(8192)).get("detail", {})
        detail = detail if isinstance(detail,dict) else {}
        print(f"ElevenLabs {kind}: HTTP {error.code} ({detail.get('status','unknown')})", file=sys.stderr)
        raise SystemExit(1)
    with response:
        audio = response.read(5_000_000)
        if len(audio)<10_000 or not response.headers.get("Content-Type","").startswith("audio/"):
            raise ValueError("Invalid audio response")
        dest.write_bytes(audio)
        print(f"{kind}: {len(audio)} bytes")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]).resolve() if len(sys.argv)>2 else ROOT)

"""Author the seven-shot HyperFrames timeline and optional readable subtitles."""
from html import escape
import json
from pathlib import Path
import subprocess

from audio import SCENES

PROJECT = Path(__file__).resolve().parents[1]
VERSION = (PROJECT.parent / "VERSION").read_text().strip()


def img(src, name, position, css="", label=""):
    a = escape(label)
    return f'<div class="media {css}" style="{position}" data-layout-allow-overlap><img src="assets/{src}" alt="{a}" id="{name}"></div>'


def copy(text, body=None, extra="", position=""):
    parts = f"<h2>{text}</h2>"
    if body:
        parts += f"<p>{body}</p>"
    return f'<div class="copy" style="{position}" data-layout-allow-overlap>{parts}{extra}</div>'


def label(text, position):
    return f'<div class="annotation" style="{position}" data-layout-allow-overlap>{text}</div>'


def rail():
    return '<div class="rail" data-layout-allow-overlap><div class="signature"><img src="assets/mark.svg" alt="">SPECTRE</div><div class="technical">SYNTHETIC DEMONSTRATION</div></div>'


def scenes():
    live_duration = float(subprocess.check_output([
        "ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",
        str(PROJECT / "assets/live-selection.mp4"),
    ],text=True))
    playback_rate = round(live_duration / 3.47,3)
    intro = (
       img("operations.png","intro-workspace","left:816px;top:194px;width:1040px;height:780px", "intro-media", "Synthetic case in the SPECTRE workstation")
       +'<div class="ink" data-layout-allow-overlap></div>'
       +'<div class="copy" data-layout-allow-overlap style="top:338px;width:800px"><h1 style="font-size:132px;letter-spacing:.055em">SPECTRE</h1><p>Local face analysis<br>and comparison.</p></div>'
       +'<div class="guide"></div>'
       +f'<div class="tag">WORKSTATION / v{VERSION}</div>'
    )
    ingest = (
       copy("Analyze<br>a photo.", "Inspect the face bounds and landmarks.")
       +img("selection.png","intake-selection","left:778px;top:216px;width:1024px;height:646px","still-cut",
           "Real multi-face detection from the synthetic demo")
       +'<div class="media live-cut" style="left:778px;top:216px;width:1024px;height:646px" data-layout-allow-overlap>'
        '<video id="live-vision" class="clip" muted playsinline src="assets/live-selection.mp4" '
        f'data-start="0.35" data-duration="3.47" data-playback-rate="{playback_rate}" data-track-index="2"'
        ' data-layout-allow-overflow style="object-fit:cover;object-position:50% 28%"></video></div>'
       +label("Select the face to analyze.", "left:832px;top:868px;")
       +'<div class="tag clip-note" style="left:1343px;bottom:111px;font-size:28px">CONDENSED PLAYBACK</div>'
    )
    scoped = (
       copy("Set the<br>scope.", "Use an authorized case or registry.",
            '<div class="callouts"><span>Active consent required</span></div>')
       +img("case.png","scope-case","left:1102px;top:231px;width:710px;height:540px","scope-secondary","Authorized subjects and case timeline")
       +img("scope.png","scope-controls","left:800px;top:257px;width:340px;height:602px","scope-primary","Scope selector and operator authorization")
       +label("Selected case only", "left:1242px;top:820px;")
    )
    review = (
       copy("Review the<br>candidate.", "Compare both aligned faces.",
            '<div class="callouts"><span>Raw similarity score</span><span>Operator decision</span></div>')
       +img("comparison.png","review-pair","left:808px;top:244px;width:660px;height:555px","compare-main","Enlarged aligned face comparison with measured quality")
       +img("decision.png","review-dossier","left:1488px;top:421px;width:316px;height:482px","compare-follow","SPECTRE manual candidate review")
    )
    receipt = (
       copy("Check the<br>record.", "Reopen the operation. Verify its receipt.")
       +img("case.png","history-case","left:791px;top:226px;width:1063px;height:666px","ledger-base","Real timeline for a synthetic case")
       +img("receipt.png","history-receipt","left:1052px;top:412px;width:748px;height:432px","ledger-front","Evidence receipts for the operation")
    )
    local = (
       copy("Keep data<br>local.", None,
            '<div class="callouts"><span>Probe images discarded by default</span><span>Stored references encrypted</span><span>Revocation removes references</span></div>')
       +img("revocation.png","privacy-dossier","left:808px;top:243px;width:994px;height:530px","privacy-panel","Revoked synthetic subject with no retained references")
       +label("Revoked enrollment", "left:1092px;top:853px;")
    )
    close = (
       '<div class="markfield" data-layout-allow-overlap></div>'
       '<div class="lockup" data-layout-allow-overlap><img src="assets/mark.svg" alt=""><h2>SPECTRE</h2>'
       '<p>Try the synthetic demo.</p><code class="command">./spectre start --mode demo</code></div>'
       +f'<div class="tag">LOCAL WORKSTATION / v{VERSION}</div>'
    )
    return [
      ("opening",intro,{"intro":True,"entries":[[".copy p",.48,0,0,21]],"line":.92}),
      ("analyze",ingest,{"entries":[[".copy h2,.copy p",.13,.24,20,12],[".annotation",4.15,0,0,13],[".clip-note",.35,0,0,4]],"cross":3.52,"flash":True}),
      ("scope",scoped,{"entries":[[".copy h2,.copy p",.13,.20,0,23],[".scope-secondary",.53,0,45,5],
        [".scope-primary",1.1,0,-28,0],[".callouts span",2.1,0,0,16],[".annotation",3.2,0,10,0]],"flash":True}),
      ("review",review,{"entries":[[".copy h2,.copy p",.14,.21,0,22],[".compare-main",.47,0,22,0],
        [".callouts span",2.0,2.2,0,17],[".compare-follow",5.35,0,30,12]],"flash":True}),
      ("evidence",receipt,{"entries":[[".copy h2,.copy p",.16,.22,0,22],[".ledger-base",.42,0,27,0],
        [".ledger-front",2.7,0,0,30]],"flash":True}),
      ("privacy",local,{"entries":[[".copy h2",.13,0,0,22],[".privacy-panel",.52,0,30,0],
        [".callouts span",.90,1.8,0,15],[".annotation",5.25,0,0,15]],"flash":True}),
      ("demo",close,{"entries":[[".lockup img",.12,0,0,16],[".lockup h2",.36,0,0,15],
        [".lockup p",.99,0,0,18],[".command",1.72,0,0,14]],"flash":True}),
    ]


def srt_time(seconds):
    ms = round(seconds*1000)
    return f"{ms//3600000:02d}:{(ms//60000)%60:02d}:{(ms//1000)%60:02d},{ms%1000:03d}"


def subtitles():
    import re
    import textwrap
    cues = json.loads((PROJECT/"assets/voice-timing.json").read_text())
    lines = []
    for cue,start in zip(cues,SCENES):
        parts = re.split(r"(?<=[.!?])\s+",cue["text"])
        weight = sum(len(w) for w in parts)
        offset = start+.54
        for part in parts:
            end = offset + cue["seconds"]*len(part)/weight
            lines.append(f'{len(lines)+1}\n{srt_time(offset)} --> {srt_time(end)}\n'+"\n".join(textwrap.wrap(part,44)))
            offset = end
    (PROJECT/"spectre.en.srt").write_text("\n\n".join(lines)+"\n")


def main():
    hosts = []
    for (name,markup,settings),start,end in zip(scenes(),SCENES,SCENES[1:]):
        duration = round(end-start,3)
        inner = f'<template><style>#root{{position:absolute;inset:0}}</style>\n<div id="root" data-composition-id="{name}" data-width="1920" data-height="1080"><div id="film-{name}" class="film" data-layout-allow-overlap><div class="grid"></div>{markup}{rail()}<div class="break"></div></div></div>\n<script>window.spectreScene({json.dumps(name)},{duration},{json.dumps(settings)});</script>\n</template>\n'
        (PROJECT/f"compositions/{name}.html").write_text(inner)
        hosts.append(f'<div id="{name}" class="clip" data-start="{start}" data-duration="{duration}" data-track-index="1" data-track-kind="graphics" data-composition-id="{name}" data-composition-src="compositions/{name}.html" data-width="1920" data-height="1080"></div>')
    root = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>SPECTRE · One case, from image to receipt</title>
<link rel="icon" href="assets/mark.svg"><link rel="stylesheet" href="style.css"><script src="assets/gsap.min.js"></script><script src="motion.js"></script></head>
<body><main id="spectre-film" data-composition-id="spectre-film" data-width="1920" data-height="1080" data-duration="{SCENES[-1]}" data-fps="30">
'''+"\n".join(hosts)+f'''
<audio id="spectre-master" class="clip" src="assets/master.m4a" data-start="0" data-duration="{SCENES[-1]}" data-track-index="8" data-volume="1"></audio>
</main><script>window.__timelines["spectre-film"]=gsap.timeline({{paused:true}});</script></body></html>
'''
    (PROJECT/"index.html").write_text(root)
    subtitles()


if __name__ == "__main__":
    main()

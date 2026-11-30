"""Build the timeline from recorded case events and master the approved score."""
from html import escape
import json
from pathlib import Path
import sys
import wave

import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent))
from finish import RATE, command, probe, samples, srt_time

A = ROOT / "assets"
INTRO = 5.4
CLOSE = 5.6
REEL_LEAD_IN = 1.55


def host(name, start, duration, track=1):
    return (f'<div id="{name}" class="clip" data-start="{start:.6f}" data-duration="{duration:.6f}" '
            f'data-track-index="{track}" data-track-kind="graphics" data-composition-id="{name}" '
            f'data-composition-src="compositions/{name}.html" data-width="1920" data-height="1080"></div>')


def panel(references, match, comparison_time, candidate_time, confirm_time):
    # Hard cuts keep exactly one registry portrait visible at a time.
    ordered = [row for row in references if row["name"] != match["candidate"]]
    ordered.extend(row for row in references if row["name"] == match["candidate"])
    photos = "".join(
        f'<img src="assets/{escape(row["file"])}" alt="{escape(row["name"])}">'
        for row in ordered)
    name = escape(match["candidate"])
    count = match["evaluated"]
    result = f'''<template>
<style>#root{{position:absolute;inset:0}}</style>
<div id="root" data-composition-id="compare" data-width="1920" data-height="1080">
  <div id="registry-panel" class="scope-panel" data-layout-allow-overlap>
    <div class="scope-stripe"></div>
    <div class="reel-preview" data-layout-allow-overlap>
    <div class="panel-title mono">AUTHORIZED CASE REGISTRY</div>
    <div class="panel-status mono"><span class="live-dot"></span><span class="scope-ready">CASE SCOPE READY</span><span class="scope-active">COMPARISON IN PROGRESS</span></div>
    <div class="reel-window" data-layout-allow-overlap>
      <div class="reel-viewport" data-layout-allow-overlap>
        {photos}
        <div class="reel-beam"></div>
        <div class="reel-reticle"></div>
      </div>
    </div>
    <div class="reel-footer mono"><span>REFERENCE PREVIEW</span><span><strong>{len(ordered):02d}</strong> IN SCOPE</span></div>
    </div>
    <div class="result" data-layout-allow-overlap>
      <div class="result-top mono"><span class="live-dot"></span>TOP CANDIDATE RETURNED</div>
      <h2>{name}</h2>
      <div class="pair">
        <figure><img src="assets/matched-probe.webp" alt=""><figcaption class="mono">SELECTED FACE</figcaption></figure>
        <figure><img src="assets/matched-reference.webp" alt=""><figcaption class="mono">ENROLLED REFERENCE</figcaption></figure>
      </div>
      <div class="measure"><strong>{match["score"]:.3f}</strong><span class="mono">COSINE SIMILARITY</span></div>
      <div class="review-chip awaiting mono">{count} COMPARED · REVIEW PENDING</div>
      <div class="review-chip confirmed mono">{count} COMPARED · OPERATOR CONFIRMED</div>
    </div>
  </div>
</div>
<script>{{
  const tl=gsap.timeline({{paused:true}});
  const reveal={candidate_time:.6f};
  const decision={confirm_time:.6f};
  const comparison={comparison_time:.6f};
  tl.fromTo("#registry-panel",{{opacity:.30,x:34}},{{opacity:1,x:0,duration:.19,ease:"power3.out"}},0);
  const portraits=document.querySelectorAll("#registry-panel .reel-viewport img");
  const dwell=reveal/portraits.length;
  tl.set(portraits[0],{{visibility:"visible"}},0);
  for(let index=1;index<portraits.length;index++){{
    tl.set(portraits[index-1],{{visibility:"hidden"}},index*dwell);
    tl.set(portraits[index],{{visibility:"visible"}},index*dwell);
  }}
  tl.set("#registry-panel .scope-ready",{{opacity:0}},comparison);
  tl.set("#registry-panel .scope-active",{{opacity:1}},comparison);
  tl.fromTo("#registry-panel .reel-beam",{{opacity:0,y:0}},{{opacity:.85,y:354,duration:reveal-comparison,ease:"none"}},comparison);
  tl.fromTo("#registry-panel .scope-stripe",{{opacity:.35}},{{opacity:1,duration:.33,ease:"sine.inOut"}},comparison);
  tl.set("#registry-panel .reel-preview",{{visibility:"hidden"}},reveal);
  tl.fromTo("#registry-panel .result",{{opacity:0,y:11}},{{opacity:1,y:0,duration:.29,ease:"power3.out"}},reveal);
  tl.fromTo("#registry-panel",{{borderColor:"#d2f5d6"}},{{borderColor:"#8eac95",duration:.55,ease:"sine.out"}},reveal);
  tl.fromTo("#registry-panel .pair",{{opacity:.68,scale:.977}},{{opacity:1,scale:1,duration:.32,ease:"power3.out"}},reveal);
  tl.fromTo("#registry-panel .result .live-dot",{{scale:1.55}},{{scale:1,duration:.38,ease:"power2.out"}},reveal);
  tl.to("#registry-panel .awaiting",{{opacity:0,duration:.12}},decision);
  tl.fromTo("#registry-panel .confirmed",{{opacity:0,y:7}},{{opacity:1,y:0,duration:.22,ease:"power2.out"}},decision);
  window.__timelines.compare=tl;
}}</script>
</template>
'''
    (ROOT/"compositions/compare.html").write_text(result)


def build_html(live, lead_in, marks, proof_duration, seconds):
    start_compare=INTRO+marks["selected_scan"]-REEL_LEAD_IN
    close_at=INTRO+live+proof_duration
    main=f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>SPECTRE · Case 014</title>
<link rel="icon" href="assets/mark.svg"><link rel="stylesheet" href="style.css">
<script src="assets/gsap.min.js"></script><script>window.__timelines={{}};</script></head>
<body><main id="registry-film" data-composition-id="registry-film" data-width="1920" data-height="1080" data-fps="30" data-duration="{seconds:.6f}">
{host("open",0,INTRO+lead_in)}
<video id="case-footage" class="clip live-plate" src="assets/live-case.mp4" data-start="{INTRO+lead_in:.6f}" data-duration="{live-lead_in:.6f}" data-media-start="{lead_in:.6f}" data-track-index="2" muted playsinline data-layout-allow-overflow></video>
{host("compare",start_compare,INTRO+live-start_compare,3)}
{host("proof",INTRO+live,proof_duration)}
{host("close",close_at,CLOSE)}
<audio id="registry-master" class="clip" src="assets/mix.m4a" data-start="0" data-duration="{seconds:.6f}" data-track-index="5" data-volume="1"></audio>
</main><script>{{
  const edit=gsap.timeline({{paused:true}});
  edit.fromTo("#case-footage",{{scale:1}},{{scale:1.28,duration:.61,ease:"sine.inOut"}},{INTRO+max(0,marks["first_scan"]-.18):.6f});
  edit.to("#case-footage",{{scale:1,duration:.69,ease:"sine.inOut"}},{INTRO+marks["two_faces"]+.83:.6f});
  window.__timelines["registry-film"]=edit;
}}</script></body></html>
'''
    (ROOT/"index.html").write_text(main)


def voice_mix(marks, live, seconds):
    count=round(seconds*RATE)
    clock=np.arange(count)/RATE
    samples_voice=np.zeros(count,dtype=np.float32)
    proof_start=INTRO+live
    returned=INTRO+marks["candidate"]
    starts=[.37,max(INTRO+.32,returned-5.75),returned+.16,max(proof_start+.51,returned+5.02)]
    transcript=(ROOT/"transcript.md").read_text().strip().split("\n\n")[1:]
    captions=[]
    for index,start in enumerate(starts):
        phrase=samples(A/f"voice-{index+1}.mp3",1,"-af",
            "highpass=f=80,equalizer=f=2600:t=q:w=1.3:g=1.2,acompressor=threshold=0.11:ratio=2.1:attack=10:release=105")[:,0]
        active=phrase[np.abs(phrase)>.021]
        gain=min(2.4,.16/float(np.sqrt(np.mean(active**2))))
        offset=round(start*RATE)
        samples_voice[offset:offset+len(phrase)]+=phrase*gain
        captions.append(f"{index+1}\n{srt_time(start)} --> {srt_time(start+len(phrase)/RATE)}\n{transcript[index]}")
    (ROOT/"registry-cut.en.srt").write_text("\n\n".join(captions)+"\n")
    source=samples(ROOT.parent/"assets/case-score.mp3",2)
    source_start=round(max(0,13.0-returned)*RATE)
    tail_start=len(source)-count
    first=source[source_start:source_start+count]
    tail=source[tail_start:tail_start+count]
    cross=np.clip((clock-(proof_start+4.4))/2.0,0,1)
    cue=first*np.cos(np.pi*cross[:,None]/2)+tail*np.sin(np.pi*cross[:,None]/2)
    interval=RATE//40
    rms=np.sqrt(np.mean(samples_voice[:count//interval*interval].reshape(-1,interval)**2,axis=1))
    level=np.zeros_like(rms)
    for i,value in enumerate(rms):
        current=min(float(value)/.065,1)
        previous=level[i-1] if i else 0
        level[i]=previous+(current-previous)*(.48 if current>previous else .12)
    follower=np.interp(clock,np.arange(len(level))*interval/RATE,level)
    envelope=.79*(1-.39*follower)*np.clip(clock/.14,0,1)*np.clip((seconds-clock)/2.45,0,1)
    mix=cue*envelope[:,None]+np.column_stack((samples_voice,samples_voice))*.74
    (ROOT/"dist").mkdir(exist_ok=True)
    premaster=ROOT/"dist/premaster.wav"
    with wave.open(str(premaster),"wb") as handle:
        handle.setparams((2,2,RATE,0,"NONE","not compressed"))
        handle.writeframes((np.clip(mix,-1,1)*32767).astype("<i2").tobytes())
    command("-i",premaster,"-af","loudnorm=I=-16:TP=-1.7:LRA=8,aresample=48000",
            "-c:a","aac","-b:a","256k",A/"mix.m4a")


def main():
    take=json.loads((A/"case-timing.json").read_text())
    references=json.loads((A/"references.json").read_text())
    match=next(row for row in take["observations"] if row["status"]=="candidate")
    assert take["playback_rate"]==1 and match["evaluated"]==len(references)
    marks=take["marks_seconds"]
    lead_in=take["lead_in_frames"]/30
    start=marks["selected_scan"]-REEL_LEAD_IN
    panel(references,match,REEL_LEAD_IN,marks["candidate"]-start,marks["confirmation"]-start)
    live=int(probe(A/"live-case.mp4")["nb_frames"])/30
    proof_duration=9.0
    seconds=INTRO+live+proof_duration+CLOSE
    voice_mix(marks,live,seconds)
    build_html(live,lead_in,marks,proof_duration,seconds)
    print(json.dumps({"total_seconds":seconds,"live_seconds":live,"top_candidate_at_seconds":INTRO+marks["candidate"]}))


if __name__=="__main__":
    main()

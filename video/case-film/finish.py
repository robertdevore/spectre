"""Build the edit without resampling the timing of the live interaction."""
import json
from pathlib import Path
import subprocess
import wave

import numpy as np

ROOT = Path(__file__).resolve().parent
RATE = 48000
FPS = 30
INTRO_FRAMES = 108
OUTRO_FRAMES = 144
A = ROOT/"assets"
D = ROOT/"dist"


def command(*args):
    subprocess.run(["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-y",*map(str,args)],
                   cwd=ROOT,check=True)


def probe(path):
    return json.loads(subprocess.check_output(
        ["ffprobe","-v","error","-show_streams","-of","json",str(path)],text=True))["streams"][0]


def samples(path, channels, *filters):
    raw = subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",str(path),
        *filters,"-f","f32le","-ac",str(channels),"-ar",str(RATE),"-"])
    return np.frombuffer(raw,dtype="<f4").reshape(-1,channels)


def srt_time(seconds):
    value = round(seconds*1000)
    return f"{value//3600000:02d}:{(value//60000)%60:02d}:{(value//1000)%60:02d},{value%1000:03d}"


def mix(seconds, marks):
    live_offset = INTRO_FRAMES / FPS
    reveal = live_offset + marks["candidate"]
    voice_starts = [.53,live_offset+marks["two_faces"]+.09,reveal+.16]
    count = round(seconds*RATE)
    time = np.arange(count)/RATE
    voice = np.zeros(count,dtype=np.float32)
    transcript = (ROOT/"transcript.md").read_text().strip().split("\n\n")[1:]
    captions = []
    for index,start in enumerate(voice_starts):
        path=A/f"voice-{index+1}.mp3"
        phrase=samples(path,1,"-af","highpass=f=80,equalizer=f=2600:t=q:w=1.25:g=1.4,acompressor=threshold=0.11:ratio=2.1:attack=10:release=110")[:,0]
        rms=np.sqrt(np.mean(phrase[np.abs(phrase)>.024]**2))
        offset=round(start*RATE)
        voice[offset:offset+len(phrase)] += phrase*min(2.25,.163/float(rms))
        captions.append(f"{index+1}\n{srt_time(start)} --> {srt_time(start+len(phrase)/RATE)}\n{transcript[index]}")
    (ROOT/"case-014.en.srt").write_text("\n\n".join(captions)+"\n")

    cue=samples(A/"case-score.mp3",2)
    offset=round((32-reveal)*RATE)
    first=cue[:count]
    second=cue[offset:offset+count]
    fade=np.clip((time-(reveal-1.85))/1.25,0,1)
    score=first*np.cos(np.pi*fade[:,None]/2)+second*np.sin(np.pi*fade[:,None]/2)
    fade_out=np.clip((seconds-time)/1.8,0,1)
    fade_in=np.clip(time/.16,0,1)
    interval=RATE//40
    blocks=np.sqrt(np.mean(voice[:len(voice)//interval*interval].reshape(-1,interval)**2,axis=1))
    follow=np.zeros_like(blocks)
    for i,rms in enumerate(blocks):
        goal=min(float(rms)/.07,1)
        previous=follow[i-1] if i else 0.0
        follow[i]=previous+(goal-previous)*(.52 if goal>previous else .14)
    duck=1-.38*np.interp(time,np.arange(len(follow))*interval/RATE,follow)
    mix=score*(.67*fade_out*fade_in*duck)[:,None]+np.column_stack((voice,voice))*.74
    with wave.open(str(D/"premaster.wav"),"wb") as output:
        output.setparams((2,2,RATE,0,"NONE","not compressed"))
        output.writeframes((np.clip(mix,-1,1)*32767).astype("<i2").tobytes())
    command("-i",D/"premaster.wav","-af","loudnorm=I=-15.8:TP=-1.7:LRA=9,aresample=48000",
            "-c:a","aac","-b:a","256k",A/"mix.m4a")


def camera_cues(marks):
    return max(0,marks["first_scan"]-.22), marks["two_faces"]+1.18


def project(live_frames, marks):
    intro=INTRO_FRAMES/FPS
    live=live_frames/FPS
    end=(INTRO_FRAMES+live_frames)/FPS
    total=(INTRO_FRAMES+live_frames+OUTRO_FRAMES)/FPS
    timing=lambda value:f"{value:.6f}"
    push, pull = camera_cues(marks)
    source=f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>SPECTRE · Case 014</title>
<link rel="icon" href="assets/mark.svg"><link rel="stylesheet" href="style.css">
<script src="assets/gsap.min.js"></script><script>window.__timelines={{}};</script></head>
<body><main id="case-film" class="film" data-composition-id="case-film" data-width="1920" data-height="1080" data-fps="30" data-duration="{timing(total)}">
<div id="open" class="clip" data-start="0" data-duration="{intro}" data-track-index="1" data-track-kind="graphics" data-composition-id="open" data-composition-src="compositions/open.html" data-width="1920" data-height="1080"></div>
<video id="recorded-case" class="clip live-plate" muted playsinline src="assets/live-case.mp4" data-start="{intro}" data-duration="{timing(live)}" data-track-index="2"></video>
<div id="close" class="clip" data-start="{timing(end)}" data-duration="{OUTRO_FRAMES/FPS}" data-track-index="1" data-track-kind="graphics" data-composition-id="close" data-composition-src="compositions/close.html" data-width="1920" data-height="1080"></div>
<audio id="case-mix" class="clip" src="assets/mix.m4a" data-start="0" data-duration="{timing(total)}" data-track-index="5" data-volume="1"></audio>
</main><script>
{{
    const edit=gsap.timeline({{paused:true}});
    edit.fromTo("#recorded-case",{{scale:1}},{{scale:1.33,duration:.58,ease:"sine.inOut"}},{intro+push:.6f});
    edit.to("#recorded-case",{{scale:1,duration:.66,ease:"sine.inOut"}},{intro+pull:.6f});
    window.__timelines["case-film"]=edit;
}}
</script></body></html>
'''
    (ROOT/"index.html").write_text(source)
    return total


def assemble(live_frames, seconds, marks):
    push, pull = camera_cues(marks)
    def easing(at, length):
        return f"(1-cos(PI*clip((on-{at*FPS:.3f})/{length*FPS:.3f},0,1)))/2"
    zoom = f"1+.33*({easing(push,.58)}-{easing(pull,.66)})"
    camera = (
        f"scale=2880:1620:flags=lanczos,zoompan=z='{zoom}':"
        "x='(iw-iw/zoom)*.5':y='(ih-ih/zoom)*.54':d=1:s=1920x1080:fps=30"
    )
    bookends=D/"bookends.mp4"
    assert int(probe(bookends)["nb_frames"]) == INTRO_FRAMES + OUTRO_FRAMES
    filter_graph=(
        f"[0:v]split=2[open][close];[open]trim=end_frame={INTRO_FRAMES},setpts=PTS-STARTPTS,setsar=1[a];"
        f"[1:v]trim=end_frame={live_frames},setpts=PTS-STARTPTS,{camera},setsar=1[b];"
        f"[close]trim=start_frame={INTRO_FRAMES},setpts=PTS-STARTPTS,setsar=1[c];"
        "[a][b][c]concat=n=3:v=1:a=0[picture]"
    )
    full=D/"SPECTRE-Case-014.mp4"
    command("-i",bookends,"-i",A/"live-case.mp4","-i",A/"mix.m4a","-i","case-014.en.srt",
            "-filter_complex",filter_graph,"-map","[picture]","-map","2:a:0","-map","3:0",
            "-c:v","libx264","-preset","fast","-crf","17","-pix_fmt","yuv420p",
            "-c:a","copy","-c:s","mov_text","-metadata:s:s:0","language=eng","-disposition:s:0","0",
            "-metadata","title=SPECTRE | Case 014","-metadata","comment=Staged case with fictional images. Recorded live at original speed.",
            "-movflags","+faststart","-t",f"{seconds:.6f}",full)
    command("-i",full,"-map","0:v:0","-map","0:a:0","-map","0:s:0","-vf","scale=854:480:flags=lanczos,setsar=1",
            "-c:v","libx264","-preset","fast","-crf","22","-c:a","aac","-b:a","112k",
            "-c:s","copy","-movflags","+faststart",D/"SPECTRE-Case-014-480p.mp4")


def main():
    case=json.loads((A/"case-timing.json").read_text())
    media=probe(A/"live-case.mp4")
    assert media["r_frame_rate"]=="30/1" and case["playback_rate"]==1
    frames=int(media["nb_frames"])
    marks=case["marks_seconds"]
    seconds=project(frames,marks)
    mix(seconds,marks)
    assemble(frames,seconds,marks)


if __name__=="__main__":
    main()

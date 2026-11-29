"""Compose the original thriller score and mix it against the cached narration."""
import json
from pathlib import Path
import subprocess
import wave

import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
ASSETS = PROJECT / "assets"
RATE = 48000
BPM = 100
BEAT = 60 / BPM
SCENES = [0, 9.6, 20.4, 28.2, 39, 46.8, 55.8, 64.2]


def ffmpeg(*args):
    return subprocess.run(["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-y",*map(str,args)],
                          check=True,cwd=PROJECT)


def frequency(note):
    return 440 * 2 ** ((note - 69) / 12)


def shape(t, attack, release):
    return (1-np.exp(-t / attack)) * np.exp(-t / release)


def place(track, sample, start, gain=1, pan=0):
    offset = round(start * RATE)
    available = min(len(sample),len(track)-offset)
    if available <= 0:
        return
    stereo = np.sqrt([(1-pan)/2,(1+pan)/2])
    track[offset:offset+available] += np.outer(sample[:available], stereo*gain)


def clock(length):
    return np.arange(round(length*RATE),dtype=np.float32)/RATE


def write_stem(name, samples):
    path = ASSETS / f"{name}.wav"
    with wave.open(str(path),"wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes((np.clip(samples,-1,1)*32767).astype("<i2").tobytes())
    ffmpeg("-i",path,"-c:a","flac",ASSETS/f"{name}.flac")
    return path


def soundtrack():
    total = round(SCENES[-1]*RATE)
    score = np.zeros((total,2),dtype=np.float32)
    effects = np.zeros_like(score)
    rng = np.random.default_rng(41703)
    chords = [(40,47,52,55),(36,43,47,52),(45,52,55,60),(47,54,57,62)]
    bars = int(SCENES[-1]/(BEAT*4))+1
    for bar in range(bars):
        start = bar*4*BEAT
        chord = chords[(bar//2)%len(chords)] if start<55.8 else (40,47,52,59)
        for i,note in enumerate(chord):
            t = clock(3.8)
            f = frequency(note)
            color = np.sin(2*np.pi*f*t + .14*np.sin(t*10))
            color += .24*np.sin(2*np.pi*f*1.997*t)+.17*np.sin(2*np.pi*f*3.003*t)
            color *= np.minimum(t/.61,1)*np.minimum((3.8-t)/1.65,1)
            place(score,color,start,.041 if i>0 else .056,(-.55,.46,-.34,.31)[i])
        notes = (chord[0]+12,chord[2],None,chord[1]+12,None,chord[2]+12,chord[1],None)
        for i,note in enumerate(notes):
            if note is None:
                continue
            when = start+i*BEAT/2
            if 54.5<when<55.8 or when>61.2:
                continue
            t = clock(.43)
            f = frequency(note)
            pulse = np.sin(2*np.pi*f*t + (.95*np.exp(-t/.12))*np.sin(2*np.pi*f*2.01*t))
            pulse += .22*np.sin(2*np.pi*f*1.005*t)
            pulse *= shape(t,.007,.13)
            gain = (.087 if i in (0,3,6) else .065) * (1 if when<39 else 1.13)
            place(score,pulse,when,gain,-.34 if i%2==0 else .39)
            place(score,pulse,when+.31,gain*.16,.45 if i%2==0 else -.38)
        for beat in (0, 2):
            if start+beat*BEAT>60.8:
                continue
            t = clock(.48)
            thump = np.sin(2*np.pi*(52*t+31*.04*(1-np.exp(-t/.04)))) * shape(t,.003,.087)
            place(score,thump,start+beat*BEAT,.18)
        if start>=9.6 and start<55.8:
            for step in (1,3,5,7):
                t = clock(.075)
                grain = np.diff(rng.standard_normal(len(t)+1)) * shape(t,.001,.014)
                place(score,grain,start+step*BEAT/2,.032,-.40 if step in (1,5) else .55)
        if 26<start<55:
            t = clock(1.28)
            note = chord[2]+12
            f = frequency(note)
            bow = (np.sin(2*np.pi*f*t + .51*np.sin(2*np.pi*5.1*t))
                   + .30*np.sin(2*np.pi*f*2*t)) * shape(t,.16,.48)
            place(score,bow,start+1.2,.048,.43)
    for cue, start in enumerate(SCENES[:-1]):
        t = clock(1.24)
        hit = np.sin(2*np.pi*(39*t+41*.09*(1-np.exp(-t/.09))))*shape(t,.008,.22)
        hit += .11*rng.standard_normal(len(t))*shape(t,.006,.060)
        place(effects,hit,start, .21 if cue in (0,3,6) else .12)
        if start:
            t = clock(.55)
            sweep = np.sin(2*np.pi*(175*t+598*t*t))*np.sin(np.pi*t/.55)**2
            place(effects,sweep,start-.55,.042,-.28)
    for at in (12.0,15.0,22.0,31.2,35.4,41.9,44.4,49.3,52.3):
        t = clock(.32)
        click = (np.sin(2*np.pi*710*t) + .31*np.sin(2*np.pi*1065*t))*shape(t,.002,.065)
        place(effects,click,at,.07,.27)
    fade = np.clip((SCENES[-1]-clock(SCENES[-1]))/2,0,1)
    score *= fade[:,None]
    return score,effects


def voice_track():
    samples = np.zeros((round(SCENES[-1]*RATE),2),dtype=np.float32)
    takes = json.loads((ASSETS/"voice-timing.json").read_text())
    for take,start,end in zip(takes,SCENES,SCENES[1:]):
        raw = subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",str(PROJECT / take["path"]),
              "-af","highpass=f=74,equalizer=f=2700:t=q:w=1.35:g=1.1,acompressor=threshold=0.125:ratio=2:attack=9:release=115",
              "-f","f32le","-ac","1","-ar",str(RATE),"-"])
        audio = np.frombuffer(raw,dtype="<f4").copy()
        gain = min(2.7,.153/np.sqrt(np.mean(audio[np.abs(audio)>.018]**2)))
        if len(audio)/RATE+.54>end-start-.09:
            raise ValueError(f"Narration cue {take['cue']} overruns its scene.")
        place(samples,audio,start+.54,gain)
    return samples


def main():
    score,effects = soundtrack()
    voice = voice_track()
    mono = np.abs(voice[:,0])
    window = RATE//40
    upper = len(mono)//window*window
    rms = np.sqrt(np.mean(mono[:upper].reshape(-1,window)**2,axis=1))
    follow = np.zeros_like(rms)
    for i,level in enumerate(rms):
        desired = min(1,level/.045)
        previous = follow[i-1] if i else 0
        strength = .47 if desired>previous else .14
        follow[i] = previous + strength*(desired-previous)
    decay = 1-.45*np.interp(np.arange(len(mono)), np.arange(len(follow))*window,follow)
    score *= decay[:,None]
    write_stem("score",score)
    write_stem("narration",voice)
    write_stem("effects",effects)
    stem = write_stem("premaster",score+voice+effects)
    ffmpeg("-i",stem,"-af","loudnorm=I=-16:TP=-1.8:LRA=9,aresample=48000",
           "-c:a","aac","-b:a","256k","-metadata","artist=SPECTRE / ElevenLabs Brian",ASSETS/"master.m4a")
    (ASSETS/"premaster.flac").unlink()


if __name__ == "__main__":
    main()

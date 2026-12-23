"""Use an existing recording. This module only analyses audio; it never generates speech."""
from array import array
from difflib import SequenceMatcher
import hashlib
import math
from pathlib import Path
import subprocess
import sys
import unicodedata

from direct import FPS, load, require, write


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda:f.read(1<<20), b""):
            h.update(block)
    return h.hexdigest()


def audio(path):
    raw = subprocess.check_output(["ffmpeg","-v","error","-nostdin","-i",str(path),"-map","0:a:0",
                                   "-f","s16le","-ar","24000","-ac","1","-"])
    samples = array("h",raw)
    if sys.byteorder!="little":
        samples.byteswap()
    require(samples and max(map(abs,samples))>16,"No audible signal: check the recording")
    step=24000//FPS
    rms=[math.sqrt(sum(v*v for v in samples[i:i+step])/step) for i in range(0,len(samples),step)]
    threshold=max(1,sorted(rms)[int(.9*len(rms))])
    energy=[round(min(1.,max(0.,(v/threshold-.04)*1.2))**.62,4) for v in rms]
    return len(samples)/24000,energy


def norm(token):
    return "".join(ch for ch in unicodedata.normalize("NFC",token.casefold()) if unicodedata.category(ch)[0] in "LNM")


def align(story, transcript=None, model="small"):
    """Match occurrences in sequence. Interpolation is visible and cannot auto-lock."""
    src=Path(story["voice"])
    duration,_=audio(src)
    aliases=story.get("aliases",{})
    if transcript:
        heard=load(transcript)
    else:
        from faster_whisper import WhisperModel
        transcriber=WhisperModel(model,device="cpu",compute_type="int8")
        segments,_=transcriber.transcribe(str(src),language=story.get("lang","hi"),word_timestamps=True,
                                          condition_on_previous_text=False,beam_size=5)
        heard=[dict(word=w.word.strip(),start=w.start,end=w.end,confidence=w.probability)
               for seg in segments for w in seg.words or [] if w.word.strip()]
    require(heard and isinstance(heard,list),"Provide an ordered list of word, start, end")
    Path("voice").mkdir(exist_ok=True)
    write("voice/heard.json",heard)
    words=[token for b in story["beats"] for token in b["line"].split()]
    rows=[None]*len(words)
    wanted=[norm(aliases.get(word,aliases.get(norm(word),word))) for word in words]
    found=[norm(w["word"]) for w in heard]
    diff=SequenceMatcher(None,wanted,found,autojunk=False)
    extra=[]
    for code,i,j,a,b in diff.get_opcodes():
        if code=="equal" or (code=="replace" and j-i==b-a):
            for idx,w in enumerate(heard[a:b],i):
                status="match" if code=="equal" and w.get("confidence",1)>=.55 else "check"
                rows[idx]=dict(word=words[idx],start=w["start"],end=w["end"],heard=w["word"],status=status)
        elif i<j:
            low=heard[a]["start"] if a<b else (heard[a-1]["end"] if a else 0)
            high=heard[b-1]["end"] if a<b else (heard[b]["start"] if b<len(heard) else duration)
            for k in range(i,j):
                rows[k]=dict(word=words[k],start=low+(high-low)*(k-i)/(j-i),
                             end=low+(high-low)*(k+1-i)/(j-i),status="estimated")
        else:
            extra.extend(heard[a:b])
    lines=[]
    for beat in story["beats"]:
        group=rows[:len(beat["line"].split())]
        del rows[:len(group)]
        lines.append(dict(text=beat["line"],start=group[0]["start"],end=group[-1]["end"],words=group))
    draft=dict(source="recording",voice_sha256=sha(src),reviewed=False,duration=duration,lines=lines,unmatched=extra)
    write("voice/timing.draft.json",draft)
    flagged=sum(w["status"]!="match" for line in lines for w in line["words"])
    print(f"{duration:.3f}s · {len(words)} words · {flagged} uncertain · {len(extra)} extra. Review voice/timing.draft.json.")


def locked(story,timing,plan):
    if story.get("demo") or not story.get("voice"):
        return False
    src=Path(story["voice"])
    require(timing.get("voice_sha256")==sha(src),"Timing not bound to this recording. Align again.")
    duration,energy=audio(src)
    require(abs(duration-timing["duration"])<.0001,"Keep the full decoded recording including silence")
    require(len(energy)==plan["frames"],"Audio/frame count mismatch")
    plan["envelope"]=energy
    return (timing.get("reviewed") is True and not timing.get("unmatched") and
            all(w.get("status","verified") in ("match","verified") for w in plan["words"]))

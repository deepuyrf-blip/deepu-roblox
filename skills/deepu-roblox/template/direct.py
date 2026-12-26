"""Shot compiler. All frame numbers are 1-based, all intervals half-open."""
import json
import math
import re
from copy import deepcopy
from pathlib import Path
from gestures import POSES
from appearance import EXPRESSIONS,ALIASES,garments
import natural
from intent import parse, job_hint, clauses, clean, CLAP_TERMS
from space import INDOOR, OUTDOOR, bounds, route, length, sample, heading, terrain, lanes, inside, expanded
from blocking import configure_move,plan_tracks,update_tracks,distance_at,parallel_points,lift_at

FPS = 30
SETS = (*OUTDOOR,*INDOOR,"studio","custom")
FACES = ("neutral", "happy", "surprise", "angry", "sad", "worried", "proud", "squint", "laugh", "fear")
ACTIONS = {
    "walk": "walk walks chala chali chalo चल चला चली",
    "run": "run running sprint daud bhaaga bhaga bhagi भागा भागी दौड़ा",
    "jump": "jump jumped kood कूद कूदा उछला",
    "wave": "hello bye namaste hi alvida नमस्ते",
    "point": "dekho देखो udhar उधर look there point",
    "stop": "stop ruk ruko rukja रुक रुको बस",
    "cheer": "jeet jeeta yay जीता जीत hooray won",
    "laugh": "haha ha हाहा हंसा हँसा laughed",
    "no": "no never nahi nahin मत नहीं",
    "shock": "kya what kyaaa wow shocked क्या अरे",
    "think": "socha soch thought सोच सोचा",
    "shrug": "pata पता dunno",
    "bow": "thanks शुक्रिया thank",
    "dance": "dance danced naach नाच",
    "nod": "yes haan हाँ",
    "stomp": "stomp dhum धूम",
    "reach": "reach uthaya pakda उठाया पकड़ा",
    "talk": "", "hold": "", "reveal": "", "custom": "",
}
ACTIONS.update({name:"" for name in POSES})
ACTIONS["question"]=""
# vertical span at the focus plane (metres), aim Z, focal length, azimuth, elevation, roll
ANGLES = {
    "extreme-wide": (10, 1.4, 27, 21, 16, 0), "wide": (6.2, 1.3, 32, 15, 8, 0),
    "full": (3.88, 1.18, 42, 18, 3, 0), "cowboy": (3.08, 1.45, 47, -16, 2, 0),
    "medium": (2.63, 1.63, 48, 13, 2, 0), "medium-close": (2.2, 1.82, 58, -10, 3, 0),
    "close": (2.03, 1.93, 65, 8, 3, 0), "extreme-close": (1.17, 1.97, 83, -6, 0, 0),
    "insert": (1.15, 1.35, 67, 12, 16, 0), "macro": (.52, 1.35, 88, -9, 14, 0),
    "low": (2.8, 1.44, 35, 22, -21, 0), "high": (3.9, 1.18, 38, -18, 32, 0),
    "worm": (3.05, 1.45, 26, -23, -35, 0), "bird": (6, .82, 33, 0, 67, 0),
    "top": (5.8, .72, 35, 0, 89.5, 0), "drone": (11, .7, 26, 35, 46, 0),
    "profile": (2.9, 1.42, 50, 82, 0, 0), "back": (3.6, 1.2, 40, 168, 4, 0),
    "three-quarter": (2.35, 1.55, 54, 35, 4, 0), "dutch": (2.85, 1.55, 40, -14, 6, -10),
    "two": (4.85, 1.36, 46, 0, 4, 0), "group": (7.7, 1.35, 34, -9, 10, 0),
    "ots": (2.35, 1.73, 39, 0, 7, 0), "reverse-ots": (2.35, 1.73, 39, 0, 7, 0),
    "pov": (2.4, 1.74, 31, 0, 0, 0), "eye": (1.9, 1.75, 55, 0, 0, 0),
    "ground": (2.15, .58, 28, 20, -15, 0), "reaction": (2.38, 1.89, 61, -13, 4, 0)
}
MOVES = ("locked", "push", "pull", "truck-left", "truck-right", "pedestal-up",
         "pedestal-down", "pan-left", "pan-right", "tilt-up", "tilt-down",
         "arc-left", "arc-right", "orbit", "crane-up", "crane-down", "follow",
         "lead", "zoom-in", "zoom-out", "dolly-zoom", "handheld", "rack", "whip", "impact",
         "drone-in", "drone-rise", "drone-pass")
EASE = ("smooth", "linear", "in", "out", "sine", "ramp", "hold")
POSE = ("left", "right", "spread", "turn", "tilt", "pitch", "lean", "lift", "gaze", "look_z", "sway", "bend", "twist", "elbowR", "elbowL","spreadL","spreadR","brow","wristR","wristL","hips","roll")
FACES=tuple(dict.fromkeys((*FACES,*EXPRESSIONS,*ALIASES)))


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write(path, obj):
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def first(t):
    return 1 + math.floor(t * FPS + .50000001)


def separate_onsets(timing,count):
    """Minimum squared timing error over ordered, distinct nearest video frames.

    Use only the two source frames bracketing each exact word onset. This never
    shifts the recording, its transcript times, or the number of frames.
    """
    layers=[]
    costs={0:0.}
    for line in timing['lines']:
        for token in line['words']:
            a=token['start']
            require(type(a) in (int,float) and math.isfinite(a) and a>=0,'Invalid fast-word onset')
            target=1+a*FPS
            layer={}
            for f in {math.floor(target),math.ceil(target)}:
                if not 1<=f<=count:continue
                prev=[(cost,j) for j,cost in costs.items() if j<f]
                if prev:
                    cost,j=min(prev)
                    layer[f]=(cost+(f-target)**2,j)
            require(layer,'Speech too fast for distinct adjacent frames; check the word boundaries')
            layers.append(layer)
            costs={f:val[0] for f,val in layer.items()}
    last=min(costs,key=lambda i:(costs[i],-i))
    result=[]
    for layer in reversed(layers):
        result.append(last)
        last=layer[last][1]
    return result[::-1]


def clamp(x):
    return min(1., max(0., x))


def ease(x, kind="smooth"):
    x = clamp(x)
    if kind == "linear":
        return x
    if kind == "in":
        return x*x
    if kind == "out":
        return 1-(1-x)**2
    if kind == "sine":
        return .5-.5*math.cos(math.pi*x)
    if kind == "ramp":
        return x*x*x*(x*(6*x-15)+10)
    if kind == "hold":
        x = clamp((x-.35)/.65)
    return x*x*(3-2*x)


def auto_shots(words):
    """Suggest cuts, respecting punctuation/long lines; never invent a translation."""
    start = 0
    for i in range(len(words)):
        elapsed = words[i]["end"] - words[start]["start"]
        punct = re.search(r"[,;.!?।]$", words[i]["word"])
        tail = words[-1]["end"] - words[i]["end"]
        if i == len(words)-1 or (tail >= .5 and (elapsed >= 1.35 or (punct and elapsed >= .52))):
            yield {"on": start+1}
            start = i+1


def suggest(words, start, end):
    return parse(words,start,end,ACTIONS)[:2]


def choose(action, face, new, n, partner, crowd, duration):
    if action in ("run", "walk","drive","sneak"):
        return ("wide" if new else "full", "follow")
    if action == "jump":
        return "full", "crane-up"
    if new:
        return ("group" if crowd > 12 else "wide"), "drone-in"
    if action == "reveal":
        return "insert", "push"
    if action in ("stomp", "cheer") or face in ("angry", "proud"):
        return "low", "arc-right"
    if action == "shock" or face in ("fear", "surprise"):
        return "reaction", "impact"
    if partner and action in ("give","hug","handshake","high_five","receive"):
        return "two","arc-right"
    if action in ("pickup","drop","place","open","close","sit","climb","swim","fall","get_up"):
        return "full","pull"
    if partner and action in ("talk","question"):
        return ("ots" if n % 2 else "two"), "locked" if duration < .8 else "push"
    if action in ("wave", "stop", "point", "dance", "reach"):
        return ("full" if action in ("dance", "wave") else "cowboy"), "arc-left"
    return [("medium", "push"), ("three-quarter", "truck-left"), ("medium-close", "locked"),
            ("cowboy", "pull"), ("eye", "arc-right")][n % 5]


def action_cuts(beat, tokens, cues, *, legacy=False):
    """One physical timeline for the untimed prompt sheet and the timed edit."""
    cuts=deepcopy(beat.get('shots'))
    if not cuts:
        if legacy:
            cuts=list(auto_shots(tokens))
        else:
            # A slow recording must not invent extra physical actions.
            terms=[clean(w['word']) for w in tokens]
            act,hit,_=parse(tokens,1,len(tokens)+1,ACTIONS)
            same=len(set(terms))==1 or (act=='clap' and all(x in CLAP_TERMS for x in terms[hit-1:]))
            cuts=[{'on':1}] if same else [{'on':a} for a,*_ in clauses(beat['line'],ACTIONS)]
    if not any(c.get('do') for c in cues):
        return cuts
    updated={c['on']:c for c in cuts}
    require(1 in updated and len(updated)==len(cuts),'Use unique action starts beginning at word 1')
    for i,c in enumerate(cues,1):
        if not c.get('do'):continue
        parent=updated[max(key for key in updated if key<=i)]
        if parent['on']!=i and parent.get('hit',parent['on'])>=i:
            parent['hit']=i-1
        d=updated.setdefault(i,dict(on=i,**{k:parent[k] for k in ('who','listener','speaker','place') if k in parent}))
        d.update(action=c['do'],hit=i)
        if c.get('actor'):d['who']=c['actor']
        d.update({k:c[k] for k in ('object','prop','hand','receive_hand','target','to','contact','to_at',
                                  'camera','move','prompt') if k in c})
    return [updated[x] for x in sorted(updated)]


def compile_plan(story, timing):
    from business import plan_contacts
    from roles import ROLES
    from design import PALETTES
    import word_cuts
    import npc
    story=deepcopy(story)
    edit=word_cuts.mode(story)
    cast, places, beats = story["cast"], story["places"], story["beats"]
    T = timing["duration"]
    require(type(T) in (int,float) and math.isfinite(T) and T > 0 and len(beats) == len(timing["lines"]) > 0, "Check duration and line count")
    count = math.ceil(T*FPS-1e-7)
    require(type(story.get('fast_words',False))==bool,'fast_words must be true or false')
    slots=separate_onsets(timing,count) if story.get('fast_words') else []
    adjusted=[]
    require(cast and places, "Cast and places are required")
    import lead
    lead.validate(story)
    natural.validate(story)
    require(story.get('engine','eevee') in ('eevee','cycles'),'engine: eevee or cycles')
    for name, p in places.items():
        natural.validate(p)
        power=p.get('key_power',1)
        require(type(power) in (int,float) and 0<=power<=8 and
                type(p.get('key_side',1)) in (int,float) and p.get('key_side',1) in (-1,1),
                name+': key_power must be 0–8 and key_side must be -1 or 1')
        require(all(re.fullmatch("[a-z0-9_-]+",ref) and
                    (Path(__file__).parent/"outfits"/ref/"outfit.json").is_file()
                    for ref in p.get("extras",[])),f"{name}: unknown NPC wardrobe")
        require(p["set"] in SETS, f"{name}: unknown set {p['set']}")
        require(p.get('palette','ocean') in PALETTES,name+': bad palette')
        require(p.get('theme','bright') in ('bright','heritage','garden','modern'),name+': unknown theme')
        require(not p.get('traffic') or p['set']=='street',name+': traffic requires a street')
        require(math.isfinite(p.get('ground_z',0)),name+': bad ground height')
        require(all(role in ROLES for role in p.get('roles',[])),name+': unknown NPC role')
        require(p.get("time", "day") in ("day", "golden", "night"), f"{name}: bad time")
        limit = 12 if p["set"] in INDOOR else 120
        require(type(p.get("npcs", 0)) is int and 0 <= p.get("npcs", 0) <= limit, f"{name}: 0–{limit} NPCs here")
        if p.get('npcs'):npc.verify()
        require(p["set"] != "custom" or p.get("assets"), f"{name}: provide set geometry")
        require(p.get("weather","clear") in ("clear","rain","snow","leaves","sparks","smoke","confetti","mist"),name+": unsupported weather")
        for platform in p.get("platforms",[]):
            require(len(platform)==5 and platform[0]<platform[2] and platform[1]<platform[3] and platform[4]>p.get('ground_z',0),
                    name+": platform [xmin,ymin,xmax,ymax,topZ]")
        lanes(p)
        for slot in p.get("actors", cast):
            require(slot in cast, f"{name}: missing {slot}")
    for key, c in cast.items():
        if npc.enabled(c):
            npc.resolve(c,key)
            npc.verify()
        if 'avatar' in c:
            from deepu import resolve
            resolve(c)
        require(not (c.get("model") and c.get("wardrobe")),f"{key}: choose a supplied rig or wardrobe")
        if c.get('shirt_id') or c.get('pants_id'):
            require(c.get('wardrobe'),f"{key}: select a base wardrobe for shirt_id or pants_id")
        if c.get("wardrobe"):
            require(re.fullmatch("[a-z0-9_-]+",c["wardrobe"]) and
                    (Path(__file__).parent/"outfits"/c["wardrobe"]/"outfit.json").is_file(), f"{key}: invalid wardrobe ID")
            for layer in ('shirt_id','pants_id'):
                if c.get(layer):require(re.fullmatch('[a-z0-9_-]+',c[layer]),key+': invalid clothing ID')
            garments(c['wardrobe'],c.get('shirt_id'),c.get('pants_id'))
        require(.45 <= c.get("size", 1) <= 1.8, f"{key}: invalid scale")
        require(.25<=c.get("energy",1)<=2.5,key+": energy outside .25–2.5")
        require("at" in c and len(c["at"]) == 2, f"{key}: give ground xy")
        require(not c.get("model") or c.get("parts") or c.get('bones'), f"{key}: map the supplied avatar's moving parts or bones")
    require(type(story.get('samples',24)) is int and 1<=story.get('samples',24)<=4096,
            "Invalid sample count")
    words, shots, notes, sfx = [], [], [], []
    prev, last_place = 0, None
    positions = {place: {k: p.get("at", {}).get(k, cast[k]["at"]) for k in p.get("actors", cast)}
                  for place, p in places.items()}
    headings={place:{name:cast[name].get("yaw",0) for name in ps} for place,ps in positions.items()}
    state={place:{name:"stand" for name in ps} for place,ps in positions.items()}
    heights={place:{name:0 for name in ps} for place,ps in positions.items()}
    unresolved=[]
    for ln, (beat, line) in enumerate(zip(beats, timing["lines"]), 1):
        place = beat["place"]
        label = f"Line {ln}"
        require(place in places, label+": unknown place")
        p, tokens = places[place], line["words"]
        require(tokens and beat["line"] == line["text"] and beat["line"].split() == [x["word"] for x in tokens],
                label+": approved text, tokens and timing must match (including repeats)")
        require(all(type(v[k]) in (int,float) and math.isfinite(v[k]) for v in [line,*tokens] for k in ('start','end')),label+': seconds must be finite numbers')
        require(prev <= line["start"] <= tokens[0]["start"] and tokens[-1]["end"] <= line["end"] <= T,
                label+": invalid line time")
        prev = line["start"]
        cues = beat.get("cues", [])
        require(not cues or len(cues) == len(tokens), label+": one cue per occurrence")
        if not cues:
            notes.append(label+": author the word cues before master")
        base = len(words)
        for local, w in enumerate(tokens, 1):
            a, b = w["start"], w["end"]
            require(prev <= a < b <= T, f"{label}, word {local}: overlapping/out-of-range seconds")
            prev = b
            cue = cues[local-1] if cues else {}
            if isinstance(cue, str):
                cue = {"job": cue}
            require(isinstance(cue,dict) and (not cues or isinstance(cue.get("job"),str) and cue["job"].strip()),
                    label+": give each occurrence a visual job")
            if cues and cue.get("interpret",True):
                for prop,value in job_hint(cue["job"]).items():
                    cue.setdefault(prop,value)
            if "do" in cue:
                require(cue["do"] in ACTIONS,label+": unknown cue action")
            if "face" in cue:
                require(cue["face"] in FACES,label+": unknown cue face")
            require('layers' not in cue,label+': use face, blink, brow or phoneme controls for the 3D rig')
            if "blink" in cue:require(isinstance(cue["blink"],bool),label+": blink must be boolean")
            if 'quantity' in cue:
                quantity=cue['quantity']
                require(type(quantity.get('count'))==int and quantity['count']>=1 and quantity.get('kind'),label+': quantity needs kind/count')
            if "sfx" in cue and cue["sfx"] is not None:require(isinstance(cue["sfx"],str),label+": sfx name")
            require(set(cue.get("pose", {})) <= set(POSE), label+": invalid pose channel")
            require(all(isinstance(v,(int,float)) and math.isfinite(v) for v in cue.get("pose",{}).values()),label+": pose values must be finite")
            nominal=min(first(a),count)
            f=slots[len(words)] if slots else nominal
            require(not words or f > words[-1]["f"], f"{label}, word {local}: two onsets share a frame; verify timing or use fast_words")
            if f!=nominal:
                adjusted.append(dict(word=len(words)+1,nominal=nominal,frame=f,offset_ms=round(1000*((f-1)/FPS-a),3)))
            boundary=slots[len(words)+1] if slots and len(words)+1<len(slots) else count+1
            words.append(dict(w, id=len(words)+1, local=local, line=ln, f=f, stop=min(boundary, max(f+1, first(b))), cue=cue))
        prev = line["end"]
        cuts=action_cuts(beat,tokens,[w['cue'] for w in words[base:]],legacy=edit!='word')
        require(cuts[0]["on"] == 1, label+": start at local word 1")
        for k, cut in enumerate(cuts):
            cut=dict(cut)
            # One uninterrupted line of narration can visit several sets.
            place=cut.get('place',beat['place'])
            require(isinstance(place,str) and place in places,f'{label}: unknown shot place {place!r}')
            p=places[place]
            if edit=='word':
                cut['opening_view']=word_cuts.requested_view(cut)
                cut.pop('auto_view',None)
            on = cut["on"]
            end = cuts[k+1]["on"] if k+1 < len(cuts) else len(tokens)+1
            require(type(on) is int and 1 <= on < end <= len(tokens)+1, label+": invalid shot boundary")
            actor = cut.get("who", beat.get("who", next(iter(cast))))
            listener = cut.get("listener", beat.get("listener"))
            speaker = cut.get("speaker", beat.get("speaker", actor))
            pos = positions[place]
            require(actor in pos and (not listener or listener in pos and listener != actor)
                    and (speaker in pos or speaker is None), label+": invalid cast in place")
            require("chorus" not in cut or (isinstance(cut["chorus"],list) and
                    all(n in pos and n!=actor for n in cut["chorus"])),label+": check chorus names")
            action,hit,noun=parse(tokens,on,end,ACTIONS)
            if noun:cut.setdefault("object",noun)
            action, hit = cut.get("action", action), cut.get("hit", hit)
            if "action" not in cut and action=="talk":
                unresolved.append(f"{label}: set action or explicitly confirm talk at word {on}")
            face = cut.get("face", {"shock":"surprise", "cheer":"proud", "laugh":"laugh", "wave":"happy",
                                    "stop":"worried","question":"confused","cry":"cry","sleep":"sleep",
                                    "smile":"smile","fight":"angry","stomp":"angry"}.get(action, "neutral"))
            require(action in ACTIONS and face in FACES and cut.get("reaction","neutral") in FACES, label+": unknown action or face")
            require(not speaker or cast[speaker].get("speaking",True), label+": speaker marked silent")
            require(type(hit) is int and on <= hit < end, label+": hit must be inside shot")
            idx = len(shots)+1
            start = 1 if not shots else words[base+on-1]["f"]
            secs = tokens[end-2]["end"]-tokens[on-1]["start"]
            angle, move = choose(action, face, place != last_place, idx, listener, p.get("npcs",0), secs)
            angle, move = cut.get("camera", angle), cut.get("move", move)
            if "camera" not in cut and shots and shots[-1]["camera"] == angle and action == "talk" and not listener:
                angle = "medium-close" if angle != "medium-close" else "three-quarter"
            curve = cut.get("ease", "smooth")
            natural.validate(cut)
            natural.lens(cut,angle,move)
            require(angle in ANGLES and move in MOVES and curve in EASE, label+": invalid camera settings")
            require(listener or angle not in ("two", "ots", "reverse-ots", "pov") and move != "rack",
                    label+": camera requires another actor")
            speed = cut.get("speed", .72 if secs < .7 else {"run":1.28,"shock":1.12,"think":.55,"hold":.4}.get(action,1))
            require(cut.get("pace","natural") in (*EASE,"natural"), label+": invalid travel pace")
            require(.1 <= speed <= 3 and 12 <= cut.get("lens", 40) <= 200, label+": invalid speed/lens")
            require(cut.get("span", 1) > 0 and .7 <= cut.get("fstop", 4) <= 32, label+": bad span/fstop")
            require(0<=cut.get('safe_margin',.035)<.3,label+': safe_margin outside 0–.3')
            if 'keep' in cut:require(cut['keep'] and all(k in pos for k in cut['keep']),label+': invalid framing subjects')
            require("target" in cut or (edit=='word' and 'focus_prop' in cut) or angle not in ("insert","macro"),
                    label+": specify a focus prop or a proof target xyz")
            if "target" in cut:
                require(len(cut["target"]) == 3, label+": target is local xyz")
            destination = cut.get("to", pos[actor])
            travel=action in ("walk","run","sneak","drive","swim")
            if travel and destination == pos[actor]:
                if "action" in cut:
                    raise ValueError(label+": add destination xy; no walking in place")
                destination = [pos[actor][0], pos[actor][1]-min(1.6, secs*(2 if action == "run" else 1))]
                notes.append(label+": review inferred path for "+actor)
            require(len(destination) == 2 and (travel or destination == pos[actor]), label+": invalid path")
            for point in pos.values():
                require(len(point)==2 and all(math.isfinite(z) for z in point),label+": invalid position")
            group = words[base+on-1:base+end-1]
            require(action != "custom" or any(w["cue"].get("pose") for w in group), label+": custom acting needs pose keys")
            if action=="custom" and not cut.get("camera"):angle="full"
            size=cast[actor].get("size",1)
            tracks=plan_tracks(cut,actor,pos,cast,p,headings[place],state[place],on,end,words,base,label)
            obs=bounds(p)
            others=[]
            if travel:
                for who,where in pos.items():
                    if who==actor or who in tracks and tracks[who]['distance']:continue
                    r=.59*cast[who].get("size",1)
                    others.append([where[0]-r,where[1]-r,where[0]+r,where[1]+r,3,who])
            path=route(pos[actor],destination,obs+others,(1.04 if action=="drive" else .61)*size)
            distance=length(path)
            if len(path)>2:notes.append(f"{label}: routed around obstacle via {len(path)-2} waypoints")
            if travel and state[place][actor]!="stand" and action!="drive":
                raise ValueError(label+": stand or get_up before travelling")
            if action=="climb":
                require(0<cut.get("rise",1.4)<=5,label+": climb rise out of bounds")
            s = dict(cut, id=idx, line=ln, place=place, who=actor, listener=listener, speaker=speaker,
                     f=start, hit=words[base+hit-1]["f"], first=group[0]["id"], last=group[-1]["id"],
                     camera=angle, move=move, speed=speed, ease=curve, action=action, face=face, positions=pos.copy(), to=destination,
                     path=path,distance=distance,tracks=tracks, headings=headings[place].copy(),stance=state[place].copy(),altitude=heights[place].copy())
            if travel:headings[place][actor]=heading(path,distance)
            if action=="turn_around":headings[place][actor]+=180
            if action=="climb":heights[place][actor]+=cut.get("rise",1.4)
            if action in ("sit","fall","stand","get_up","drive"):
                state[place][actor]={"sit":"sit","fall":"fall","drive":"drive"}.get(action,"stand")
            for w in group:
                w["shot"] = idx
                require(w['cue'].get('actor',actor) in pos,label+': cue actor absent')
                w["cue"].setdefault("job", f"{actor}: {action} / "+("accent" if w["f"]==s["hit"] else "carry"))
                beneficiary=w['cue'].get('actor',actor)
                w["evidence"]={"actor":beneficiary,"action":tracks.get(beneficiary,{}).get('action',action),"phase":"hit" if w["f"]==s["hit"] else "carry",
                               "channels":list(w["cue"].get("pose",{})),"controls":[k for k in ("blink","face","brow","bubble","effect","motion_fx","sfx","do") if k in w["cue"]]}
                default_fx = {"stomp":"hit","reveal":"pop","give":"pop","open":"click","close":"click",
                              "snap_photo":"camera","catch":"hit","high_five":"snap","pickup":"click","kick":"hit"}.get(action) if story.get("auto_sfx",True) else None
                effect = w["cue"].get("sfx", cut.get("sfx",default_fx) if w["f"]==s["hit"] else None)
                if effect:
                    require(re.fullmatch(r"[\w-]+",effect), label+": bad effect")
                    volume=w['cue'].get('volume',.15)
                    require(0<=volume<=1,label+': invalid effect volume')
                    cue_fx=dict(frame=w["f"], word=w["id"], effect=effect,volume=volume)
                    if 'sync_ms' in w['cue']:cue_fx['sync_ms']=w['cue']['sync_ms']
                    sfx.append(cue_fx)
            pos[actor] = destination
            update_tracks(s,pos,headings[place])
            last_place = place
            if shots:
                shots[-1]["stop"] = start
            shots.append(s)
    shots[-1]["stop"] = count+1
    for s in shots:
        configure_move(s,f"Take {s['id']}",notes,unresolved,edit=='word')
        for name,m in s['tracks'].items():
            m.update(f=m['f'] or s['f'],stop=m['stop'] or s['stop'])
            configure_move(m,f"Take {s['id']} · {name}",notes,unresolved,edit=='word')
        if s["stop"]-s["f"] < 6:
            notes.append(f"Take {s['id']}: inspect fast action")
    result=dict(fps=FPS, frames=count, duration=T, words=words, shots=shots, sfx=sfx, review=notes,needs_direction=unresolved,cut_mode=edit)
    result.update(lead=story.get('lead'),look=natural.LOOK,engine=story.get('engine','eevee'),
                  transform=natural.transform(story),
                  exposure=story.get('exposure',natural.EXPOSURE),shutter=story.get('shutter',natural.SHUTTER))
    if story.get('lead'):
        result['hero_look']=cast[story['lead']]['avatar']
        result['hero_shots']=[s['id'] for s in shots if lead.framed(story['lead'],s)]
        if edit!='word' and not result['hero_shots']:
            unresolved.append('Show Deepu in a shot: direct the lead or frame his reaction with the speaker.')
    if adjusted:
        result['frame_adjustments']=adjusted
        notes.append(f'{len(adjusted)} fast word onsets assigned adjacent frames; inspect frame_adjustments')
        if timing.get('reviewed_frames')!=[[x['word'],x['frame']] for x in adjusted]:
            unresolved.append('Confirm the proposed [word ID, frame] pairs in timing.reviewed_frames')
    plan_contacts(story,result)
    from motion_fx import schedule
    schedule(story,result)
    for w in words:
        qty=w['cue'].get('quantity')
        if not qty:continue
        where=shots[w['shot']-1]['place']
        from continuity import state as prop_state
        matched=[k for k,v in result['props'][where].items() if v['kind']==qty['kind'] and prop_state(result,where,k,w['f'])[0]]
        w['evidence']['matching_props']=matched
        if len(matched)!=qty['count']:
            unresolved.append(f"Word {w['id']}: requested {qty['count']} {qty['kind']}, found {len(matched)} named props in {where}")
    for entry in story.get('foley',[]):
        f=entry['frame']
        require(type(f)==int and 1<=f<=count and re.fullmatch(r'[\w-]+',entry['effect']) and 0<=entry.get('volume',.15)<=1,'Invalid frame Foley event')
        sfx.append(entry)
    sfx.sort(key=lambda e:e['frame'])
    for event in sfx:
        marker=event.get('sync_ms',0)
        require(type(marker) in (int,float) and math.isfinite(marker) and marker>=0,
                'sync_ms must be a nonnegative number')
    if edit=='word':
        word_cuts.cut(story,result)
    return result


def rack_progress(s,frame):
    """Let both focus marks land inside the actual camera's lifetime."""
    if 'rail' in s:
        a,b,h=s['rail']
        s=dict(s,f=a,stop=b,hit=h)
    if 'take' not in s:
        return ease((frame-s['hit']+5)/10)
    # A word camera normally opens *on* its hit. Centring a ten-frame
    # transition there would skip the first half of the pull.
    length=s['stop']-s['f']-1
    span=min(12,length)
    start=max(s['f'],min(s['hit'],s['stop']-1-span))
    return ease((frame-start)/max(1,span),'ramp')


def camera(s, points, sizes, frame):
    """Return a camera pose in set coordinates. +Y is away from the default camera."""
    if 'rail' in s:
        a,b,h=s['rail']
        s=dict(s,f=a,stop=b,hit=h)
    angle = s["camera"]
    if s["move"]=="locked":
        points={k:[*xy,s.get("altitude",{}).get(k,0)+s.get("floor",{}).get(k,0)] for k,xy in s["positions"].items()}
        actor=s["who"]
        points[actor][:2]=[(x+y)/2 for x,y in zip(s["positions"][actor],s["to"])]
    span, height, lens, az, el, roll = ANGLES[angle]
    a,b = s.get('subject',s["who"]),s["listener"]
    if a==b:b=s['who']
    if angle == "reverse-ots":
        a,b = b,a
    x,y,z = points[a]
    size = sizes[a]
    wide = angle in ("group","wide","extreme-wide","bird","drone","top")
    aim = [x,y,z+height*size]
    span *= size if not wide else 1
    ensemble = 'take' in s and len(s.get('keep',()))>1 and angle not in ('insert','macro','pov','ots','reverse-ots')
    if angle == "two" or wide or ensemble:
        subjects = [a,b] if angle=="two" else list(points)
        if ensemble or ('take' in s and wide and s.get('keep')):subjects=s['keep']
        xs = [points[i][0] for i in subjects]
        aim = [(min(xs)+max(xs))/2, sum(points[i][1] for i in subjects)/len(subjects),
               height*max(sizes[i] for i in subjects)+sum(s.get('floor',{}).get(i,0)+s['altitude'][i] for i in subjects)/len(subjects)]
        span = max(span, (max(xs)-min(xs)+1.83*max(sizes[i] for i in subjects))*16/9)
        if ensemble:
            aim[2]=sum(points[i][2]+1.28*sizes[i] for i in subjects)/len(subjects)
            radius=max(math.dist(aim[:2],points[i][:2])+.78*sizes[i] for i in subjects)
            span=max(span,2*radius*16/9)
    if 'take' in s and s['action']=='drive' and a==s['who'] and not wide and angle not in ('insert','macro','pov','eye','close','reaction'):
        span=max(span,5.85*size)
    if angle in ("ots","reverse-ots","pov"):
        bx, by, bz = points[b]
        az = math.degrees(math.atan2(bx-x, y-by))
        shoulder = 15 if bx<x else -15
        if angle != "pov":
            az += shoulder
            span = max(span, (math.hypot(bx-x,by-y)+.95)*36/lens)
    aim = list(s.get("target", aim))
    span = s.get("span", span)
    lens = s.get("lens", lens)
    az, el, roll = s.get("az",az), s.get("el",el), s.get("roll",roll)
    move = s["move"]
    t = (frame-s["f"])/max(1,s["stop"]-s["f"]-1)
    if 'take' in s:
        # Short shots enter and leave with velocity. Scale travel with available
        # frames so a three-frame preposition never runs a full-length camera move.
        length=s['stop']-s['f']
        u=.68*t+.32*ease(t,s["ease"]) if length>1 else .5
        if 'rail' in s and move=='drone-in':
            from glide import arrival
            u=.86*arrival(t)+.14*t
        travel=min(1.32,(length-1)/14)**.82
        v=(u-.5)*travel*math.sqrt(s['speed'])
    else:
        u = ease(clamp((t-.5)*s["speed"]+.5),s["ease"])
        v = (u-.5)*math.sqrt(s["speed"])
    if move in ("arc-left","arc-right","orbit"):
        az += v*{"arc-left":-19,"arc-right":19,"orbit":65}[move]
    if move in ("crane-up","crane-down","drone-in"):
        el += v*(14 if move=="crane-up" else -14)
    if angle=='drone' and 'take' in s:
        # Descending bank, ascending reveal, or sideways fly-by. Pitch is
        # bounded to avoid seeing the underside of the set on longer words.
        if move=='drone-in':
            az += 23*v
            el += 1.2*math.sin(math.pi*u)
        elif move=='drone-rise':
            az -= 18*v
            el += 16*v
        elif move=='drone-pass':
            az += 32*v
            el -= 6*v
        roll += (1 if move=='drone-rise' else -1)*1.2*math.sin(math.pi*u)**2
    h = math.radians(az)
    r = math.radians(max(-85,min(89.5,el)))
    distance = span*lens/36
    if move=='drone-rise':distance*=1+.23*v
    if move=='drone-pass':distance*=1-.075*v
    if move in ("push","pull","drone-in","dolly-zoom"):
        zoom = 1+v*{"push":-.18, "pull":.18, "drone-in":-.29, "dolly-zoom":-.32}[move]
        distance *= zoom
        if move=="dolly-zoom":
            lens *= zoom
    if move in ("zoom-in","zoom-out"):
        lens *= 1+v*(.24 if move=="zoom-in" else -.24)
    if move=="impact":
        distance *= 1-.082*s["speed"]*math.exp(-abs(frame-s["hit"])*.32)
    right = [math.cos(h),math.sin(h),0]
    pos = [aim[0]+distance*math.sin(h)*math.cos(r), aim[1]-distance*math.cos(h)*math.cos(r),
           max(.10, aim[2]+distance*math.sin(r))]
    if angle=="pov":
        pos = [bx-.39*math.sin(h),by+.39*math.cos(h),bz+1.95*sizes[b]]
    sign = -1 if move.endswith(("left","down")) else 1
    if move.startswith("truck"):
        for i in range(2):
            pos[i] += right[i]*v*sign*span*.28
    if move=='rack' and 'take' in s:
        # A short lateral slide brings the second actor clear of the first.
        # Preserve the original line of action, even during a long pause.
        for i in range(2):
            pos[i]+=right[i]*v*span*.075
    if move.startswith("pedestal"):
        pos[2] = max(.1,pos[2]+sign*v*span*.25)
    if move.startswith("tilt"):
        aim[2] += sign*v*span*.11
    if move.startswith("pan") or move=="whip":
        amount = v*.095 if move!="whip" else (ease(t*3)-1)*.28*s["speed"]
        for i in range(2):
            aim[i] += sign*amount*span*right[i]
    if move=="handheld":
        pos[2] += .012*s["speed"]*math.sin(frame*.31)
        roll += .45*math.sin(frame*.17)
    if move=="follow" and not wide and "target" not in s and a==s["who"]:
        for axis in (0,1):
            delta = s["to"][axis]-s["positions"][a][axis]
            adjustment = (-max(-2,min(2,delta))*.065*v if 'take' in s else
                          -delta*.068*math.sin(math.pi*t)*s["speed"])
            pos[axis] += adjustment
            aim[axis] += adjustment
            if 'take' in s:pos[axis]+=right[axis]*v*span*.14
    if move=="lead":
        if 'take' in s and a==s['who']:
            # Leave nose room and track along the line of motion, including a
            # diagonal run. A world-Y dolly can flip a side-on sprint.
            route=[s['to'][axis]-s['positions'][a][axis] for axis in (0,1)]
            travel=max(.001,math.hypot(*route))
            for axis in (0,1):
                aim[axis] += route[axis]*min(.11,.32/travel)
                pos[axis] += v*.14*span*(route[axis]/travel if any(route) else -float(axis))
        else:
            aim[0] += .11*(s["to"][0]-s["positions"][a][0]) if a==s["who"] else 0
            pos[1] -= v*.14*span
    if 'take' in s and s.get('lead_room'):
        lead=s['lead_room']*span*(9/16)
        for axis in (0,1):
            delta=lead*right[axis]
            aim[axis]+=delta
            pos[axis]+=delta
    focus = math.dist(pos,aim)
    if move=="rack":
        other = list(points[b])
        other[2] += 1.94*sizes[b]
        focus += (math.dist(pos,other)-focus)*rack_progress(s,frame)
    return dict(at=pos, aim=aim, roll=roll, lens=lens, focus=focus, fstop=s.get("fstop", 2 if move=="rack" else (6 if wide else 3.5)))


def takes(plan):
    """The continuous action timeline, independent of editorial camera cuts."""
    return plan.get('takes',plan['shots'])


def frames(story, plan):
    from motion_fx import camera_accent
    actions=takes(plan)
    accents={}
    for event in plan.get('motion_fx',[]):
        i=event.get('take',event['shot'])
        while i<=len(actions) and actions[i-1]['f']<event['stop']:
            accents.setdefault(i,[]).append(event)
            i+=1
    index = 0
    for shot in actions:
        start, stop = shot["f"], shot["stop"]
        a = shot["who"]
        sizes = {k:story["cast"][k].get("size",1) for k in shot["positions"]}
        place=story["places"][shot["place"]]
        obstacles=bounds(place)
        effects=accents.get(shot['id'],[])
        for f in range(start,stop):
            while index+1 < len(plan["words"]) and f >= plan["words"][index+1]["f"]:
                index += 1
            w = plan["words"][index]
            active = w["f"] <= f < w["stop"]
            t = (f-start)/max(1,stop-start-1)
            pts = {name:[*p,shot["altitude"][name]] for name,p in shot["positions"].items()}
            d=distance_at(shot,f)
            if shot["distance"]:
                pts[a][:2]=sample(shot["path"],d)
            if shot["action"]=="climb":pts[a][2]+=shot.get("rise",1.4)*ease(t)
            parallel=parallel_points(shot,f,pts,sizes)
            for pt in pts.values():pt[2]+=terrain(place,pt)
            if shot["action"]=="jump":
                peak=shot["apex"]
                for name in [a]+shot.get("chorus",[]):
                    pts[name][2] += sizes[name]*lift_at(shot,f)
            for name,pt in pts.items():
                require(abs(pt[0]) < 10 and -6 <= pt[1] <= 1.3, f"Frame {f}: {name} outside performance zone")
                for obstacle in obstacles:
                    require(pt[2]>=obstacle[4] or not inside(pt,expanded(obstacle,.55*sizes[name])),f"Frame {f}: {name} intersects {obstacle[5]}")
                for other,q in pts.items():
                    if name<other:
                        require(math.dist(pt,q) >= .56*(sizes[name]+sizes[other]), f"Frame {f}: {name} overlaps {other}")
            view=plan['shots'][w['shot']-1]
            cam = camera(view,pts,sizes,f)
            live_fx=[e for e in effects if e['f']<=f<e['stop']]
            if live_fx:camera_accent(cam,live_fx,f)
            row=dict(frame=f, shot=view["id"],take=shot['id'], line=shot["line"], word=w["id"] if active else None,distance=d,parallel=parallel,
                       visual=w["id"], accent=f==w["f"], actor=a, place=shot["place"], points=pts, camera=cam,
                       motion_fx=[e['id'] for e in live_fx])
            if 'takes' in plan and shot['listener']:
                row['staging_camera']={'at':camera(shot,pts,sizes,f)['at']}
            yield row

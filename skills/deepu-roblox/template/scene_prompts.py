"""Write an untimed director's sheet and reconcile it with the final word cameras."""
from hashlib import sha256
from pathlib import Path
import re

from direct import ANGLES, ACTIONS, action_cuts, require
from intent import job_hint, parse
from space import OUTDOOR, PAVED


def draft_takes(story):
    """Use script occurrences, never estimates of the recording's timestamps."""
    for number,beat in enumerate(story['beats'],1):
        tokens=[{'word':x} for x in beat['line'].split()]
        require(tokens,f'Line {number}: include the approved words')
        cues=[]
        for entry in beat.get('cues',[]):
            c={'job':entry} if isinstance(entry,str) else dict(entry)
            if c.get('interpret',True):c={**job_hint(c.get('job','')),**c}
            cues.append(c)
        require(not cues or len(cues)==len(tokens),f'Line {number}: one cue per occurrence')
        cuts=action_cuts(beat,tokens,cues)
        require(cuts[0]['on']==1,f'Line {number}: the first action must start at word 1')
        for j,t in enumerate(cuts):
            on=t['on']
            last=cuts[j+1]['on']-1 if j+1<len(cuts) else len(tokens)
            require(type(on) is int and 1<=on<=last<=len(tokens),f'Line {number}: invalid action range')
            action,_,obj=parse(tokens,on,last+1,ACTIONS)
            place=t.get('place',beat['place'])
            require(isinstance(place,str) and place in story['places'],f'Line {number}: unknown shot place {place!r}')
            yield dict(t,line=number,place=place,who=t.get('who',beat.get('who',next(iter(story['cast'])))),
                       listener=t.get('listener',beat.get('listener')),action=t.get('action',action),
                       object=t.get('object',obj),local_last=last)


def suggestion(t,site,first):
    actor,act=t['who'],t['action']
    partner=t.get('listener')
    prop=t.get('prop') or t.get('object') or t.get('held') or 'the object'
    if act in ('walk','run','sneak','swim','drive'):
        path=f" toward {t['to']}" if 'to' in t else ' past a fixed landmark'
        text=f"Follow {actor} in a {act}{path}. Keep the direction of travel as the body brakes."
        view='Cut low on the first stride, then track alongside.'
    elif act in ('jump','stomp'):
        text=f"Show {actor} load the legs, push off and absorb the landing."
        view='Track the full silhouette down to the planted shoes.'
    elif act in ('pickup','open','close','give','throw','catch','place','drop','receive','grab'):
        text=f"Follow {actor} through the {act}. Hold the contact with {prop} and show the result."
        view='Cut from the approaching palm to a clear view of the contact.'
    elif act=='stop':
        text=f"Show {actor} plant the foot, brake through the hips and look up."
        view='Move from a low angle into a three-quarter reaction.'
    elif act in ('notice','look_back','turn_around'):
        text=f"Let {actor}'s eyes find the subject before the head turns. Follow the shoulders as the weight shifts."
        view='Start close on the near eye and follow the eyeline to the reveal.'
    else:
        text=f"Direct {actor} through {act.replace('_',' ')}. Lead with the eyes, then turn the head and settle the shoulders."
        view='Arc to the near eye and hold the expression in focus.'
    if partner:text+=f" Let {partner} react a moment later."
    if first:
        view=('Start with a fast descending drone reveal. ' if site['set'] in OUTDOOR
              else 'Start with a fast, clear high-to-low move. ')+view
    fx='Keep the frame clean.'
    if act in ('jump','stomp') and site['set'] in PAVED and site.get('weather')=='rain':
        fx='Test a small splash at shoe contact on wet paving.'
    elif act in ('jump','stomp') and site['set'] in OUTDOOR and site['set'] not in (*PAVED,'space') and site.get('weather','clear')=='clear':
        fx='Use dust only on a loose dry surface at landing.'
    return f'{text} {view} {fx}'


def normalize(s):
    return ' '.join(s.casefold().split()).strip(' .!?,;:।…') if isinstance(s,str) else ''


def sheet(story,plan=None):
    """The same prompt sits above all word shots that belong to its physical action."""
    lines=['# '+str(story.get('title') or 'Deepu')+' · Scene prompts','']
    if plan:
        lines+=['Timed camera plan · '+str(plan['fps'])+' fps · '+str(plan['frames'])+' frames. '
                'Frame ranges below include both endpoints.','']
        from pace import cut_list
        cameras=cut_list(plan)
    else:
        lines+=['Script breakdown before timing. Edit `shots[].prompt` in `story.json`, then run `studio.py prompts` again. '
                'Replace draft suggestions with directions for this story.','']
    missing=[]
    seen=set()
    previous=None
    for i,t in enumerate(plan['takes'] if plan else draft_takes(story),1):
        n=t['line']
        b=story['beats'][n-1]
        if n!=previous:
            lines+=[f"## Line {n}",'',b['line'],'']
            previous=n
        place=t['place']
        site=story['places'][place]
        if plan:
            first=plan['words'][t['first']-1]['local']
            last=plan['words'][t['last']-1]['local']
            span=f" · F{t['f']}–{t['stop']-1}"
        else:
            first,last=t['on'],t['local_last']
            span=''
        words=' '.join(b['line'].split()[first-1:last])
        phrase=normalize(t.get('prompt'))
        invalid=(not phrase or len(phrase.split())<4 or phrase in seen or
                  phrase in (normalize(b['line']),normalize(words)) or
                  phrase==normalize(suggestion(t,site,i==1)) or
                  re.match(r'^(?:todo|tbd|placeholder|draft suggestion|write prompt|fill in)\b',phrase))
        if invalid:missing.append(i)
        seen.add(phrase)
        lines+=[f"### {i:02d} · W{first}–{last}{span} · {t['who']} / {t['action']}",
                '',f"**Words:** {words}",'',
                f"**Place:** {place} ({site['set']}) · {site.get('time','day')} · {site.get('weather','clear')}",
                '']
        if not phrase:
            lines+=['**Draft suggestion:** '+suggestion(t,site,i==1),'']
        else:
            lines+=[('**Rewrite:** ' if invalid else '**Prompt:** ')+t['prompt'].strip(),'']
        if not plan:continue
        for c in cameras[t['first']-1:t['last']]:
            angle=c['camera']
            lens=c.get('lens',ANGLES[angle][2])
            az=c.get('az',ANGLES[angle][3])
            el=c.get('el',ANGLES[angle][4])
            lines+=[f"- **{c['id']:02d} · {c['word']}** F{c['f']}–{c['stop']-1} · {c['job']} "
                    f"({c['subject']}; {angle}, {c['move']}; {lens:g} mm, az {az:g}°, el {el:g}°, "
                    f"speed {c['speed']:g}; FX: {', '.join(c['effects']) or 'none'})"]
            for mark in c['acting_keys']:
                lines.append(f"  - F{mark['frame']} · {mark['actor']}: {mark['job']}")
        lines.append('')
    if missing:lines+=['**Write or revise these prompts:** '+', '.join(map(str,missing)),'']
    return '\n'.join(lines),missing


def write_draft(story,folder):
    text,missing=sheet(story)
    path=Path(folder)/'scene-prompts.md'
    # Preserve hand-written changes if someone edited the exported copy.
    marker='<!-- AST sheet: '
    if path.exists():
        body,_,trailer=path.read_text(encoding='utf8').rpartition(marker)
        require(trailer==sha256(body.encode()).hexdigest()+' -->\n',
                'Preserve edits to scene-prompts.md: move them into story.json and rename the edited sheet first')
    path.write_text(text+marker+sha256(text.encode()).hexdigest()+' -->\n',encoding='utf8')
    return path,missing


def timed(story,plan):
    return sheet(story,plan)

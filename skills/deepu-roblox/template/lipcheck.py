"""Local inspection of actual per-speaker mouth cues against the original, uncut sound."""
from collections import Counter
from itertools import groupby
from direct import frames,require,write
from performance import acting,cue_keys
import npc

def audit(story,plan,dest=None):
    require(story.get('voice') and not story.get('demo') and plan.get('envelope'),
            'Lip timing needs an original recording and its aligned timing')
    curves=cue_keys(plan)
    states=[];counts=Counter();words=[];notes=[]
    for row in frames(story,plan):
        f=row['frame']
        shot=plan['shots'][row['shot']-1]
        owner=shot['speaker']
        active={}
        for name in row['points']:
            if not story['cast'][name].get('speaking',True):continue
            q=acting(name,row,plan,story,curves)
            if name!=owner and not (q['voiced'] or q['phonetic']):continue
            source=plan.get('speaker_energy',{}).get(name,plan['envelope'])
            key=q['viseme']
            label='phoneme' if q['phonetic'] else 'spelling' if row['word'] and name==owner else 'energy' if q['voiced'] else 'rest'
            counts[label]+=1
            modular=npc.enabled(story['cast'][name])
            active[name]=dict(shape=key,opening=round(q['mouth'],4),energy=source[f-1],source=label)
            if modular:active[name]['shape_weights']=npc.weights(q)['mouth']
            if story['cast'][name].get('avatar'):
                from deepu import face_weights
                active[name]['shape_weights']=face_weights(q)
        states.append(dict(frame=f,word=row['word'],speaker=owner,actors=active))
    for w in plan['words']:
        name=plan['shots'][w['shot']-1]['speaker']
        item=dict(id=w['id'],word=w['word'],start=w['f'],stop=w['stop'],speaker=name)
        sequence=states[w['f']-1:w['stop']-1]
        flags=[]
        if w.get('status') in ('estimated','check'):flags.append('confirm transcript')
        if name:
            poses=[step['actors'][name] for step in sequence]
            audible=[i for i,p in enumerate(poses) if p['energy']>=.10]
            opened=[i for i,p in enumerate(poses) if p['opening']>.07]
            keys=[k for k,_ in groupby(p['shape'] for p in poses)]
            item.update(shapes=keys,first_energy=w['f']+audible[0] if audible else None,
                        first_open=w['f']+opened[0] if opened else None,
                        keyed_frames=sum(p['source']=='phoneme' for p in poses))
            if not audible:flags.append('low energy in token')
            if audible and not opened and all(p['source']!='phoneme' for p in poses):flags.append('check closure or token length')
            if audible and opened and abs(audible[0]-opened[0])>=4:flags.append('inspect opening offset')
            if not item['keyed_frames']:counts['unkeyed_words']+=1
        else:counts['narrated_words']+=1
        if flags:notes.append(dict(id=w['id'],frame=w['f'],reasons=flags))
        words.append(item)
    report=dict(revision=plan.get('revision'),scope='Timing and intended mouth states only. Inspect actual lips and listen before sign-off.',
                summary=dict(frames=len(states),words=len(words),flags=len(notes),sources=dict(counts)),
                review=notes,words=words,frames=states)
    if dest is not None:write(dest/'lip-sync.json',report)
    return report

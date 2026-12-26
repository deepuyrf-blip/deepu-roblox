"""Reproducible planning stress test. No rendering and no speech synthesis."""
import sys
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]/'template'
sys.path.insert(0,str(ROOT))
from design import design,digest
from direct import compile_plan,frames,write
from studies import clock

CAST=['Avi','Tara','Neel','Mira','Kabir','Asha','Sana','Manu','Ravi','Kiran']
SITES=['kitchen','classroom','hallway','library','office','school','campus','street','market','beach',
       'plaza','park','forest','meadow','hills','city','downtown','oldtown','sports','diner']
PLOTS=[
 ('{a} ne parcel uthaya aur {b} ko diya.\n{b} ne parcel rakha.\n{b} smiled.', 'pickup give place smile'),
 ('{a} sat down.\n{a} read a book.\n{a} stood up.', 'sit read stand'),
 ('{a} ने दो कप उठाए।\nउसने दोनों रख दिए।\n{a} हँसा।', 'pickup place laugh'),
 ('{a} walked.\n{a} did not run.\n{a} stopped.', 'walk no stop'),
 ('{a} smiled and {b} waved.\n{b} laughed.\n{a} clapped.', 'smile wave laugh clap'),
 ('{a} ne darwaza khola.\n{a} stopped.\n{a} ne darwaza band kiya.', 'open stop close'),
 ('{a} opened the box.\nWho took the key?\n{a} was sad.', 'open question slump'),
 ('{a} threw the ball.\n{b} caught it.\n{b} smiled.', 'throw catch smile'),
 ('{a} ने बस्ता उठाकर दौड़ना शुरू किया।\nवह रुका।\nवह हँसा।', 'pickup run stop laugh'),
 ('{a} ne phone uthaya.\n{a} called.\n{a} ne phone rakha.', 'pickup phone place'),
 ('{a} waved.\nRuko, ruko, ruko!\nAb sab koodo!', 'wave stop jump'),
 ('{a} was scared.\n{a} turned around.\n{a} laughed.', 'shiver turn_around laugh'),
 ('{a} met {b}.\n{a} and {b} shook hands.\n{b} waved.', 'talk handshake wave'),
 ('{a} ने चाबी उठाई।\nउसने चाबी रखी।\nअब सब कूदो!', 'pickup place jump'),
 ('{a} picked up a cup.\n{a} drank water.\n{a} placed the cup.', 'pickup drink place'),
 ('{a} smiled.\n{a} danced.\n{a} jumped.', 'smile dance jump'),
 ('{a} picked up an apple.\n{a} ate it.\n{a} was happy.', 'pickup eat smile'),
 ('{a} ने ताली बजाई।\n{a} रुका।\n{a} दौड़ा।', 'clap stop run'),
 ('{a} shouted, “Don’t run!”\n{b} stopped.\n{b} nodded.', 'no stop nod'),
 ('{a} picked up a key.\n{a} dropped it.\n{a} cried.', 'pickup drop cry')]

def corpus():
    for k in range(50):
        for i,(plot,actions) in enumerate(PLOTS):
            a=CAST[k%10];b=CAST[(k+k//10+1)%10]
            site=SITES[(i+3*(k//10))%len(SITES)]
            text=plot.format(a=a,b=b)
            setting='stadium' if site=='sports' else site
            yield setting+':\n'+text,actions.split(),site

def run():
    history=[];errors=[];flags=Counter();totals=Counter();unique=set();sites=set()
    for index,(script,expected,site) in enumerate(corpus()):
        # The first location line is an explicit recorded setting, e.g. “School:”.
        try:
            unique.add(script)
            s,entry=design(script,history)
            assert s['lead'] in s['cast'] and s['cast'][s['lead']]['avatar'].startswith('deepu-')
            assert sum('avatar' in v for v in s['cast'].values())==1
            assert all('npc' in c for n,c in s['cast'].items() if n!=s['lead'])
            if history:assert history[-1]['signature']['hero_look']!=entry['signature']['hero_look']
            t=clock(s['beats'],[72]*len(s['beats']))
            p=compile_plan(s,t)
            assert [x['line'] for x in s['beats']]==script.splitlines()
            assert [w['word'] for w in p['words']]==script.split()
            actions=[x['action'] for x in p['takes'] if x['line']>1]
            assert len(p['shots'])==len(p['words']) and all(
                s['first']==s['last']==w['shot']==w['id'] for s,w in zip(p['shots'],p['words']))
            assert actions==expected,(actions,expected)
            assert s['places'][s['beats'][0]['place']]['set']==site,site
            assert all(b['shots'] and len(b['cues'])==len(b['line'].split()) for b in s['beats'])
            amount=sum(1 for r in frames(s,p))
            assert amount==p['frames']
            flags.update(p['needs_direction'])
            sites.add(site)
            totals.update(lines=len(s['beats']),takes=len(p['takes']),shots=len(p['shots']),words=len(p['words']),frames=amount)
            history.append(entry)
        except Exception as exc:
            errors.append(dict(case=index,text=script,error=repr(exc)))
    sig=[e['signature'] for e in history]
    return dict(scope='Synthetic multilingual scripts: 20 plots x 10 lead names x 5 setting variants; silent planner and frame rows only.',
                distinct_scripts=len(unique),compiled=len(history),totals=totals,locations=len(sites),failed=len(errors),
                examples=errors[:15],needs_direction=dict(flags),distinct_combined=len({digest(s) for s in sig}),
                distinct={k:len({s[k] for s in sig}) for k in sig[0]} if sig else {},
                adjacent_repeated_openings=sum(a['opening']==b['opening'] for a,b in zip(sig,sig[1:])))

if __name__=='__main__':
    result=run()
    if len(sys.argv)>1:write(sys.argv[1],result)
    print({k:v for k,v in result.items() if k not in ('examples','needs_direction')},result['examples'][:3])
    assert result['compiled']==result['distinct_scripts']==1000 and not result['failed']
    assert result['distinct_combined']>=990 and result['distinct']['sequence']>250
    assert result['adjacent_repeated_openings']<=15

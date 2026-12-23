"""Conservative cast hints. Authored roles/subjects and aliases always take priority."""
from intent import (clean, dictionary, ROLE_BY_TOKEN, BY_WORD, QUESTIONS, LINKS, NEGATE,
                    NUMBERS, MOTOR, NORMAL_PHRASES)

LABELS={'mom':'Maa','dad':'Papa','grandpa':'Dada','grandma':'Dadi','teacher':'Teacher',
        'cop':'Officer','kid':'Kid','teen girl':'Girl','sister':'Sister','brother':'Brother','friend':'Friend'}
AGENT={'ne','ने'}
INDIRECT={'ko','se','को','से'}
PRONOUNS=set('i we me us she he him her them they you my his their usne use usko uski uska uske woh wo vo vah main mein maine mujh mujhe ham hum humne isne kaun ye yeh tum tumne aap aapne sab sabne unhone मैंने उसने उसे उसको वो वह वे हम हम सब मैंने मुझे तुम्हें अपना उसकी उसके उसकी मेरा हमारा किस किसी सबने ये यह उन्होंने इसने तुम आपने तुमने'.split())
EXCLUDE=set('the a an in on of at from was were will and then suddenly along again towards yesterday today later now still first last just everyone look once one here there every after before why this that with how when under near aur ab phir kal aaj ek ekdum itna us aise toh to par pe jao hao mujhe sabhi ja tab tabhi achanak idhar udhar kyun koi sabko is uske jis kis kya jab raat paas fir saamne saath baad school gate ka ki ke subah hello ekdin apna uss arey haan mat yahan koi koi nahi हर पास सब आज फिर बाद कल पहले अब तभी अचानक फिर कभी कोई एक उस इस क्यों और जब तब तक साथ सभी पर में तो को का कि के की थे थी था है हैं भी दो उसने'.split())
COMMON_NAMES=set('अमन रोहित मीरा राहुल रिया देव दीया दिया कबीर पिया तारा रानी राज नेहा मोहन रीना सोनू मोनू गुड्डू बंटी चीकू राधा प्रिया रवि सीता आरव आर्या आशा संजू नील सिया पिंकी गोलू'.split())
ATTRIBUTION=set('said told asked shouted called replied cried whispered yelled says shouts asks promised warned screamed sighed did does was had has is can might could would will must took saw lifted found got turned went looked stood decided opened noticed kept arrived met entered bhi ko bola boli kaha pucha aaya aayi gaya gayi phir fir ghar class school aaj suddenly quietly slowly quickly bahar andar'.split())
FIRST_PERSON={'i','we','main','maine','hum','humne','ham','मैं','मैंने','हम','हमने'}
DEEPU={'deepu','dipu','दीपू','दीपु'}
THIRD_PERSON={'he','she','they','usne','woh','vo','wo','उसने','वो','वह','उन्होंने'}
EXCLUDE.update('it its that these those if until out across inside outside during in there also someone somebody people both all late classroom night morning after before nobody no did does do must wanna may next meanwhile as only par wahi wo kahe bol phir dono since because every bas uske ek ekdum thodi abhi donon aur tohi silently suddenly quietly slowly quickly'.split())

def token_names(lines,tokens,brief,locations,lexicon):
    explicit=[*brief.get('cast',{})]
    for row in lines:
        for entry in [row,*row.get('shots',[])]:
            for key in ('who','listener','speaker'):
                if entry.get(key) and entry[key] not in explicit:explicit.append(entry[key])
            for name in [*entry.get('tracks',{}),*entry.get('chorus',[])]:
                if name not in explicit:explicit.append(name)
    aliases={clean(name):name for name in explicit}
    for name,actor in brief.get('cast',{}).items():
        for alias in actor.get('names',[]):aliases[clean(alias)]=name
        role=actor.get('role')
        if role and sum(v.get('role')==role for v in brief['cast'].values())==1:
            for t,v in ROLE_BY_TOKEN.items():
                if v==role:aliases.setdefault(t,name)
    roles={}
    names=explicit[:]
    hero=next((n for n in names if n.casefold() in DEEPU or n.casefold()=='deepu d'
               or brief.get('cast',{}).get(n,{}).get('avatar')),None)
    if not hero and brief.get('lead') in names:hero=brief['lead']
    vocabulary=dictionary(tuple(lexicon.items()))
    skip=(set(vocabulary)|EXCLUDE|PRONOUNS|set(BY_WORD)|set(NUMBERS)|QUESTIONS|LINKS|NEGATE|MOTOR|
          {clean(w) for v in locations.values() for w in v.split()})
    possible={t for pair in NORMAL_PHRASES for t in pair}
    for row,ts in zip(lines,tokens):
        for j,(raw,t) in enumerate(zip(row['text'].split(),ts)):
            if not t or t in aliases:continue
            if t in DEEPU and brief.get('lead') is not False:
                hero=hero or 'Deepu'
                aliases[t]=hero
                if hero not in names:names.append(hero)
                continue
            role=ROLE_BY_TOKEN.get(t)
            if explicit:continue
            if role:
                name=LABELS.get(role,role.title())
                roles[name]=role
            else:
                word=raw.strip('“”.:,;!?()[]‘’"\'।')
                after=ts[j+1] if j+1<len(ts) else ''
                before=ts[j-1] if j else ''
                proper=word.istitle() and word.isalpha() and len(word)>1
                marked=(after in AGENT or after in INDIRECT and (proper or t in COMMON_NAMES or t.isascii())) and any(c.isalpha() for c in t)
                english=proper and (after in vocabulary or after in possible or after in ATTRIBUTION or after=='and' or before in ('to','and','with','from','gave','handed','called','told','asked') or raw.endswith(':'))
                if t in skip or not (marked or english or t in COMMON_NAMES and t not in ('दिया',)):continue
                name=word if not word.isascii() else word.title()
            aliases[t]=name
            if name not in names:names.append(name)
    if not explicit:
        terms={t for ts in tokens for t in ts}
        if terms&FIRST_PERSON and (terms&THIRD_PERSON or names):
            # A first-person introduction names the narrator rather than a second actor.
            intro=any((a in ('main','मैं') and b in DEEPU and c in ('hu','hoon','hun','हूँ','हूं'))
                      or (a=='i' and b=='am' and c in DEEPU)
                      for ts in tokens for a,b,c in zip(ts,ts[1:],ts[2:]))
            narrator=hero if intro and hero else 'Lead'
            if narrator not in names:names.insert(0,narrator)
            for t in FIRST_PERSON:aliases[t]=narrator
            if terms&THIRD_PERSON and len(names)==1:
                names.append('Other')
                for t in THIRD_PERSON:aliases[t]='Other'
    return names,roles,aliases

def mentions(ts,aliases):
    result=[]
    for i,t in enumerate(ts):
        name=aliases.get(t)
        if not name:continue
        before=ts[i-1] if i else ''
        after=ts[i+1] if i+1<len(ts) else ''
        indirect=after in INDIRECT or before in ('to','from','with','called','gave','handed','told','asked','hugged','pushed','met','saw')
        if i>=2 and before in ('her','his','their','my') and ts[i-2] in ('called','saw','asked','told','with','to','hugged','met'):indirect=True
        result.append((name,after in AGENT,indirect))
    return result

def subjects(ts,aliases,default=None):
    refs=mentions(ts,aliases)
    actor=next((n for n,marked,_ in refs if marked),None)
    if not actor:
        actor=next((n for n,_,obj in refs if not obj),default)
    other=next((n for n,_,_ in refs if n!=actor),None)
    return actor,other

def cast_sheet(lines,tokens,brief,locations,lexicon):
    names,roles,aliases=token_names(lines,tokens,brief,locations,lexicon)
    leads=[];listeners=[]
    for row,ts in zip(lines,tokens):
        who,other=subjects(ts,aliases)
        actor=row.get('who',who)
        leads.append(actor)
        listeners.append(row.get('listener',other if other!=actor else None))
    if not names or (not leads[0] and not brief.get('cast') and
                     (listeners[0] or set(tokens[0])&PRONOUNS) and 'Lead' not in names
                     and not any(t in DEEPU for t in tokens[0])):
        names.insert(0,'Lead')
    return names,roles,leads,listeners,aliases

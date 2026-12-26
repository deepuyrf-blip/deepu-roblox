"""Local, deterministic bilingual action hints. The author supplies actual blocking."""
import unicodedata
import re
from gestures import POSES
from functools import lru_cache

VOCAB={
    'walk':'walk walks walking walked chal chalo chali chala chale chalta chalti chalte chalna chaltaa chalane चलो चलना चलते चलती चलता चली चले चला चलाने',
    'run':'run runs running ran sprint sprinted dash dashed daud daudo dauda daudi daudna bhaag bhago bhaago bhaga bhaaga bhaagi bhaage दौड़ भागो भागा भागी भागे दौड़ना दौड़ो दौड़ा दौड़ी दौड़े',
    'jump':'jump jumps jumping jumped leap kood kud kudo kooda koodi koodo kudna koodna uchhal uchhlo कूद कूदे कूदो कूदा कूदी कूदना उछला उछलो',
    'sit':'sit sat sitting baith baitha baithe baitho baithi बैठो बैठ बैठा बैठी बैठे',
    'stand':'stand stood khada khadi खड़ा खड़ी',
    'sleep':'sleep asleep sleeping soya soyi सोया सोई',
    'drink':'drink drank drinks drinking peena piya piyo पी पिया पियो',
    'eat':'eat eats ate eating kha khaya khao khayi खाना खाया खाई खा खाओ',
    'drive':'drive drives drove driving chalaya chalayi chalai chalate chalati चलाया चलाई चलाते चलाती',
    'open':'open opens opened khol khola kholi kholo khulta khula खोला खोली खोलो खोल खुला',
    'close':'close closes closed shut band बंद',
    'pickup':'pickup uthao uthaya uthayi uthai uthaye uthata uthate उठाओ उठाया उठाई उठाए उठाये उठाता उठाते',
    'give':'give gave gives pass passed handed diya di de dena do diye दो दे दी दिया दिए देना दीजिए',
    'grab':'grab grabbed pakda pakdi pakdo पकड़ा पकड़ी पकड़ो',
    'drop':'drop drops dropped giraaya giraya girayi गिराया गिराई',
    'place':'placed put rakha rakhi rakh rakhe rakho रख रखा रखी रखे रखो',
    'throw':'throw throws threw thrown phenka phenki phenko phenke feka feki fenka fenki fenko fenke फेंका फेंकी फेंके फेंको',
    'catch':'catch caught लपका',
    'phone':'calling called calls call dialled dialed कॉल',
    'clap':'clap claps clapped clapping taali tali taaliyan taliyan ताली तालियां तालियाँ',
    'cry':'cry cries cried crying roya royi रोया रोई',
    'laugh':'laugh laughs laughed laughing hansa hansi hanse hase hasne hansne हंसा हँसा हँसी हंसी हँसे हंसे हँसने हंसने',
    'hug':'hug hugs hugged hugging गले gale',
    'handshake':'handshake handshakes',
    'fall':'fall fell falling gira giri गिरा गिरी',
    'swim':'swim swam swimming taira तैरा तैर',
    'climb':'climb climbed climbing chadha चढ़ा चढ़ी',
    'punch':'punch punched घूंसा मुक्का',
    'fight':'fight fought fighting lada ladai लड़ाई लड़ा',
    'read':'read reads reading padha padhi padh पढ़ा पढ़ी पढ़',
    'type':'typing typed',
    'knock':'knock knocked khatkhataya खटखटाया',
    'look_back':'turned palta muda mudi mude mudkar palti मुड़ा मुड़ी मुड़े मुड़कर पलटी पलटा',
    'notice':'noticed spotted dekha dekhi dekhe देखा देखी देखे',
    'shiver':'shivering shivered kaanp कांप काँप',
    'whisper':'whisper whispered फुसफुसाया',
    'snap_photo':'photographed selfie सेल्फी',
    'search':'search searched looking ढूंढा ढूँढा',
    'wave':'wave waves waving waved salaam हेलो',
    'point':'pointed dikhao dikhaya दिखाओ दिखाया',
    'dance':'dances dancing naacho nacho नाचो नाचा',
    'cheer':'cheer cheers cheering jeeti जीती',
    'stop':'stopped stops rukna ruka ruki ruke rukiye रुकी रुका रुके',
    'nod':'nodded',
    'unlock':'unlocked unlock',
    'lock':'locked lock',
    'listen':'listen listened heard suna suni सुना सुनी',
    'kick':'kick kicked kicks laat लात',
    'carry':'carry carried carries carrying held holding',
    'push':'push pushed dhakka धक्का',
    'pull':'pull pulled kheencha खींचा',
    'kneel':'kneel knelt kneeling',
    'cook':'cooked cooking',
    'yawn':'yawned yawning ubaasi उबासी',
    'smile':'smile smiles smiled smiling muskuraya muskurayi muskurai मुस्कुराया मुस्कुराई',
    'hide_face':'hid-face',
}
NEGATE={'not','didnt','dont','doesnt','never','no','nahi','nahin','nhi','mat','नहीं','नही','मत'}
TURNS={'but','then','instead','par','lekin','magar','phir','फिर','पर','लेकिन','मगर'}
QUESTIONS={'can','could','would','should','who','whose','what','why','how','where','when','did','do','does','has','have','are','was','will','is','kya','क्या','kaun','कौन','kaise','कैसे','kyun','क्यों','kahan','कहाँ','kab','कब'}
OBJECTS={
    'phone':'phone mobile smartphone मोबाइल फोन फ़ोन',
    'door':'door gate darwaza darwaja darvaaza darwaaza darwaze दरवाजा दरवाज़ा दरवाज़े दरवाजे गेट',
    'key':'key keys chabi chaabi चाबी चाभी',
    'cup':'cup water glass paani pani juice पानी गिलास जूस कप',
    'apple':'apple seb सेब',
    'bag':'bag backpack schoolbag basta बैग बस्ता',
    'box':'box boxes dabba डब्बा डिब्बा बॉक्स',
    'parcel':'parcel parcels package packages पार्सल',
    'book':'book kitab kitaab किताब किताबें',
    'ball':'ball football गेंद बॉल',
    'chair':'chair sofa bench kursi कुर्सी सोफा बेंच',
    'camera':'camera कैमरा',
    'pencil':'pencil pencils पेंसिल',
    'controller':'controller कंट्रोलर',
}
def clean(s):
    return ''.join(x for x in unicodedata.normalize('NFC',s.casefold()) if unicodedata.category(x)[:1] in 'LNM')

BY_WORD={clean(w):k for k,words in OBJECTS.items() for w in words.split()}
BY_WORD.update({k+'s':k for k in OBJECTS})
NUMBERS={clean(w):i+1 for i,words in enumerate(('one ek एक 1 १','two do दो 2 २','three teen तीन 3 ३','four chaar char चार 4 ४','five paanch panch पांच पाँच 5 ५','six chhe छह 6 ६','seven saat सात 7 ७','eight aath आठ 8 ८','nine nau नौ 9 ९','ten das दस 10 १०')) for w in words.split()}
PHRASES={
    'pick up':'pickup','picked up':'pickup','picks up':'pickup','picking up':'pickup',
    'stood up':'stand','sat down':'sit','sits down':'sit','stand up':'stand','got up':'get_up',
    'turned around':'turn_around','went back':'turn_around','high five':'high_five',
    'shook hands':'handshake','gave up':'surrender','looked back':'look_back',
    'looking back':'look_back','put down':'place','ran away':'run','walked away':'walk',
    'took off':'run','fell down':'fall','let go':'drop','took photo':'snap_photo',
    'haath milaya':'handshake','हाथ मिलाया':'handshake','haath hilaya':'wave','हाथ हिलाया':'wave',
    'gale lagaya':'hug','गले लगाया':'hug','uth khada':'stand','उठ खड़ा':'stand',
    'pakad liya':'grab','पकड़ लिया':'grab','de diya':'give','दे दिया':'give',
    'de di':'give','दे दी':'give','rakh diya':'place','रख दिया':'place','छोड़ दिया':'drop',
    'gave back':'give','handed over':'give','fell asleep':'sleep','took out':'pickup',
    'hid face':'hide_face',
    'baith gaya':'sit','बैठ गया':'sit','khadi hui':'stand','खड़ी हुई':'stand',
    'uth gaya':'stand','uth gayi':'stand','उठ गया':'stand','उठ गई':'stand',
    'muskura diya':'smile','muskura di':'smile','मुस्कुरा दिया':'smile','मुस्कुरा दी':'smile',
    'darr gaya':'shock','dar gaya':'shock','डर गया':'shock','डर गई':'shock',
    'andar gaya':'walk','andar gayi':'walk','अंदर गया':'walk','अंदर गई':'walk',
    'bahar nikla':'walk','bahar nikli':'walk','बाहर निकला':'walk','बाहर निकली':'walk',
    'bahar aaya':'walk','bahar aayi':'walk','बाहर आया':'walk','बाहर आई':'walk',
    'peeche dekha':'look_back','piche dekha':'look_back','पीछे देखा':'look_back',
    'palat gaya':'turn_around','palat gayi':'turn_around','पलट गया':'turn_around','पलट गई':'turn_around',
    'mud gaya':'look_back','mud gayi':'look_back','मुड़ गया':'look_back','मुड़ गई':'look_back',
    'ruk gaya':'stop','ruk gayi':'stop','रुक गया':'stop','रुक गई':'stop',
    'pahunch gaya':'stop','pahunch gayi':'stop','पहुँच गया':'stop','पहुँच गई':'stop',
    'arrived at':'stop','came out':'walk','went inside':'walk','stepped outside':'walk',
    'dar gayi':'shock','darr gayi':'shock','हाथ उठाकर':'wave','haath uthakar':'wave',
    'chal padi':'walk','चल पड़ी':'walk','chal pada':'walk','चल पड़ा':'walk',
    'took back':'receive','dropped off':'place','passed out':'fall',
    'on phone':'phone','phone par':'phone','फोन पर':'phone','फ़ोन पर':'phone',
    'phone pe':'phone','फोन पे':'phone','khol diya':'open','खोल दिया':'open',
    'rakh diye':'place','रख दिए':'place','रख दी':'place','rakh di':'place',
    'haath uthaya':'wave','हाथ उठाया':'wave','took pictures':'snap_photo',
    'le liya':'grab','le li':'grab','ले लिया':'grab','ले ली':'grab',
}
ROLE_WORDS={
    'mom':'maa mummy mumma mamma mom mother ammi मां माँ मम्मी अम्मी माता',
    'dad':'papa pita dad daddy father पापा पिता डैडी',
    'grandma':'grandma grandmother dadi nani दादी नानी',
    'grandpa':'grandfather grandpa dada nana दादा नाना',
    'brother':'brother bhai भाई bhaiya भैया',
    'sister':'sister behen bahan बहन दीदी didi',
    'kid':'child boy ladka bachcha बच्चा लड़का',
    'teen girl':'girl ladki लड़की','friend':'dost friend दोस्त',
    'teacher':'teacher sir madam adhyaapak अध्यापक शिक्षिका टीचर मास्टर',
    'pupil':'pupil student bachche छात्र छात्रा स्टूडेंट',
    'principal':'principal प्रिंसिपल','chef':'chef cook बावर्ची शेफ',
    'shopkeeper':'shopkeeper dukandaar दुकानदार','cop':'cop police policeman पुलिस सिपाही',
    'doctor':'doctor dr डॉक्टर डाक्टर','nurse':'nurse नर्स','astronaut':'astronaut अंतरिक्षयात्री',
    'farmer':'farmer kisan किसान','driver':'driver ड्राइवर','manager':'boss manager बॉस मैनेजर',
    'waiter':'waiter वेटर','coach':'coach कोच','mayor':'mayor मेयर','robber':'robber thief chor चोर',
    'detective':'detective jasoos जासूस','scientist':'scientist वैज्ञानिक','pilot':'pilot पायलट',
    'courier':'courier postman postwoman डाकिया','cricketer':'cricketer क्रिकेटर',
}
ROLE_BY_TOKEN={clean(w):k for k,words in ROLE_WORDS.items() for w in words.split()}
LINKS={clean(w) for w in 'but then and aur fir phir lekin magar फिर लेकिन मगर और तभी तो tabhi afterwards'.split()}
NORMAL_PHRASES={tuple(clean(w) for w in phrase.split()):k for phrase,k in PHRASES.items()}
STEPS={'take','takes','took','taking'}
HAND_RAISES={'raise','raises','raised','raising','lift','lifts','lifted','lifting'}
MOTOR={clean(t) for t in 'car cab taxi jeep bus buggy truck gaadi gadi कार गाड़ी गाडी ट्रक'.split()}
PAIR_WORDS={'both','dono','donon','दोनों'}
def is_pair(words):
    return any(clean(w) in PAIR_WORDS for w in words)
GERUNDS={clean(k):v for k,v in {
    'uthakar':'pickup','uthake':'pickup','उठाकर':'pickup','उठाके':'pickup',
    'kholkar':'open','खोलकर':'open','kholke':'open','खोलके':'open','pakadkar':'grab','पकड़कर':'grab',
    'dekhkar':'notice','dekhke':'notice','देखकर':'notice','देखके':'notice',
    'daudkar':'run','दौड़कर':'run','bhagkar':'run','भागकर':'run','mudkar':'look_back',
    'मुड़कर':'look_back','बैठकर':'sit','baithkar':'sit','चलकर':'walk','chalkar':'walk',
}.items()}
# A voice transcript often omits commas. Restrict the extra boundaries to
# unambiguous consecutive events; keep compound verbs, counts and repeats intact.
SEQUENTIAL={clean(w) for w in (
    'dauda daudi bhaaga bhaagi bhaga bhagi kooda koodi ruka ruki muda mudi muskuraya muskurai '
    'दौड़ा दौड़ी भागा भागी कूदा कूदी रुका रुकी मुड़ा मुड़ी मुस्कुराया मुस्कुराई '
    'ran sprinted jumped stopped turned waved smiled nodded laughed slipped fell').split()}

@lru_cache(12)
def dictionary(items):
    result={clean(w):a for a,line in items for w in line.split()}
    result.update({clean(w):a for a,line in VOCAB.items() for w in line.split()})
    result.update(GERUNDS)
    return result

def quantities(tokens):
    return [(i+1,NUMBERS[t],BY_WORD[tokens[i+1]]) for i,t in enumerate(tokens[:-1])
            if t in NUMBERS and tokens[i+1] in BY_WORD]

CLAP_TERMS={clean(x) for x in VOCAB['clap'].split()}
def clap_count(tokens):
    """Only count a local, explicit repetition. Never borrow a quantity from a prop."""
    for i,t in enumerate(tokens):
        if t not in CLAP_TERMS:continue
        if tokens[i+1:i+2]==['twice']:return 2
        if tokens[i+1:i+2]==['thrice']:return 3
        for j in (i-2,i+1):
            if j>=0 and j+1<len(tokens) and tokens[j] in NUMBERS and tokens[j+1] in ('baar','bar','बार','times'):
                return NUMBERS[tokens[j]]
        if i and t in ('claps','taaliyan','taliyan','तालियां','तालियाँ') and tokens[i-1] in NUMBERS:
            return NUMBERS[tokens[i-1]]

def clauses(line,lexicon):
    """Separate coordinated events without cutting names, nouns or every connector."""
    raw=line.split()
    words=[{'word':w} for w in raw]
    ts=[clean(w) for w in raw]
    starts=[1]
    for i in range(1,len(raw)):
        adjacent=ts[i-1] in SEQUENTIAL and ts[i] in SEQUENTIAL
        if ts[i] not in LINKS and ts[i-1] not in GERUNDS and not re.search(r'[;.!?।,]$',raw[i-1]):
            if not adjacent or ts[starts[-1]-1] in QUESTIONS or NEGATE.intersection(ts[starts[-1]-1:i+2]):continue
        if i+1<len(ts) and ts[i] in LINKS and ts[i+1] in LINKS:continue
        left=parse(words,starts[-1],i+1,lexicon)[0]
        right=parse(words,i+1,len(words)+1,lexicon)[0]
        if adjacent and left==right:continue
        if left not in ('talk','think') and right!='talk':starts.append(i+1)
    return [(start,stop,*parse(words,start,stop,lexicon)) for start,stop in zip(starts,starts[1:]+[len(words)+1])]

def parse(words,start,end,lexicon):
    terms=[clean(w['word']) for w in words[start-1:end-1]]
    vocabulary=dictionary(tuple(lexicon.items()))
    hits=[(vocabulary[t],j) for j,t in enumerate(terms) if t in vocabulary and t not in NEGATE]
    # "do" can mean two or an auxiliary; a vehicle noun alone is not driving.
    hits=[(a,j) for a,j in hits if not (terms[j] in ('do','दो') and
          (j==0 or j+1<len(terms) and (terms[j+1] in BY_WORD or terms[j+1] in NEGATE or
            terms[j+1] in CLAP_TERMS or terms[j+1] in ('baar','bar','बार')))) and terms[j]!='गाड़ी']
    for j,pair in enumerate(zip(terms,terms[1:])):
        if pair in NORMAL_PHRASES:
            hits=[(a,i) for a,i in hits if i not in (j,j+1)]
            hits.append((NORMAL_PHRASES[pair],j))
    for j in range(len(terms)-2):
        verb,determiner,noun=terms[j:j+3]
        if verb in STEPS and determiner in ('a','one','another') and noun=='step':
            hits.append(('walk',j))
        if verb in HAND_RAISES and determiner in ('a','one','his','her','their') and noun=='hand':
            hits.append(('wave',j))
    if 'up' in terms:
        for j,x in enumerate(terms):
            if x in ('pick','picks','picked','picking') and 'up' in terms[j+1:]:hits.append(('pickup',j))
    hits.sort(key=lambda v:v[1])
    mid=(len(terms)-1)//2
    obj=next((BY_WORD[t] for t in terms if t in BY_WORD),None)
    if obj and not hits:
        take=next((j for j,x in enumerate(terms) if x in ('took','takes','liya','li','लिया','ली')),None)
        if take is not None and not any(x in terms for x in ('photo','photos','picture','pictures')):hits.append(('grab',take))
    if terms and terms[0] in QUESTIONS and len(terms)>1 and (words[end-2]['word'].endswith('?') or
            any(t in ('sakte','sakti','sakta','सकते','सकती','सकता') for t in terms)):
        return 'question',start+next((i for a,i in hits if a!='shock'),mid),obj
    if not hits:
        i=next((i for i,v in enumerate(terms) if v in NEGATE),None)
        return ('no',start+i,obj) if i is not None else ('talk',start+mid,obj)
    # Prefer a physical verb over an interjection such as "kya" or "hey".
    action,i=next(((a,i) for a,i in hits if a not in ('shock','shrug','nod','wave','think')),hits[0])
    left=max([-1]+[j for j,t in enumerate(terms[:i]) if t in TURNS])
    right=next((j for j,t in enumerate(terms) if j>i and t in TURNS),len(terms))
    neg=next((j for j in range(left+1,right) if terms[j] in NEGATE),None)
    if neg is not None:return 'no',start+neg,obj
    if action=='walk' and set(terms)&MOTOR and terms[i] in ('chala','chalane','चला','चलाने'):action='drive'
    if action=='drive' and not set(terms)&MOTOR and terms[i] in ('chalate','chalati','चलाते','चलाती'):action='walk'
    if action in ('open','close','unlock','lock') and any(BY_WORD.get(t)=='door' for t in terms):obj='door'
    if action in ('phone','call') and obj not in (None,'phone'):obj='phone'
    if action=='pickup' and i and terms[i-1] in ('khada','खड़ा','उठ','uth'):action='stand'
    if action=='give' and any(t in ('dekh','देख','kar','कर','khol','खोल') for t in terms[:i]):action='talk'
    if action=='give' and not obj and terms[i] in ('di','diya','दी','दिया') and not any(t in ('ko','को','de','दे','usko','उसे') for t in terms):action='talk'
    if action=='close' and obj not in ('door','box') and 'band' in terms:action='stop'
    return action,start+i,obj

def job_hint(text):
    """Small safe subset of English/Hindi job notes. Structured cues win."""
    parts=[clean(t) for t in text.split()]
    if any(t in NEGATE for t in parts):return {}
    found={}
    if any(t in parts for t in ('blink','blinks','blinking','झपकाती','झपकता')):
        found['blink']=True
    if re.search(r'\b(raise|raises|lift|lifts)\b.*\b(brow|brows|eyebrow|eyebrows)\b',text,re.I):
        found['brow']=1
    obj=next((BY_WORD[t] for t in parts if t in BY_WORD),None)
    if obj:
        if any(x in parts for x in ('pick','picks','picked','pickup','uthaya','उठाया')):found.update(do='pickup',object=obj)
        elif any(x in parts for x in ('give','gives','gave','passes','diya','दिया')):found.update(do='give',object=obj)
        elif any(x in parts for x in ('opens','open','khola','खोला')):found.update(do='open',object=obj)
    return found

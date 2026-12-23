"""A portable prop can exist in only one set at a time. Coordinates stay set-local."""
from copy import deepcopy
from direct import require

STATIONARY={'door','chair'}

class Continuity:
    def __init__(self,story,objects,owners):
        self.choice=story.get('travel_props',False)
        require(type(self.choice)==bool or isinstance(self.choice,list) and
                all(isinstance(k,str) and k for k in self.choice),'travel_props must be a boolean or a list of prop IDs')
        if isinstance(self.choice,list):
            require(len(set(self.choice))==len(self.choice),'Repeated travel prop ID')
        self.objects=objects
        self.owners=owners
        self.where={}
        self.changes=[]
        self.visited=set()
        self.last=None
        self.initial={}
        for place,items in objects.items():
            for key,spec in items.items():
                if self.enabled(key,spec):
                    require(key not in self.initial,f'{key}: declare a travelling object in one starting set only')
                    self.initial[key]=place

    def enabled(self,key,spec):
        return (self.choice is True or isinstance(self.choice,list) and key in self.choice) and spec['kind'] not in STATIONARY

    def enter(self,shot):
        here=shot['place']
        if here==self.last or not self.choice:return
        if self.last is not None:
            for key,spec in self.objects[self.last].items():
                if self.enabled(key,spec):self.where.setdefault(key,self.last)
        self.last=here
        for key,spec in self.objects[here].items():
            if self.enabled(key,spec):self.where.setdefault(key,here)
        for key,old in list(self.where.items()):
            if old==here:continue
            owner=self.owners[old].get(key)
            if not owner or owner[0] not in shot['positions']:continue
            require(owner not in self.owners[here].values(),f"{key}: {owner} occupied on arrival in {here}")
            if key not in self.objects[here]:
                local_only={'owner','hand','at','support','supports','last_at','initial_open','closer','travel_start'}
                self.objects[here][key]={k:deepcopy(v) for k,v in self.objects[old][key].items() if k not in local_only}
                self.objects[here][key]['travel_start']=shot['f']
            elif 'travel_start' not in self.objects[here][key] and here not in self.visited:
                raise ValueError(f'{key}: duplicate destination prop; declare the portable object once')
            self.owners[here][key]=self.owners[old].pop(key)
            self.where[key]=here
            self.changes.append(dict(frame=shot['f'],shot=shot['id'],key=key,previous=old,place=here,owner=owner[:]))
        self.visited.add(here)

    def check(self,key,kind,place):
        if not self.enabled(key,dict(kind=kind)):return
        loc=self.where.get(key,self.initial.get(key,place))
        require(loc==place,f'{key} is still in {loc}; show the pickup and carry or give different objects distinct IDs')

    def finish(self,plan):
        if isinstance(self.choice,list):
            available={k for items in self.objects.values() for k,v in items.items() if self.enabled(k,v)}
            require(set(self.choice)<=available,'Unknown or fixed travel prop: '+str(sorted(set(self.choice)-available)))
        if self.changes:plan['transitions']=self.changes

def state(plan,place,key,frame):
    """Return visibility, initial owner and first applicable local event frame."""
    spec=plan['props'][place][key]
    owner=[spec['owner'],spec.get('hand','right')] if spec.get('owner') else None
    visible=frame>=spec.get('travel_start',1)
    start=0
    for row in plan.get('transitions',()):
        if row['frame']>frame:break
        if row['key']!=key:continue
        if row['previous']==place:visible=False
        if row['place']==place:
            visible=True
            owner=row['owner']
            start=row['frame']
    return visible,owner if visible else None,start

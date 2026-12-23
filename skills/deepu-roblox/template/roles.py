"""Costuming, silhouette and background business for speaking leads and extras."""
from functools import lru_cache
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
@lru_cache(None)
def wardrobe():
    return json.loads((ROOT/'outfits/catalog.json').read_text())

# Roles share fabrics deliberately. Staging, props, job and silhouette distinguish them.
GROUPS=[
('pupil|student|school kid|class monitor|prefect|nerd','8sbvxs8fn8 cobalt fx88mpvt28','satchel','read'),
('teacher|principal|professor|librarian|secretary','4pxn8nvh93 6trw8pkwvc 6836r5p5j8','glasses','read'),
('dad|flannel dad|uncle|grandpa|old man','xv2sj2qfbn 844ksb22zs s8nt6rr2h4','glasses','check'),
('mom|aunt|grandma|old lady','6trw8pkwvc 4p5hkj3tjp 5f3276g7xc','bun','chat'),
('kid|brother|little brother|skater|gamer|teen|runner','tide cobalt 47q2frgfc4 3xnp5p8svd saffron','cap','wave'),
('sister|little sister|friend|teen girl|neighbour','cherry mint orchid jg84cdb259','bun','wave'),
('cop|guard|detective|security','rx2325hwvf kx89xp9gtb','badge','watch'),
('doctor|nurse|paramedic|surgeon','grkk9npqgz','medical','check'),
('chef|baker|cook','bk6hbfjth5','chef','serve'),
('firefighter|rescuer','qr28k9bxzd','helmet','watch'),
('mechanic|janitor|plumber|technician','g8zbjdp7fd','cap','check'),
('pilot|captain','2r29tq2tx7','badge','watch'),
('mailman|courier|delivery rider','sea fx88mpvt28','satchel','carry'),
('ticket clerk|waiter|cashier|shopkeeper|vendor|barista','pine saffron ember','apron','serve'),
('mayor|businessman|businesswoman|rich guy|lawyer|manager','8s79hgdzwt mkb74v6bbw kx89xp9gtb','tie','check'),
('scientist|inventor|researcher','8s79hgdzwt grkk9npqgz','glasses','read'),
('astronaut|space pilot','76gq34qh84','badge','wave'),
('ranger|farmer|gardener|hiker|explorer','b45wz9f4tv h2czd8m8jz pine','cap','watch'),
('fisherman|sailor','7vw97ptnfd','cap','carry'),
('coach|football player|goalkeeper|athlete|cricketer','9fnbpnh4hg vz6gbmgq5t qjvjp5q37q','stripe','cheer'),
('swimmer|lifeguard|surfer','pwkd5j2hf3 hbcpc2mqd8','stripe','wave'),
('ninja|karate kid','98m6tvmvxp h3vd79nvnv rbct78dq7j','stripe','watch'),
('tennis player','crrhhj7jtz','stripe','cheer'),
('ballerina|dancer','52tqcnzzr2','bun','cheer'),
('driver|biker|racer','k7tp6w7r5z mc4ds5ngfs','helmet','watch'),
('cowboy|sheriff','pvnhcpmwpf','badge','wave'),
('knight','scv5hhg6hm','helmet','watch'),
('viking','jrjf229ggb','helmet','cheer'),
('diver','jn2jfxzdzj','glasses','wave'),
('tiger kid','3k8c783f25','stripe','wave'),
('bear kid','c87cf4dwxx','bun','wave'),
('panda kid','qp6gknhgtv','bun','wave'),
('shark kid','spq6mdz5tj','stripe','cheer'),
('fox kid','bw73bbt4n5','stripe','wave'),
('cat kid','tchkdtjh52','bun','wave'),
('penguin kid','9c98pk8wj5','stripe','watch'),
('dino kid','6jp7f2mhjx','stripe','cheer'),
('visitor|pedestrian|passenger|guest|local','c9mtvvzpmw 844ksb22zs 2m4pqtf8fr s8nt6rr2h4 sea pine','casual','chat'),
('baby sister|baby brother','cherry mint tide','casual','wave'),
('bald principal','8s79hgdzwt kx89xp9gtb','tie','watch'),
('gorilla dad|bodybuilder','qjvjp5q37q 9fnbpnh4hg','stripe','cheer'),
('bully|track kid|drip teen','fx88mpvt28 3xnp5p8svd nv7mdpm8nv','cap','watch'),
('lunch lady','bk6hbfjth5','apron','serve'),
('karen','4p5hkj3tjp 6836r5p5j8','glasses','chat'),
('robber','mc4ds5ngfs','cap','carry'),
('ghost kid','v475hfc7cx mint','casual','watch'),
('goth|goth girl','crzrtk5j59 5jd3rdxgvt','casual','watch'),
('cheerleader','cherry orchid','stripe','cheer'),
('cozy girl|cozy boy','qd84s3gh36 cfh658vg3d','casual','read'),
('e-boy|e-girl|gen alpha kid','zc2x7gxwjs x4m7bp4k92','cap','check'),
('straw hat kid','h2czd8m8jz','cap','wave'),
('bunny kid','mint orchid','ears','cheer'),
('cow kid','9tnr4xndfg','casual','wave'),
('pirate','zxbr6zf2dq','badge','watch'),
('steampunk','gk3gpgdc4h','glasses','read'),
('y2k girl','65xqfxfhvf','bun','wave'),
('techwear','5jd3rdxgvt','cap','check'),
('puffer kid','nv7mdpm8nv','cap','wave'),
('windbreaker','s8nt6rr2h4','casual','cheer'),
('bomber','k7tp6w7r5z','casual','chat'),
('trench coat','6836r5p5j8','glasses','watch'),
('christmas kid','fs47bkm8kj 8x3txg5p56','cap','cheer'),
('alien','sgds3xw4gw 76gq34qh84','antenna','watch'),
]
ROLES={name:(shirts.split(),detail,job) for names,shirts,detail,job in GROUPS for name in names.split('|')}

def locals_for(place):
    if place in ('campus','school','classroom','hallway','library','cafeteria'):
        return ['pupil','student','teen','friend','teacher','prefect','kid','class monitor']
    if place in ('diner','kitchen','market'):return ['vendor','visitor','waiter','chef','cashier','guest']
    if place in ('forest','meadow','hills','park'):return ['hiker','ranger','farmer','runner','friend']
    if place=='beach':return ['surfer','swimmer','lifeguard','fisherman','kid']
    if place=='sports':return ['athlete','coach','cricketer','football player','runner','friend']
    if place=='space':return ['astronaut','scientist','space pilot']
    if place=='office':return ['manager','businessman','secretary','lawyer','visitor']
    if place in ('living','bedroom','bathroom'):return ['mom','brother','sister','dad','grandma']
    return ['local','courier','friend','visitor','pedestrian','businessman','kid','shopkeeper','teen','guard']

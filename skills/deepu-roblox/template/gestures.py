"""Pose library. Angles are in degrees; distances are local metres.

The solve for ground contact, walking, dialogue and hand targets is separate.
Use pose keys on top of these starts. Every named gesture below has a distinct
silhouette or motion, including the quick comedy poses.
"""
import math

# left, right, abduction, left/right elbow flexion, torso pitch, head tilt
POSES = {
    'arms_up':(172,172,9,3,3,-6,0),
    'bro_hook':(47,84,26,54,91,12,-8),
    'tada':(121,133,50,5,7,-11,-8),
    'hands_on_head':(161,161,26,72,72,3,8),
    'head_grab_point':(155,93,21,66,8,4,-12),
    'arms_crossed':(49,57,-31,97,96,-3,5),
    'point_accuse':(25,106,14,53,6,12,-7),
    'rant_fist':(61,94,26,78,73,11,-7),
    'hands_on_hips':(-14,-14,24,102,102,-4,-5),
    'stomp_arms':(25,-21,22,10,17,11,0),
    'hands_behind_head':(166,166,37,91,91,-12,0),
    'slump':(12,9,4,6,7,22,10),
    'facepalm':(7,108,5,4,64,7,8),
    'adore_chin':(76,81,-13,85,83,-4,-10),
    'hug_self':(72,79,-20,68,68,4,11),
    'cute_lean':(19,47,14,19,64,8,-15),
    'selfie':(27,119,19,39,3,-4,-14),
    'hold_up':(75,125,9,38,17,1,7),
    'give':(26,76,4,20,15,12,3),
    'receive':(76,73,-7,23,25,8,-6),
    'shove':(93,94,4,3,2,14,0),
    'throw_windup':(73,189,22,22,60,-12,9),
    'throw_release':(-27,87,7,13,3,19,-8),
    'reach_down':(15,53,6,12,4,41,-6),
    'lean_back_pull':(69,77,6,53,48,-21,5),
    'cast':(50,155,12,37,32,-9,2),
    'kneel':(18,15,12,33,31,9,6),
    'type':(44,43,6,47,46,9,-4),
    'clutch':(57,58,-13,66,62,6,-7),
    'peek':(141,14,16,41,17,9,18),
    'salute':(4,120,18,6,55,-2,1),
    'cane_stand':(16,23,9,8,24,14,-4),
    'write_lap':(34,57,9,28,25,17,4),
    'rest':(0,0,3,3,3,0,0),
    'sit':(19,18,5,9,12,5,0),
    'stand':(32,29,8,16,14,11,-2),
    'hug':(83,86,24,38,36,7,14),
    'handshake':(4,58,7,8,34,7,2),
    'eat':(32,79,5,28,85,6,3),
    'eat_at_face':(23,91,-7,32,79,7,-5),
    'drink':(3,103,1,4,73,-5,-4),
    'phone':(54,63,5,57,42,6,-9),
    'drive':(77,77,10,24,24,1,-2),
    'open':(16,87,6,9,21,7,-4),
    'close':(9,92,10,12,4,11,5),
    'pickup':(19,49,6,8,10,30,-6),
    'place':(11,67,6,15,11,23,4),
    'grab':(42,82,3,25,23,8,3),
    'drop':(15,61,16,19,7,4,-4),
    'throw':(33,156,22,22,45,-10,-4),
    'clap':(71,72,-19,42,43,3,1),
    'cry':(96,98,-2,73,72,17,7),
    'sleep':(67,65,2,84,82,13,23),
    'fall':(117,104,43,7,12,-17,13),
    'get_up':(42,74,27,23,33,19,-13),
    'swim':(147,29,12,27,20,25,9),
    'climb':(150,75,12,35,54,7,4),
    'fight':(83,67,19,74,87,12,6),
    'punch':(64,96,11,82,1,9,2),
    'block':(113,107,2,36,43,-9,4),
    'dodge':(15,31,23,64,51,-12,26),
    'slap':(12,119,42,5,17,6,-8),
    'knocked_back':(43,39,33,17,16,-31,17),
    'turn_around':(26,-10,14,29,16,5,9),
    'look_back':(-13,14,8,6,27,-3,-7),
    'notice':(8,14,5,12,19,5,-4),
    'sneak':(28,59,14,55,33,17,12),
    'shake':(12,70,13,24,91,-3,-8),
    'sway':(62,66,4,71,72,2,5),
    'scribble':(45,54,6,41,43,14,6),
    'reel':(74,39,7,37,85,-15,9),
    'jitter':(63,66,8,35,46,12,-4),
    'scoop':(24,79,5,18,23,20,8),
    'whisper':(9,97,0,17,76,11,-11),
    'listen':(114,6,29,66,6,8,-12),
    'search':(14,131,13,9,43,4,3),
    'read':(65,64,4,34,36,8,4),
    'pray':(79,77,-21,66,68,9,0),
    'beg':(77,83,-16,38,34,12,9),
    'crouch':(43,49,8,28,23,23,-5),
    'stretch':(170,153,15,11,20,-11,17),
    'yawn':(139,86,16,10,87,-10,5),
    'brush':(20,89,10,21,85,5,-6),
    'cook':(35,65,10,23,36,10,6),
    'sweep':(64,49,-12,17,37,16,-6),
    'lift_box':(59,60,8,23,24,16,0),
    'carry':(48,52,7,48,42,-7,-3),
    'push':(78,79,5,7,7,23,-5),
    'pull':(68,73,7,71,63,-19,7),
    'knock':(8,77,13,6,56,8,5),
    'lock':(18,71,9,21,23,9,4),
    'unlock':(13,75,5,13,22,10,-4),
    'scan':(32,83,9,33,10,6,0),
    'snap_photo':(96,96,2,42,46,1,2),
    'dribble':(15,48,25,18,15,15,3),
    'catch':(106,104,9,17,20,-8,3),
    'kick':(-29,58,32,13,8,-12,4),
    'balance':(8,7,83,9,6,2,6),
    'shiver':(59,57,-20,87,77,10,9),
    'celebrate':(151,178,32,15,5,-8,-9),
    'surrender':(121,119,34,53,51,-8,7),
    'bow_deep':(5,6,1,2,1,46,0),
    'point_left':(92,9,39,4,14,7,-7),
    'point_up':(15,171,13,20,2,-7,9),
    'point_down':(6,22,13,11,3,14,-8),
    'wave_both':(151,149,23,14,13,8,5),
    'high_five':(14,139,13,7,4,6,-4),
    'show_empty':(58,65,52,26,23,-4,6),
    'hide_face':(100,101,-9,77,78,13,-1),
    'tip_hat':(7,138,11,5,50,8,11),
    'headphones':(123,122,21,72,69,-2,7),
    'hush':(6,92,-6,8,75,3,-5),
    'present':(112,72,45,9,27,1,8),
    'tap_screen':(68,59,2,49,58,8,-6),
    'check_watch':(79,37,-12,62,36,8,11),
    'smile':(6,12,4,8,11,-3,-5)
}
LOOPS={'shake':5,'sway':.85,'scribble':4.7,'reel':2.1,'jitter':5.5,'scoop':1.7,
       'swim':.95,'climb':1.05,'clap':2.25,'cry':2.7,'fight':1.6,'type':4.2,
       'shiver':6,'brush':3.5,'wave_both':2.2,'dribble':1.8,'sweep':.9,
       'write_lap':3.5,'knock':3.1,'eat':1.4,'eat_at_face':1.6,'cook':1.5,'tap_screen':2.1,
       'wave':2.65,'laugh':3.6,'nod':2.24}
HOLD={'drive','sit','phone','read','sleep','carry','balance','kneel','surrender','rest','crouch'}


def apply(q,action,delta,weight,t):
    if action not in POSES:
        return
    a=action
    if a in LOOPS or a in HOLD:
        weight=1
    u=math.sin(2*math.pi*delta*LOOPS.get(a,1)/30)
    keys=('left','right','spread','elbowL','elbowR','lean','tilt')
    for k,x in zip(keys,POSES[a]):
        q[k]+=(x-q[k])*weight
    if a in ('climb','swim'):
        q.update(left=106+56*u,right=106-56*u,twist=13*u,tilt=-10*u)
        q['stride']=u
    elif a=='fight':
        q.update(right=77+15*u,left=77-15*u,elbowR=53-36*u,elbowL=53+36*u,twist=-14*u)
    elif a=='throw':
        w=max(0,min(1,(delta+5)/5))
        q['right']-=75*w*weight
        q['twist']+=(25-53*w)*weight
        q['lean']+=24*w*weight
    elif a=='clap':
        # Side-by-side palms meet at the centre.
        q['spread']=14-26*abs(math.cos(math.pi*delta*LOOPS[a]/30))
        q['elbowL']=q['elbowR']=25+9*u
    elif a in ('shake','knock','brush','tap_screen','type','eat','eat_at_face','scoop','scribble','write_lap'):
        q['elbowR']+=u*(17 if a in ('eat','scoop','knock') else 6)
        if a=='type':q['elbowL']-=6*u
        if a in ('eat','eat_at_face'):q['chew']=u
    elif a in ('shiver','jitter','cry'):
        q['pitch']+=3*u
        q['sway']+=.017*u
        q['lean']+=2*u
    elif a in ('sweep','reel','sway'):
        q['sway']+=.064*u
        q['twist']+=17*u
        q['right']+=11*u
        q['left']-=10*u
    elif a=='dribble':
        q['right']+=25*u
    elif a=='wave_both':
        q['spread']+=14*u
    elif a=='kick':
        q['kick']=weight
    elif a in ('look_back','turn_around','search'):
        q['turn']+=(48 if a!='search' else 40*math.sin(5*t))*weight
        q['twist']+=28*weight
    elif a in ('kneel','sneak','crouch','pickup','lift_box','get_up','place'):
        q['bend']+=weight*(.26 if a in ('kneel','crouch') else .14)
    elif a in ('hug','handshake','give','high_five'):
        q['lean']+=4*weight
    if a in ('read','phone','type','scribble','write_lap','point_down','pickup','bow_deep'):
        q['pitch']+=16*weight
    if a in ('point_up','drink','catch'):
        q['pitch']-=14*weight

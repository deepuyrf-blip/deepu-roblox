"""Fit a thrown ball to the deformed palm before framing either side of the pass."""
import math

import bpy
import numpy as np
from mathutils import Vector

from business import owner_at
from direct import require
from interaction import cradle
from prop_detail import BALL_RADIUS


def hand_vertices(actor, hand, root):
    """Return exactly the drawn hand, excluding hidden alternate hand shapes and extras."""
    index=int(hand=='left')
    if hasattr(actor,'npc'):
        side='RL'[index]
        mesh=actor.ink.meshes['Hand.Open.'+side,'wrist'+side]
        require(not mesh.hide_render, 'Use an open palm to cradle a ball')
    else:
        mesh=actor.rig.palms[index]
    obj=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    verts=np.empty((len(obj.data.vertices),3),dtype=np.float32)
    obj.data.vertices.foreach_get('co',verts.ravel())
    mat=root.matrix_world.inverted()@obj.matrix_world
    return verts@np.asarray(mat.to_3x3()).T+np.asarray(mat.translation)


def tangent(vertices, wrist, direction, radius):
    """Last sphere/vertex contact along the outward ray from the socket.

    A small sub-millimetre allowance keeps a faceted leather surface seated.
    Check the nearest sampled vertex after the solve, independently of wrist IK.
    """
    axis=np.asarray(direction,dtype=float)
    axis/=np.linalg.norm(axis)
    points=vertices-np.asarray(wrist)
    along=points@axis
    disc=radius**2-np.einsum('ij,ij->i',points,points)+along**2
    inside=disc>=0
    require(inside.any(),'Ball misses this palm; direct a custom grip')
    distance=np.max(along[inside]+np.sqrt(disc[inside]))-.0008
    require(distance>0,'Ball centre must be outside the wrist')
    offset=distance*axis
    gap=np.linalg.norm(points-offset,axis=1).min()-radius
    require(-.0015<=gap<=.001,'Check the ball against the grip surface')
    return Vector(offset),round(float(gap*1000),4)


class BallContact:
    """Store surface offsets on a single clock, independent of the number of edits."""
    def __init__(self, plan, place, cast):
        self.plan,self.place,self.cast=plan,place,cast
        self.events={}
        self.offsets={}
        self.gaps={}
        if plan.get('cut_mode')!='word':return
        for key,spec in plan['props'][place].items():
            if spec['kind']!='ball' or spec.get('file') or not spec.get('owner'):continue
            events=[e for e in plan['events'] if e['place']==place and e['key']==key]
            # Fixed bases, drops, dribbles, custom rigs and multi-set handoffs have
            # separate contact constraints. Preserve their directed sockets.
            if (not events or any(e['action'] not in ('throw','catch') or
                 e['action']=='throw' and not e.get('caught') for e in events) or
                 any(s.get('held')==key and s['place']==place for s in plan['takes']) or
                 any(e['key']==key for e in plan.get('transitions',()))):continue
            names={spec['owner'],*(e['who'] for e in events)}
            if not all(hasattr(cast[n],'npc') or hasattr(getattr(cast[n],'rig',None),'palms')
                       for n in names):continue
            self.events[key]=events
            self.offsets[key]={}
            self.gaps[key]={}

    def grips(self,f):
        for key,events in self.events.items():
            holder=owner_at(self.plan,self.place,key,f)[0]
            if not holder:
                holder=next((e['before'] for e in events if e['action']=='throw' and e['frame']==f),None)
            if holder:yield key,*holder

    def measure(self,root,f,poses):
        from objects import grip
        for key,name,hand in self.grips(f):
            actor=self.cast[name]
            wrist=grip(actor,hand,root).translation
            vertices=hand_vertices(actor,hand,root)
            scale=self.plan['props'][self.place][key].get('scale',1)
            offset,gap=tangent(vertices,wrist,cradle(poses[name]['yaw'],hand),scale*BALL_RADIUS)
            self.offsets[key][f]=offset
            self.gaps[key][f]=gap

    def flight(self):
        paths={}
        for key,events in self.events.items():
            track=self.offsets[key]
            for ev in events:
                if ev['action']!='throw':continue
                a=ev['frame']
                b=a+ev['flight']
                require(a in track and b in track, f'{key}: keep release and catch in the same set')
                paths[self.place,key,a]=(list(Vector(ev['target'])+track[a]),list(Vector(ev['end'])+track[b]))
                for f in range(a+1,b):
                    # Linear offsets plus the same parabolic wrist path give
                    # one uninterrupted parabola through both palm surfaces.
                    track[f]=track[a].lerp(track[b],(f-a)/(b-a))
        return paths

    def apply(self,g,pivot,key,f,report):
        if key not in self.offsets:return
        offset=self.offsets[key][f]
        pivot.location=g.matrix_basis.to_3x3().inverted()@offset
        pivot.keyframe_insert('location',frame=f)
        report['centre']=list(g.location+offset)
        if f in self.gaps[key]:report['palm_gap_mm']=self.gaps[key][f]

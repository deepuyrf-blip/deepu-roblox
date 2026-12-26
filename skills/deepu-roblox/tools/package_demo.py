"""Package the silent study: Blender -b -P tools/package_demo.py -- SCENE --word-cuts."""
import argparse
import hashlib
from pathlib import Path
import bpy,sys

sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'template'))
from film import camera_view

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('scene',type=Path)
demo=parser.add_mutually_exclusive_group()
demo.add_argument('--motion-fx',action='store_true')
demo.add_argument('--word-cuts',action='store_true')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
src=args.scene.expanduser().resolve(strict=True)
motion=args.motion_fx
dest=root/'assets'/('Word-Shots-6.4.blend' if args.word_cuts else 'Motion-6.3.blend' if motion else 'Studio-6.3.blend')
assert src!=dest,'Use a source bake outside the distribution'
bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
scene=bpy.context.scene
assert scene['ast_look']=='natural'
if args.word_cuts:
    assert scene['ast_cut_mode']=='word' and scene['ast_lead']=='Deepu' and scene['ast_motion_events']==8
    assert (scene.frame_start,scene.frame_end,scene.render.fps)==(1,150,30)
    assert [m.frame for m in sorted(scene.timeline_markers,key=lambda m:m.frame) if m.camera]==[
        1,12,20,34,50,72,81,96,103,109,122,131,139]
    assert {o['word_id'] for o in scene.objects if o.type=='CAMERA'}==set(range(1,14))
    assert not bpy.data.sounds and not bpy.data.movieclips
    if scene.sequence_editor:
        assert not scene.sequence_editor.strips, 'The study may not contain video or audio strips'
        scene.sequence_editor_clear()
elif motion:
    assert scene.frame_end==150 and scene['ast_lead']=='Deepu' and scene['ast_motion_events']==9
else:assert scene.frame_end==144 and scene['ast_lead']=='Kabir'
assert not bpy.data.libraries and not bpy.data.texts
scene.name='AST Word Shots 6.4 | Deepu D' if args.word_cuts else 'AST Motion 6.3 | Deepu D' if motion else 'AST Studio 6.3 | Deepu D'
scene.render.filepath='//frames/'
camera_view(scene)
template=root/'template'
by_name={}
for p in template.rglob('*'):
    if p.is_file() and p.suffix.lower() in {'.png','.jpg','.jpeg','.exr','.webp','.hdr'}:
        by_name.setdefault(p.name,[]).append(p)
for im in bpy.data.images:
    if im.source!='FILE':continue
    assert im.packed_file and len(im.packed_files)==1,im.name
    # A study can be built in any directory. Match the bytes to an included
    # asset before rewriting the image and its separate packed-file reference.
    packed_sha=hashlib.sha256(im.packed_file.data).digest()
    candidates=[p for p in by_name.get(Path(im.filepath.replace('\\','/')).name,[])
                if hashlib.sha256(p.read_bytes()).digest()==packed_sha and
                not p.is_symlink() and p.resolve().is_relative_to(template)]
    assert candidates,('Unlisted image in demo',im.name)
    rel=min(p.relative_to(template).as_posix() for p in candidates)
    im.filepath_raw='//../template/'+rel
    for packed in im.packed_files:packed.filepath=im.filepath
# Appending a character leaves a weak back-reference on each local datablock.
# These are independent of linked libraries and of the texture paths above.
for block in bpy.data.user_map():
    ref=block.library_weak_reference
    if not ref:continue
    original=Path(bpy.path.abspath(ref.filepath)).resolve(strict=True)
    rig=template/'kits'/('npc' if original.name=='NPC-Parts.blend' else 'deepu')/original.name
    assert rig.is_file() and not rig.is_symlink() and rig.read_bytes()==original.read_bytes()
    ref.filepath='//../template/'+rig.relative_to(template).as_posix()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=False)
bpy.ops.wm.open_mainfile(filepath=str(dest),load_ui=True,use_scripts=False)
for im in bpy.data.images:
    if im.source!='FILE':continue
    match=Path(bpy.path.abspath(im.filepath)).resolve(strict=True)
    assert im.packed_file and match.is_relative_to(template) and im.packed_file.data==match.read_bytes()
    assert im.filepath.startswith('//../template/') and all(p.filepath==im.filepath for p in im.packed_files)
scene=bpy.context.scene
assert all(p.startswith('//../template/') and Path(bpy.path.abspath(p)).resolve(strict=True).is_relative_to(template)
           for p in set(bpy.utils.blend_paths(absolute=False,packed=False)))
if args.word_cuts:
    markers=sorted((m.frame,m.camera) for m in scene.timeline_markers if m.camera)
    assert len(markers)==13
    for i,(first,cam) in enumerate(markers,1):
        stop=markers[i][0] if i<len(markers) else 151
        assert cam['word_id']==i and cam['job']
        for f in range(first,stop):
            scene.frame_set(f)
            assert scene.camera==cam
    scene.frame_set(1)
assert all(a.spaces.active.region_3d.view_perspective=='CAMERA'
           for a in bpy.context.screen.areas if a.type=='VIEW_3D')
print('Verified the portable example, first camera, and local image paths:',dest)

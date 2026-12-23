"""Blender -b -P tools/package_demo.py -- /path/to/out/<revision>/scene.blend [--motion-fx]"""
from pathlib import Path
import bpy,sys

sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'template'))
from film import camera_view

src=Path(sys.argv[sys.argv.index('--')+1]).resolve(strict=True)
motion='--motion-fx' in sys.argv[sys.argv.index('--')+2:]
dest=root/'assets'/('Motion-6.3.blend' if motion else 'Studio-6.3.blend')
bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
scene=bpy.context.scene
assert scene['ast_look']=='natural'
if motion:
    assert scene.frame_end==150 and scene['ast_lead']=='Deepu' and scene['ast_motion_events']==9
else:assert scene.frame_end==144 and scene['ast_lead']=='Kabir'
assert not bpy.data.libraries and not bpy.data.texts
scene.name='AST Motion 6.3 | Deepu D' if motion else 'AST Studio 6.3 | Deepu D'
scene.render.filepath='//frames/'
camera_view(scene)
for im in bpy.data.images:
    if im.source!='FILE':continue
    assert im.packed_file and im.filepath.startswith('//../../'),im.name
    rel=im.filepath[len('//../../'):]
    assert (root/'template'/rel).is_file(),rel
    im.filepath_raw='//../template/'+rel
    for packed in im.packed_files:packed.filepath=im.filepath
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=False)
bpy.ops.wm.open_mainfile(filepath=str(dest),load_ui=True,use_scripts=False)
assert all(im.packed_file and Path(bpy.path.abspath(im.filepath)).is_file()
           for im in bpy.data.images if im.source=='FILE')
assert all(a.spaces.active.region_3d.view_perspective=='CAMERA'
           for a in bpy.context.screen.areas if a.type=='VIEW_3D')
print('Verified the portable example, first camera, and local image paths:',dest)

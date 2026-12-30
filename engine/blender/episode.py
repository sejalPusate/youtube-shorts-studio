"""The Folded Promise: render 21 seconds of animation. FFmpeg adds the end card."""
import json
from math import sin
from pathlib import Path
import os
import sys
import bpy
from mathutils import Vector

here = Path(__file__).resolve()
sys.path[:0] = [str(here.parent),str(here.parents[2])]
from motion import action, control, attach_note
from rain import aim
from studio.visemes import SHAPES, sample

base = Path(os.environ['SHORTS_DATA_DIR'])
out = Path(sys.argv[sys.argv.index('--')+1])
edit = json.loads((out/'edit.json').read_text(encoding='utf8'))
bpy.ops.wm.open_mainfile(filepath=str(base/'assets/environments/rain_stop.blend'))
scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1,210
scene.render.fps = 10
scene.render.resolution_x, scene.render.resolution_y = 270,480
scene.render.resolution_percentage = 100
scene.cycles.device = 'CPU'
scene.cycles.samples = 3
scene.render.use_persistent_data = True
frames = out/'frames'
frames.mkdir(exist_ok=True)
scene.render.filepath = str(frames/'f')
for obj in scene.objects:
    if obj.name.startswith('Rain curtain'):
        for curve in obj.animation_data.action.fcurves:
            curve.modifiers.new('CYCLES')


def append(path):
    with bpy.data.libraries.load(str(base/'assets'/path)) as (src,dst):
        dst.objects = src.objects
    for obj in dst.objects:
        scene.collection.objects.link(obj)
    return next(o for o in dst.objects if o.parent is None)


def ease(t, a, b):
    u = min(1,max(0,(t-a)/(b-a)))
    return u*u*(3-2*u)


def actor(member):
    name = member['id']
    root = append('characters/'+member['asset_id']+'.blend')
    left = name == 'mira'
    side = 1 if left else -1
    root.location.x = -.4*side
    blinks = [16,44,55,86,119,152,181] if left else [12,38,71,103,137,163,198]
    keys = control(root,'Mouth').data.shape_keys.key_blocks
    for frame in range(1,211):
        t = (frame-.5)/10
        turn = ease(t,2.2,4.9) if left else ease(t,.4,2.8)
        root.rotation_euler.z = side*(.08+.28*turn)
        root.keyframe_insert('rotation_euler',frame=frame)
        action(root,'idle',frame,.61*sin(1.87*t+side))
        action(root,'look_right' if left else 'look_left',frame,.76*turn+.07*sin(2*t))
        lower = ease(t,17.2,18.5) if left else ease(t,14,15.4)-ease(t,17.5,18.8)
        if left:
            nod = .61-.98*ease(t,3.7,5.9)+1.54*lower
            smile = .68*ease(t,12.6,15.7)-.52*lower
            worry = .7*(1-ease(t,3.5,5.8))
        else:
            nod = .24+.63*(ease(t,10,10.61)-ease(t,10.61,11.19))+.91*lower
            smile = .42*(1-ease(t,9.7,11))+.69*ease(t,13.2,14.4)
            worry = 0
            action(root,'present_note',frame,ease(t,15.8,18.3))
        action(root,'nod',frame,nod+.083*sin(3*t+side))
        for k,v in zip(SHAPES,sample(edit['lines'],name,t)):
            keys[k].value = v
            keys[k].keyframe_insert('value',frame=frame)
        for k,v in [('Smile',smile),('Worried',worry)]:
            keys[k].value = v
            keys[k].keyframe_insert('value',frame=frame)
        distance = min(abs(frame-f) for f in blinks)
        for s,label in [(-1,'L'),(1,'R')]:
            eye = control(root,'Blink.'+label)
            eye.scale.z = (.06,.82,1)[min(2,distance)]
            eye.keyframe_insert('scale',frame=frame)
            brow = control(root,'Brow.'+label)
            brow.rotation_euler.y = s*((.26 if left else .04)-.35*smile)+.06*sin(2*t)
            brow.keyframe_insert('rotation_euler',frame=frame)
    for fc in keys['AA'].id_data.animation_data.action.fcurves:
        for point in fc.keyframe_points:
            point.interpolation = 'LINEAR'
    return root


cast = {m['id']:actor(m) for m in edit['package']['cast']}
note = append('props/folded_note.blend')
attach_note(cast['tavi'],note,159,184)
# Carry the paper edge-on against the leg, then turn the seal towards Mira.
for frame,x,y,z in [(1,-.034,.047,-1.22),(159,-.034,.047,-1.22),(184,-.09,-.025,0)]:
    note.location.x, note.location.y = x,y
    note.rotation_euler.z = z
    note.keyframe_insert('location',frame=frame)
    note.keyframe_insert('rotation_euler',index=2,frame=frame)

for (start,name),end,lenses in zip(edit['cuts'],[50,100,150,191],
                                   [(37,43),(59,69),(60,69),(38,47)]):
    camera = bpy.data.objects[name]
    scene.timeline_markers.new(name,frame=start).camera = camera
    for f,lens in zip([start,end],lenses):
        camera.data.lens = lens
        camera.data.keyframe_insert('lens',frame=f)
scene.frame_set(200)
target = note.matrix_world.translation.copy()
bpy.ops.object.camera_add(location=target+Vector((-.31,-1.05,.09)))
insert = bpy.context.object
insert.name = 'Seal insert'
aim(insert,target)
insert.data.dof.use_dof = True
insert.data.dof.focus_distance = (target-insert.location).length
insert.data.dof.aperture_fstop = 5.6
for f,lens in [(192,77),(210,94)]:
    insert.data.lens = lens
    insert.data.keyframe_insert('lens',frame=f)
scene.timeline_markers.new('Seal',frame=192).camera = insert

for f in range(1,211):
    scene.frame_set(f)
    for name,root in cast.items():
        keys = control(root,'Mouth').data.shape_keys.key_blocks
        expected = sample(edit['lines'],name,(f-.5)/10)
        assert all(abs(keys[k].value-v)<1e-4 for k,v in zip(SHAPES,expected))
print('PASS 210 frames of cue checks')
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'episode.blend'))
# Render the insert first for framing review, then resume any missing frames.
for f in [200,*range(1,211)]:
    path = frames/f'f{f:04}.png'
    if path.exists() and path.stat().st_size:
        continue
    scene.frame_set(f)
    scene.render.filepath = str(frames/'pending.png')
    bpy.ops.render.render(write_still=True)
    (frames/'pending.png').replace(path)
    print('DONE',f,flush=True)


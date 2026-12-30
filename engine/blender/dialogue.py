"""Animate the two-person take. Mux the exact analyzed PCM track afterward."""
import json
from math import ceil, sin
import os
from pathlib import Path
import sys

import bpy

here = Path(__file__).resolve()
sys.path[:0] = [str(here.parent),str(here.parents[2])]
from motion import action, control
from studio.visemes import SHAPES, sample

base = Path(os.environ['SHORTS_DATA_DIR'])
out = Path(sys.argv[sys.argv.index('--')+1]).resolve()
data = json.loads((out/'timeline.json').read_text(encoding='utf8'))
lines = data['lines']
fps = 12
frames = ceil(data['seconds']*fps)
if [l['speaker'] for l in lines] != ['mira','tavi']:
    raise ValueError('This camera test expects Mira followed by Tavi')
bpy.ops.wm.open_mainfile(filepath=str(base/'assets/environments/rain_stop.blend'))
scene = bpy.context.scene
scene.frame_start, scene.frame_end, scene.render.fps = 1,frames,fps
scene.render.resolution_x, scene.render.resolution_y = 216,384
scene.cycles.samples = 3
scene.cycles.device = 'CPU'
scene.render.filepath = str(out/'frame_')
# Retime the existing three-second rain animation to cover the full test.
for obj in scene.objects:
    if obj.name.startswith('Rain curtain'):
        for curve in obj.animation_data.action.fcurves:
            for key in curve.keyframe_points:
                key.co.x = 1+(key.co.x-1)*frames/30
            curve.update()


def animate(name, side, blinks):
    path = base/'assets'/'characters'/(name+'_adult.blend')
    with bpy.data.libraries.load(str(path)) as (src,dst):
        dst.objects = src.objects
    for obj in dst.objects:
        scene.collection.objects.link(obj)
    root = next(o for o in dst.objects if o.parent is None)
    root.location.x = -.40*side
    root.rotation_euler.z = .36*side
    keys = control(root,'Mouth').data.shape_keys.key_blocks
    for frame in range(1,frames+1):
        t = (frame-.5)/fps
        weights = sample(lines,name,t)
        for shape,value in zip(SHAPES,weights):
            keys[shape].value = value
            keys[shape].keyframe_insert('value',frame=frame)
        action(root,'idle',frame,.7*sin(2*t+side))
        action(root,'look_right' if side==1 else 'look_left',frame,.74+.09*sin(t*2))
        nod = max(0,1-abs(t-(4.72 if side==1 else 2.68))/.42)
        action(root,'nod',frame,(-.36 if side==1 else .28)+.5*nod+.06*sin(5*t))
        distance = min(abs(frame-b) for b in blinks)
        for s,label in [(-1,'L'),(1,'R')]:
            eye = control(root,'Blink.'+label)
            eye.scale.z = (.06,.76,1)[min(2,distance)]
            eye.keyframe_insert('scale',frame=frame)
            brow = control(root,'Brow.'+label)
            brow.rotation_euler.y = s*(.23-.05*t if side==1 else -.06)+.055*sin(t*3+side)
            brow.keyframe_insert('rotation_euler',frame=frame)
    for curve in keys['AA'].id_data.animation_data.action.fcurves:
        for key in curve.keyframe_points:
            key.interpolation = 'LINEAR'
    return keys


actors = {'mira':animate('mira',1,[5,34,64]),'tavi':animate('tavi',-1,[19,39,68])}
for f,camera in [(1,'two_shot'),(9,'close_left'),(30,'two_shot'),(43,'close_right'),(67,'two_shot')]:
    if f > 1 and (frames != 72 or lines[0]['recognizer'] != 'pocketSphinx'):
        continue
    scene.timeline_markers.new(camera,frame=f).camera = bpy.data.objects[camera]
for f in range(1,frames+1):
    scene.frame_set(f)
    for name,keys in actors.items():
        expected = sample(lines,name,(f-.5)/fps)
        assert all(abs(keys[k].value-v)<.0001 for k,v in zip(SHAPES,expected))
        assert not keys['Smile'].value and not keys['Worried'].value
print(f'PASS {frames} frames, both mouth tracks')
if '--verify' not in sys.argv:
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'dialogue.blend'))
    bpy.ops.render.render(animation=True)

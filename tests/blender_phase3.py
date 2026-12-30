"""Run with Blender 4.5 --background --factory-startup --python-exit-code 1."""
import sys
from pathlib import Path
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio.registry import CHARACTERS, REGISTRY, SET, NOTE
from engine.blender.motion import action, expression, control

for name, path in CHARACTERS.items():
    bpy.ops.wm.open_mainfile(filepath=str(path))
    root = bpy.data.objects[name.split('_')[0].title()]
    keys = control(root, 'Mouth').data.shape_keys.key_blocks
    assert set(keys.keys()) == {'Basis', 'Smile', 'Worried', 'AA', 'EE', 'O'}
    for key in REGISTRY['action']:
        action(root, key, 1)
    for key in REGISTRY['expression']:
        expression(root, key, 2)
    for side in ('L', 'R'):
        blink = control(root, 'Blink.' + side)
        if name.endswith('_adult'):
            slide = control(root, 'Retract.' + side)
            expression(root, 'smile', 3, blink=True)
            bpy.context.scene.frame_set(3)
            assert slide.location.y > .10 and blink.scale.z < .1
        else:
            assert blink.animation_data.drivers
        assert control(root, 'Arm.' + side).parent == root
    print('PASS', name)

bpy.ops.wm.open_mainfile(filepath=str(SET))
assert {cam.name for cam in bpy.data.objects if cam.type == 'CAMERA'} == set(REGISTRY['camera'])
scene = bpy.context.scene
rain = bpy.data.objects['Rain curtain']
scene.frame_set(1)
start = rain.location.z
scene.frame_set(2)
assert rain.location.z < start
bpy.ops.wm.open_mainfile(filepath=str(NOTE))
assert bpy.data.objects['folded_note'].children
print('PASS rain, cameras and folded note')


bpy.ops.wm.open_mainfile(filepath=str(SET.parents[2]/'renders'/'phase3'/'rehearsal.blend'))
scene = bpy.context.scene
assert scene.render.engine == 'CYCLES' and scene.cycles.device == 'CPU'
assert (scene.frame_end - scene.frame_start + 1) / scene.render.fps == 3
for frame, camera in [(1, 'wide'), (9, 'close_left'), (15, 'close_right'), (22, 'two_shot')]:
    scene.frame_set(frame)
    assert scene.camera.name == camera
paper = bpy.data.objects['folded_note']
assert paper.parent.parent.name == 'Tavi'
start_z = paper.matrix_world.translation.z
scene.frame_set(30)
assert paper.matrix_world.translation.z > start_z + .15
print('PASS camera cuts and note lift')

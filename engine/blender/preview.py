"""Run via Blender --background --factory-startup --python engine/blender/preview.py."""
import os
from pathlib import Path
import sys
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from figurines import build, paint

data = Path(os.environ['SHORTS_DATA_DIR'])
out = data / 'renders' / 'phase2'
assets = data / 'assets' / 'characters'
assets.mkdir(parents=True, exist_ok=True)
out.mkdir(parents=True, exist_ok=True)


def pose(root, frame, turn=0, nod=0, blink=0, lift=.22, expression='Smile'):
    parts = {o.name: o for o in root.children_recursive}

    def part(name):
        return next(o for key,o in parts.items() if key == name or key.startswith(name+'.'))

    head = part('Head')
    head.rotation_euler = (nod,turn*.22,turn)
    head.keyframe_insert('rotation_euler', frame=frame)
    for side,label in [(-1,'L'),(1,'R')]:
        eye = part('Blink.'+label)
        eye.scale.z = 1-.94*blink
        eye.keyframe_insert('scale',frame=frame)
        brow = part('Brow.'+label)
        brow.rotation_euler.y = side*(.35 if expression=='Worried' else -.08)
        brow.keyframe_insert('rotation_euler',frame=frame)
        arm = part('Arm.'+label)
        if (side == -1) == root.name.startswith('Mira'):
            arm.rotation_euler = (.18*lift,-side*lift,0)
            arm.keyframe_insert('rotation_euler',frame=frame)
    for key in list(part('Mouth').data.shape_keys.key_blocks)[1:]:
        key.value = float(key.name == expression)
        key.keyframe_insert('value',frame=frame)


def animate(root, sign):
    # Silent articulation exercise. No phoneme timing inferred.
    for f,turn,nod,blink,lift,shape in [
        (1,0,0,0,.22,'Smile'), (4,.32,.03,0,.35,'Worried'),
        (6,.42,.10,1,.55,'Basis'), (8,.42,-.05,0,1.1,'O'),
        (11,.16,0,0,2.03,'AA'), (14,0,.06,0,1.48,'EE'),
        (17,0,0,0,2.08,'Smile'), (20,.12,.15,0,1.25,'Smile'),
        (24,0,0,0,.22,'Smile')]:
        pose(root, f, sign*turn, nod, blink if sign==1 else int(f==20), lift,
             shape if sign==1 else {4:'O',6:'AA',8:'EE',11:'Smile',14:'Worried'}.get(f,'Smile'))


def studio():
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.render.use_persistent_data = True
    scene.cycles.max_bounces = 2
    scene.cycles.use_denoising = True
    scene.render.resolution_percentage = 100
    scene.render.fps = 12
    scene.frame_start, scene.frame_end = 1,24
    scene.world = bpy.data.worlds.new('Sky')
    scene.world.color = (.37,.4,.5)
    bpy.ops.mesh.primitive_plane_add(size=200)
    paint(bpy.context.object,'508092')
    bpy.ops.object.camera_add(location=(0,-8,3.18))
    cam = scene.camera = bpy.context.object
    cam.rotation_euler = (Vector((0,0,1.17))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 4.25
    for loc,energy,size,color in [
            ((-3,-4,5),520,4,(1,.78,.61)), ((3,-2,3),230,3,(.61,.8,1)),
            ((0,2,4),640,3,(1,.63,.36))]:
        bpy.ops.object.light_add(type='AREA',location=loc)
        lamp = bpy.context.object
        lamp.rotation_euler = (Vector((0,0,1))-lamp.location).to_track_quat('-Z','Y').to_euler()
        lamp.data.energy, lamp.data.size, lamp.data.color = energy,size,color
    return scene


paths = []
for name in ['Mira','Tavi']:
    path = assets / (name.lower()+'.blend')
    if not path.exists() or '--rebuild' in sys.argv:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        build(name)
        bpy.ops.wm.save_as_mainfile(filepath=str(path))
    paths.append(path)

# Exercise actual saved files, preserving any local edits on subsequent previews.
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = studio()
for sign,path in zip((1,-1),paths):
    with bpy.data.libraries.load(str(path)) as (src,dst):
        dst.objects = src.objects
    for obj in dst.objects:
        scene.collection.objects.link(obj)
    root = next(o for o in dst.objects if not o.parent)
    root.location.x = -.815*sign
    animate(root,sign)

scene.frame_set(1)
scene.render.resolution_x, scene.render.resolution_y = 720,540
scene.cycles.samples = 8
scene.render.filepath = str(out/'portrait.png')
bpy.ops.render.render(write_still=True)
if '--motion' in sys.argv:
    scene.render.resolution_x, scene.render.resolution_y = 384,288
    scene.cycles.samples = 3
    scene.render.filepath = str(out/'pose_')
    bpy.ops.render.render(animation=True)

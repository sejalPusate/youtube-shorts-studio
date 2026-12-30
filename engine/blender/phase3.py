"""Blender background entry point for asset generation and silent review."""
import os
from pathlib import Path
import sys
import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from adult import mature
from figurines import paint

base = Path(os.environ['SHORTS_DATA_DIR'])
assets = base/'assets'
out = base/'renders'/'phase3'
out.mkdir(parents=True,exist_ok=True)


def append(path):
    with bpy.data.libraries.load(str(path)) as (src,dst):
        dst.objects = src.objects
    for obj in dst.objects:
        bpy.context.collection.objects.link(obj)
    return next(o for o in dst.objects if not o.parent)


def fresh(width,height,samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 2
    scene.cycles.use_denoising = True
    scene.render.resolution_x,scene.render.resolution_y = width,height
    scene.render.resolution_percentage = 100
    scene.world = bpy.data.worlds.new('Sky')
    scene.world.color = (.32,.37,.46)
    return scene


def comparison():
    scene = fresh(1000,510,8)
    bpy.ops.mesh.primitive_plane_add(size=200)
    paint(bpy.context.object,'5c7785')
    for name,x in zip(['mira','mira_adult','tavi_adult','tavi'],[-1.36,-.425,.425,1.36]):
        root = append(assets/'characters'/f'{name}.blend')
        if '_' not in name:
            root.scale = (.74,)*3
        root.location.x = x
        root.rotation_euler.z = -.13*x
        mouth = next(o for o in root.children_recursive if o.name.startswith('Mouth'))
        mouth.data.shape_keys.key_blocks['Smile'].value = .65
    bpy.ops.object.camera_add(location=(0,-8,2.14))
    cam = scene.camera = bpy.context.object
    cam.rotation_euler = (Vector((0,0,.96))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type,cam.data.ortho_scale = 'ORTHO',4.13
    for xyz,power,color in [((-3,-4,5),600,(1,.82,.68)),((3,-2,3),250,(.57,.8,1)),
                            ((0,2,4),700,(1,.62,.32))]:
        bpy.ops.object.light_add(type='AREA',location=xyz)
        lamp = bpy.context.object
        lamp.rotation_euler = (Vector((0,0,1))-lamp.location).to_track_quat('-Z','Y').to_euler()
        lamp.data.energy,lamp.data.size,lamp.data.color = power,4,color
    scene.render.filepath = str(out/'comparison.png')
    bpy.ops.render.render(write_still=True)


if '--actors' in sys.argv:
    for name in ('mira','tavi'):
        path = assets/'characters'/f'{name}_adult.blend'
        if not path.exists() or '--replace-adults' in sys.argv:
            fresh(270,480,4)
            mature(append(path.with_name(name+'.blend')))
            bpy.ops.wm.save_as_mainfile(filepath=str(path))
    comparison()

if '--scene' in sys.argv:
    from rain import shelter, cameras, note
    from motion import perform, attach_note
    sets = assets/'environments'
    props = assets/'props'
    for directory in [sets,props]:
        directory.mkdir(parents=True,exist_ok=True)
    prop_path = props/'folded_note.blend'
    set_path = sets/'rain_stop.blend'
    if not prop_path.exists():
        fresh(270,480,4)
        note()
        bpy.ops.wm.save_as_mainfile(filepath=str(prop_path))
    if not set_path.exists():
        scene = fresh(270,480,5)
        scene.render.fps = 10
        scene.frame_start,scene.frame_end = 1,30
        scene.cycles.sample_clamp_indirect = 2
        scene.render.use_persistent_data = True
        shelter(scene)
        cameras(scene)
        bpy.ops.wm.save_as_mainfile(filepath=str(set_path))
    else:
        bpy.ops.wm.open_mainfile(filepath=str(set_path))
        scene = bpy.context.scene
    cams = {obj.name: obj for obj in scene.objects if obj.type == 'CAMERA'}
    for name in ('mira','tavi'):
        actor = append(assets/'characters'/f'{name}_adult.blend')
        perform(actor,name=='mira')
    paper = append(prop_path)
    attach_note(actor,paper,20,28)
    for frame,name in [(1,'wide'),(9,'close_left'),(15,'close_right'),(22,'two_shot')]:
        scene.timeline_markers.new(name,frame=frame).camera = cams[name]
    scene.render.filepath = str(out/'shot_')
    if '--verify' in sys.argv:
        assert len(scene.timeline_markers) == 4 and paper.parent.parent == actor
        print('PASS rehearsal assembly')
    else:
        bpy.ops.wm.save_as_mainfile(filepath=str(out/'rehearsal.blend'))
    if '--check' in sys.argv:
        for frame in (1,12,17,30):
            scene.frame_set(frame)
            scene.render.filepath = str(out/f'check{frame}.png')
            bpy.ops.render.render(write_still=True)
    elif '--verify' not in sys.argv:
        bpy.ops.render.render(animation=True)

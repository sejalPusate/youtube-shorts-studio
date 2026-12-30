"""A covered shelter, wet street and cameras. No external textures."""
from random import Random
from math import sin
import bpy
from mathutils import Vector
from figurines import paint, ball, joint


def box(name, loc, dims, color, bevel=.012, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.object
    obj.name, obj.parent, obj.location = name,parent,loc
    for v in obj.data.vertices:
        for k,d in enumerate(dims):
            v.co[k] *= d
    paint(obj,color)
    for face in obj.data.polygons:
        face.use_smooth = False
    if bevel:
        mod = obj.modifiers.new('Soft edges','BEVEL')
        mod.width,mod.segments = bevel,2
        obj.modifiers.new('Normals','WEIGHTED_NORMAL')
    return obj


def glow(obj, color, strength):
    mat = obj.data.materials[0]
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Emission Color'].default_value = (*color,1)
    bsdf.inputs['Emission Strength'].default_value = strength
    obj.visible_diffuse = False
    return obj


def aim(obj,target):
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()


def light(loc,target,power,color,size):
    bpy.ops.object.light_add(type='AREA',location=loc)
    obj = bpy.context.object
    obj.data.color,obj.data.energy,obj.data.size = color,power,size
    aim(obj,target)


def note():
    root = joint(None,'folded_note',(0,0,0))
    box('Ivory paper',(0,0,0),(.165,.009,.109),'ffe7be',.003,root)
    for s in (-1,1):
        box('Fold',(s*.04,-.005,.024),(.098,.002,.003),'ab754a',0,root).rotation_euler.y = -s*.61
    ball(root,'Wax seal',(0,-.009,-.005),(.016,.005,.016),'a32636')
    return root


def rainfall(rng):
    # One mesh per layer, outside the shelter. Repeat the vertical pattern every 3 m.
    for layer in range(2):
        verts,faces = [],[]
        for i in range(400):
            x = rng.uniform(-3,3)
            y = rng.uniform(1.12,3.4) if layer else rng.uniform(-2.75,-1.02)
            z,h = rng.uniform(0,3),rng.uniform(.035,.136)
            for offset in range(0,21,3):
                k = len(verts)
                verts.extend([(x-.0016,y,z+offset),(x+.0016,y,z+offset),
                              (x+.009,y,z+h+offset)])
                faces.append((k,k+1,k+2))
        mesh = bpy.data.meshes.new('Rain')
        mesh.from_pydata(verts,[],faces)
        obj = bpy.data.objects.new('Rain curtain',mesh)
        bpy.context.collection.objects.link(obj)
        paint(obj,'8eaabb')
        glow(obj,(.31,.52,.72),.85)
        obj.visible_shadow = False
        obj.location.z = 0
        obj.keyframe_insert('location',frame=1)
        obj.location.z = -15
        obj.keyframe_insert('location',frame=31)
        for fc in obj.animation_data.action.fcurves:
            for key in fc.keyframe_points:
                key.interpolation = 'LINEAR'


def shelter(scene):
    rng = Random(71)
    scene.world.color = (.012,.028,.064)
    dark = '12303a'
    floor = box('Wet asphalt',(0,0,-.07),(40,35,.12),'314758')
    floor.active_material.roughness = .26
    for i in range(23):
        water = ball(None,'Puddle',(rng.uniform(-2.6,2.6),rng.uniform(-3.8,-.38),-.011),
                     (rng.uniform(.21,.77),rng.uniform(.065,.32),.009),'496980')
        water.active_material.roughness = .065
        water.active_material.metallic = .64
        for v in water.data.vertices:
            v.co.y *= 1 + .18*sin(8*v.co.x+i)
    for i in range(-7,8):
        x = i*1.22
        box('Apartments',(x,6,1.85),(1.21,.7,4.8),'172b43')
        for j in range(6):
            for dx in [-.3,.3]:
                if rng.random()<.45:
                    warm = rng.random()<.43
                    glow(box('Window',(x+dx,5.62,.36+j*.694),(.155,.025,.242),
                             'e6af62' if warm else '4477ac'),
                         (1,.44,.105) if warm else (.065,.22,.51),rng.uniform(.15,.69))
    for i in range(34):
        x = rng.uniform(-6,6)
        radius = rng.uniform(.023,.065)
        glow(ball(None,'Distant traffic',(x,4,rng.uniform(.33,.96)),(radius,)*3,'ff8734'),
             (1,.21,.04),2)
    for s in [-1,1]:
        box('Pillar',(1.39*s,.73,1.21),(.116,.13,2.46),dark)
        box('Base',(1.39*s,.73,.14),(.19,.2,.28),'244959')
        box('Support',(s*.81,.572,.235),(.085,.33,.47),dark)
    for i in range(4):
        box('Teak seat',(0,.414+i*.098,.46),(2.45,.092,.064),'974c2b')
        box('Teak back',(0,.767,.618+i*.102),(2.45,.056,.084),'b46937')
    box('Canopy',(0,0,2.47),(3.21,1.93,.146),dark,.042)
    box('Fascia',(0,-.966,2.453),(3.13,.018,.025),'cf8641')
    glow(box('Warm strip',(0,.38,2.37),(2.32,.085,.048),'ffeba9'),(1,.48,.15),6)
    # Bus pictogram, no fonts or imported signs.
    box('Stop marker',(-1.39,.63,1.91),(.41,.064,.49),'15618a',.03)
    box('Bus',(-1.39,.59,1.93),(.262,.021,.274),'fff3cd',.016)
    box('Windshield',(-1.39,.576,1.965),(.215,.012,.118),dark)
    for x in (-1.47,-1.31):
        ball(None,'Tyre',(x,.59,1.788),(.028,.016,.044),dark)
        ball(None,'Headlamp',(x,.569,1.849),(.02,.01,.02),'e79532')
    light((-.69,-.68,2.32),(0,0,1.27),74,(1,.52,.245),1.18)
    light((.84,.56,2.25),(0,0,1.42),88,(1,.49,.19),.9)
    light((1.8,-2.5,2.17),(0,0,1.13),88,(.34,.59,1),2.8)
    light((-2,2,3),(0,0,1),176,(.21,.54,1),2.1)
    rainfall(rng)


CAMERAS = {
    'wide': ((-.48,-6,1.68),(0,0,1.26),39,1.4),
    'two_shot': ((0,-3.2,1.59),(0,0,1.32),42,1.3),
    'close_left': ((.48,-1.65,1.64),(-.385,0,1.56),66,1.65),
    'close_right': ((-.48,-1.65,1.66),(.385,0,1.64),66,1.65),
}


def cameras(scene):
    cams = {}
    for name,(loc,target,lens,stop) in CAMERAS.items():
        bpy.ops.object.camera_add(location=loc)
        cam = cams[name] = bpy.context.object
        cam.name,cam.data.lens = name,lens
        aim(cam,target)
        cam.data.dof.use_dof = True
        cam.data.dof.aperture_fstop = stop
        cam.data.dof.focus_distance = (Vector(target)-cam.location).length-.09
    scene.camera = cams['wide']
    return cams

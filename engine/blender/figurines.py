"""Original miniature actors. Blender 4.5, Z up, facing -Y."""
from math import sin, cos, pi
import bpy

INK = '211826'
WHITE = 'fff6e6'
GOLD = 'ffba32'
TEAL = '087877'
RED = 'c63843'


def paint(obj, color):
    mat = bpy.data.materials.get(color)
    if not mat:
        mat = bpy.data.materials.new(color)
        rgb = [(v / 255) ** 2.2 for v in bytes.fromhex(color)]
        mat.diffuse_color = (*rgb, 1)
        mat.roughness = .53
    obj.data.materials.append(mat)
    for face in obj.data.polygons:
        face.use_smooth = True


def joint(parent, name, loc):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.location = loc
    obj.empty_display_size = .09
    return obj


def ball(parent, name, loc, size, color, tilt=0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14)
    obj = bpy.context.object
    obj.name, obj.parent, obj.location, obj.scale = name, parent, loc, size
    obj.rotation_euler.y = tilt
    paint(obj, color)
    return obj


def mouth(head):
    # Curved strip following the muzzle, with a shared topology.
    def points(width, height, arc):
        for i in range(17):
            u = i/8 - 1
            x = width*u
            for sign in (-1,1):
                z = -.16 + arc*u*u + sign*height*(1.01-u*u)**.5
                yield (x, -.48 + x*x + .93*(z*z-.0256), z)

    mesh = bpy.data.meshes.new('Lip surface')
    mesh.from_pydata(list(points(.082,.012,0)), [],
                     [(i,i+2,i+3,i+1) for i in range(0,32,2)])
    obj = bpy.data.objects.new('Mouth', mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent = head
    paint(obj, '471d2b')
    obj.shape_key_add(name='Basis')
    for name, args in dict(Smile=(.115,.018,.048), Worried=(.09,.013,-.03),
                           AA=(.086,.066,0), O=(.046,.059,0), EE=(.125,.03,.022)).items():
        key = obj.shape_key_add(name=name, from_mix=False)
        for v, co in zip(key.data, points(*args)):
            v.co = co


def build(name):
    mira = name == 'Mira'
    skin, hair, coat = ('eaa071','462036', GOLD) if mira else ('bd714b',INK,TEAL)
    root = joint(None, name, (0,0,0))
    head = joint(root, 'Head', (0,0,1.25))
    face = joint(head, 'Face', (0,0,.45))
    ball(face,'Cheeks',(0,0,0),(.56,.49,.51),skin)
    ball(face,'Nose',(0,-.488,-.066),(.045,.04,.036),skin)
    mouth(face)
    root['Controls'] = 'Rotate Head and Arm.L/R, scale Blink.L/R Z, rotate Brow.L/R Y. Mouth shape keys AA, EE, O, Smile, Worried.'
    for side, label in [(-1,'L'),(1,'R')]:
        x = side*.203
        ball(face,'Ear',(side*.543,0,-.044),(.09,.08,.108),skin)
        if mira:
            ball(face,'Stud',(side*.569,-.059,-.114),(.039,)*3,GOLD)
        ball(face,'Blush',(side*.31,-.399,-.095),(.079,.021,.032),
             'ed7966' if mira else 'b4573c').rotation_euler.z = side*.52
        eye = joint(face,'Blink.'+label,(x,-.455,.025))
        eye.rotation_euler.z = side*.31
        # A dark lash emerges as the eye retracts into the face.
        lid = ball(face,'Lid.'+label,(x,-.466,.025),(.098,.016,.013),INK)
        lid.rotation_euler.z = side*.31
        driver = eye.driver_add('location',1).driver
        control = driver.variables.new()
        control.name = 'opening'
        control.targets[0].id = eye
        control.targets[0].data_path = 'scale[2]'
        driver.expression = '-0.455 + 0.16 * (1 - opening) ** 3'
        ball(eye,'Sclera',(0,0,0),(.108,.049,.13),WHITE)
        ball(eye,'Iris',(-side*.012,-.031,0),(.084,.04,.111),'563025')
        ball(eye,'Pupil',(-side*.012,-.053,.012),(.071,.031,.093),INK)
        ball(eye,'Glint',(-.033,-.081,.054),(.025,.012,.025),'ffffff')
        ball(eye,'Spark',(.022,-.083,-.022),(.011,.007,.011),WHITE)
        brow = ball(face,'Brow.'+label,(x,-.423,.199),(.09,.022,.022 if mira else .03),hair)
        brow.rotation_euler.z = side*.34
        ball(root,'Trouser',(side*.143,0,.38),(.121,.136,.28),'29304a')
        ball(root,'Sole',(side*.151,-.057,.066),(.146,.202,.065),WHITE)
        ball(root,'Boot',(side*.151,-.057,.145),(.147,.20,.111),TEAL if mira else 'ae5431')
        arm = joint(root,'Arm.'+label,(side*.282,0,1.048))
        arm.rotation_euler.y = -side*.22
        ball(arm,'Sleeve',(0,0,-.166),(.109,.125,.273),coat)
        ball(arm,'Cuff',(0,0,-.354),(.108,.122,.065),RED if mira else WHITE)
        ball(arm,'Mitten',(0,0,-.45),(.093,.101,.122),skin)
        ball(arm,'Thumb',(-side*.06,-.065,-.427),(.05,.05,.07),skin)

    ball(root,'Jacket',(0,0,.825),(.345,.267,.415),coat)
    ball(root,'Collar',(0,0,1.18),(.292,.255,.129),RED if mira else WHITE)
    if mira:
        ball(root,'Scarf tail',(-.16,-.236,1.015),(.078,.05,.223),RED,.28)
        for z,y in [(.99,-.245),(.84,-.265),(.69,-.251)]:
            ball(root,'Snap',(.026,y,z),(.033,)*3,'78362d')
        ball(face,'Bob',(0,.149,.025),(.607,.49,.548),hair)
        for side in (-1,1):
            ball(face,'Side curl',(side*.488,-.147,.12),(.101,.164,.29),hair,-side*.18)
        ball(face,'Crown',(0,.01,.28),(.531,.406,.276),hair)
        ball(face,'Sweep',(-.172,-.32,.345),(.364,.158,.151),hair,-.35)
        ball(face,'Part',(.297,-.277,.326),(.251,.152,.13),hair,.54)
        ball(face,'Ribbon',(-.232,0,.515),(.187,.2,.084),RED)
        ball(face,'Top knot',(-.253,.023,.648),(.23,.219,.19),hair)
        for i in range(2):
            ball(face,'Barrette',(.39+i*.042,-.39,.264-i*.042),(.069,.023,.016),GOLD,-.65)
    else:
        ball(root,'Stripe',(0,0,.873),(.353,.275,.102),WHITE)
        ball(root,'Stripe',(0,0,.773),(.351,.274,.064),GOLD)
        ball(face,'Hair cap',(0,.117,.224),(.577,.463,.367),hair)
        for i in range(9):
            a = (i-4)*.36
            ball(face,'Curl',(.468*sin(a),-.298*cos(a),.282+.123*cos(a)+.045*sin(i*4)),
                 (.145,.156,.149+.026*cos(i)),hair)
        for i in range(5):
            ball(face,'Quiff',((i-2)*.162,-.105,.53-.026*(i-2)**2),(.178,.185,.16),hair)
    return root

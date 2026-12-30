"""Derive independently editable adult editions from the loaded Phase 2 rigs."""
from math import cos, sin, tau
import bpy
from figurines import ball, paint, joint


def loft(parent, name, loc, color, rings):
    """Smooth garment from elliptical cross sections, bottom to top."""
    n = 24
    verts = [(rx*cos(i*tau/n), ry*sin(i*tau/n), z)
             for z,rx,ry in rings for i in range(n)]
    faces = [(j+i,j+(i+1)%n,j+n+(i+1)%n,j+n+i)
             for j in range(0,len(verts)-n,n) for i in range(n)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces+[tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))])
    obj = bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent, obj.location = parent,loc
    paint(obj,color)
    bevel = obj.modifiers.new('Hem','BEVEL')
    bevel.width, bevel.segments = .009,2
    return obj


def strand(parent, name, color, width, points):
    curve = bpy.data.curves.new(name,'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth,curve.bevel_resolution = width,2
    curve.resolution_u = 6
    spline = curve.splines.new('BEZIER')
    spline.bezier_points.add(len(points)-1)
    for p,coords in zip(spline.bezier_points,points):
        p.co, p.radius = coords[:3],coords[3]
        p.handle_left_type = p.handle_right_type = 'AUTO'
    obj = bpy.data.objects.new(name,curve)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    curve.materials.append(bpy.data.materials[color])
    return obj


def style(face,mira):
    dark,light = ('351c25','592c2a') if mira else ('181521','302331')
    ball(face,'Nape',(0,.16,.045),(.58,.405,.53),dark)
    ball(face,'Crown',(0,.016,.285),(.543,.448,.286),dark)
    ball(face,'Part',(.32,-.27,.315),(.232,.137,.128),light,.54)
    if mira:
        ball(face,'Low twist',(.08,.455,-.198),(.344,.25,.26),dark)
    for s in (-1,1):
        ball(face,'Temple',(s*.488,-.117,.143),(.093,.19,.224),dark,-s*.22)
        if mira:
            strand(face,'Loose tendril',light,.037,[
                (s*.37,-.31,.36,1),(s*.48,-.293,.074,.94),
                (s*.44,-.278,-.164,.64),(s*.465,-.15,-.41,.02)])
    for i in range(8):
        t = i/7
        strand(face,'Swept locks',light if i in (1,5) else dark,.073,[
            (.26,-.332+t*.21,.387+.098*t,.55),(.04,-.414+t*.26,.35+.2*t+(.08 if not mira else 0),1),
            (-.34,-.366+t*.23,.248+.206*t,1.1),(-.529,-.165+.15*t,.09+.218*t,.7),
            (-.52,.17,-.16+.19*t,.04)])


def mature(root):
    mira = root.name == 'Mira'
    skin,coat,trim = ('eaa071','a95632','e58c51') if mira else ('bd714b','193747','315664')
    get = bpy.data.objects.get
    head,face = get('Head'),get('Face')
    # Retain the original driven eyes and the complete mouth topology.
    discard = {'Jacket','Collar','Snap','Stripe','Scarf tail','Sleeve','Cuff','Trouser',
               'Boot','Sole','Blush','Bob','Side curl','Crown','Sweep','Part','Ribbon',
               'Top knot','Barrette','Hair cap','Curl','Quiff'}
    for o in list(root.children_recursive):
        if o.name.split('.')[0] in discard:
            bpy.data.objects.remove(o,do_unlink=True)
    head.location.z = 1.452
    face.location.z = .153
    face.scale = (.277,.30,.343)
    get('Nose').scale = (.05,.053,.048)
    ball(face,'Bridge',(0,-.474,-.008),(.034,.029,.095),skin)
    for v in get('Cheeks').data.vertices:
        v.co.x *= 1+.18*min(0,v.co.z)
    style(face,mira)
    for s,label in [(-1,'L'),(1,'R')]:
        eye = get('Blink.'+label)
        for child in eye.children:
            child.scale.x *= .82
            child.scale.z *= .53
            child.location.z *= .54
        # Keep Blink.Z as the public control. Drive a child, never the same transform.
        eye.driver_remove('location',1)
        eye.location.y = -.455
        children = list(eye.children)
        slide = joint(eye,'Retract.'+label,(0,0,0))
        for child in children:
            child.parent = slide
        yaw = eye.rotation_euler.z
        for axis,factor in enumerate((sin(yaw),cos(yaw))):
            driver = slide.driver_add('location',axis).driver
            var = driver.variables.new()
            var.name = 'opening'
            var.targets[0].id = eye
            var.targets[0].data_path = 'scale[2]'
            driver.expression = f'{.16*factor} * (1 - opening) ** 3'
        get('Lid.'+label).scale.x = .078
        brow = get('Brow.'+label)
        brow.location.y,brow.location.z = -.449,.144
        brow.scale.z *= .72
        arm = get('Arm.'+label)
        arm.location = (s*.197,0,1.336)
        arm.rotation_euler.y = -s*.105
        loft(arm,'Sleeve',(0,0,0),coat,[(-.49,.055,.06),(-.27,.062,.066),
            (-.04,.073,.088),(.023,.065,.072),(.061,.034,.041)])
        loft(arm,'Cuff',(0,0,0),trim,[(-.49,.056,.061),(-.456,.057,.062)])
        for o in arm.children:
            if o.name.startswith('Mitten'):
                o.location.z, o.scale = -.533,(.045,.038,.079)
            if o.name.startswith('Thumb'):
                o.location,o.scale = (-s*.033,-.024,-.52),(.02,.019,.042)
        x = s*.104
        loft(root,'Wool trousers',(x,0,0),'272334' if mira else '253045',
             [(.12,.064,.074),(.44,.077,.082),(.76,.099,.099),(.87,.103,.105)])
        leather = '42222a' if mira else '48292a'
        loft(root,'Chelsea',(x,0,0),leather,[(.04,.073,.082),(.21,.071,.079)])
        ball(root,'Toe',(x,-.043,.066),(.08,.149,.064),leather)
        ball(root,'Sole',(x,-.044,.025),(.081,.151,.027),'171523')
    loft(root,'Neck',(0,0,0),skin,[(1.305,.077,.077),(1.53,.069,.075)])
    hem = .61 if mira else .786
    loft(root,'Overcoat',(0,0,0),coat,[(hem,.232,.15),(.89,.21,.14),
         (1.05,.162 if mira else .195,.117),(1.246,.199,.14),
         (1.342,.212,.123),(1.38,.157,.098),(1.393,.092,.092)])
    scarf = '762238' if mira else 'd5bb96'
    ball(root,'Knit',(0,-.106,1.287),(.092,.046,.134),scarf)
    loft(root,'Roll neck',(0,0,0),scarf,[(1.353,.119,.117),(1.432,.11,.115)])
    for s in (-1,1):
        ball(root,'Lapel',(.075*s,-.136,1.243),(.039,.019,.162),trim,.45*s)
        ball(root,'Pocket',(.142*s,-.107,.904),(.016,.012,.068),trim,.57*s)
    for z in (1.066,.957,.848):
        ball(root,'Brass button',(.011,-.147,z),(.015,.01,.015),'da9b50')
    if mira:
        loft(root,'Belt',(0,0,0),'653433',[(1.006,.18,.128),(1.052,.169,.124)])
        ball(root,'Clasp',(0,-.13,1.03),(.031,.009,.023),'da9b50')
    else:
        root.scale = (1.09,1.05,1.066)
    return root

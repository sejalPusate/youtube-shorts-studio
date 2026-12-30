"""Absolute poses on either generation of the rigid figurine hierarchy."""
from math import sin


def control(root,name):
    return next(o for o in root.children_recursive if o.name == name or o.name.startswith(name+'.'))


def expression(root, name, frame, strength=1, blink=False):
    worried,smile,curious = {
        'worried': (1,0,0), 'smile': (0,1,0), 'curious': (0,0,1), 'neutral': (0,0,0)
    }[name]
    keys = control(root,'Mouth').data.shape_keys.key_blocks
    for shape,weight in [('Worried',worried),('Smile',smile),('O',curious*.28)]:
        keys[shape].value = weight*strength
        keys[shape].keyframe_insert('value',frame=frame)
    for s,label in [(-1,'L'),(1,'R')]:
        eye = control(root,'Blink.'+label)
        eye.scale.z = .06 if blink else 1
        eye.keyframe_insert('scale',frame=frame)
        brow = control(root,'Brow.'+label)
        brow.rotation_euler.y = strength*(s*(.35*worried-.12*smile)+.2*curious)
        brow.keyframe_insert('rotation_euler',frame=frame)


def action(root, name, frame, amount=1):
    head = control(root,'Head')
    if name == 'idle':
        head.rotation_euler.y = amount*.045
    elif name == 'nod':
        head.rotation_euler.x = amount*.245
    elif name == 'look_up':
        head.rotation_euler.x = -amount*.16
    elif name in ('look_left','look_right'):
        head.rotation_euler.z = (-1 if name=='look_left' else 1)*amount*.58
    elif name in ('gesture','wave','present_note'):
        arm = control(root,'Arm.L')
        x,y = {'gesture':(-.65,.42),'wave':(-.28,1.92),'present_note':(-1.13,-.08)}[name]
        arm.rotation_euler = (x*amount,.11+y*amount,0)
        arm.keyframe_insert('rotation_euler',frame=frame)
        return
    else:
        raise ValueError(name)
    head.keyframe_insert('rotation_euler',frame=frame)


def perform(root, left):
    root.location.x = -.40 if left else .40
    root.rotation_euler.z = .36 if left else -.36
    for f in range(1,31):
        action(root,'idle',f,sin(f*.2+left))
        action(root,'look_right' if left else 'look_left',f,min(.93,f/11))
        if left:
            action(root,'look_up',f,min(1,(f-6)/5) if f<17 else max(-1,1-(f-17)/5))
            expression(root,'worried' if f<12 else 'smile',f,min(.86,abs(12-f)/6),f==9)
        else:
            action(root,'nod',f,.31+.67*max(0,1-abs(f-18)/4))
            action(root,'present_note',f,min(1,max(0,(f-20)/8)))
            expression(root,'smile',f,min(.78,f/23),f==6)


def attach_note(root, paper, start, end):
    """Bind the fold to the presenting hand, keeping the seal facing forward."""
    paper.parent = control(root,'Arm.L')
    paper.location = (-.09,-.025,-.58)
    paper.rotation_euler = (.08,-.15,0)
    for frame,x in [(1,.08),(start,.08),(end,1.15)]:
        paper.rotation_euler.x = x
        paper.keyframe_insert('rotation_euler',frame=frame)


"""Palette-swapped portrait parts and independently posed clothing and gestures."""
from math import sin
from functools import lru_cache

from .actors import coat, ease, hand, scarf
from .art import Pen
from .portrait import portrait


@lru_cache(maxsize=512)
def tone(color, factor):
    return ''.join(f'{min(255,int(channel*factor)):02x}' for channel in bytes.fromhex(color))


class Palette(Pen):
    def __init__(self, pen, palette):
        super().__init__(pen.img, pen.m)
        self.palette = palette

    def at(self,*args,**kwargs):
        return Palette(super().at(*args,**kwargs),self.palette)

    def path(self,color,path,stroke=0):
        if isinstance(color,tuple):
            color = tuple(self.palette.get(c,c) for c in color)
        else:
            color = self.palette.get(color,color)
        super().path(color,path,stroke)


def colors(identity, outfit):
    skin,hair = identity['skin'], identity['hair_color']
    fabric,accent = outfit['fabric'],outfit['accent']
    result = {'97513a':identity['eyes'],'ffcf66':'ffcf66'}
    for c in ('ffc78a','ec9c67','fdbe83'):
        result[c] = tone(skin,1.16)
    for c in ('dd7762','bc624a','d37656','b46246','b9523e'):
        result[c] = tone(skin,.91)
    for c in ('a44439','8b3c34','b25442','8f4134','c86c53','aa523e','bc5943'):
        result[c] = tone(skin,.68)
    for c in ('27182a','121a29','20172c','211928','362032'):
        result[c] = hair
    for c in ('603041','293145','643046','472035','303345'):
        result[c] = tone(hair,1.46)
    for c in ('c75d37','9e402f','225766'):
        result[c] = fabric
    for c in ('572839','102034','7c3432','102337'):
        result[c] = tone(fabric,.52)
    for c in ('f09b54','357989','f3a559'):
        result[c] = accent
    return result


def hairstyle(p, style, wind):
    hair = style['hair_color']
    dark,shine = tone(hair,.73),tone(hair,1.55)
    if style['hair']=='bob':
        p.path(hair,'-40 18 Q-43 -31 5 -51 Q32 -25 48 -28 C61 -88 -13 -120 -55 -69 Q-84 -20 -40 18')
        p.path(shine,'-57 -32 Q-44 -98 15 -81 Q-24 -79 -57 -32')
        p.path(dark,'-42 -2 Q-30 -39 5 -51 Q-20 -29 -42 -2')
        p.path('ffb866','-62 -33 Q-42 -103 13 -90 Q-46 -96 -62 -33')
        p.at(-41,-24,wind).path(hair,'3 -11 Q-12 21 7 60 Q2 52 -8 36 Q-18 1 3 -11')
        p.path('e8bf71','-60 -20 L-47 -36',2)
    elif style['hair'] in ('curls','crop'):
        p.path(hair,'-47 1 L-54 -43 Q-29 -96 32 -66 L48 -47 Q10 -61 -32 -39 L-35 6')
        if style['hair']=='curls':
            for i in range(9):
                x = -53+i*12
                y = -40-31*sin(.38*i)+4*sin(i*4)
                p.oval(dark,x,y,15,17)
                p.oval(hair,x-2,y-5,14,14)
                p.oval(shine,x-5,y-12,7,3)
        else:
            p.path(shine,'-49 -49 Q-22 -93 25 -68 Q-17 -79 -49 -49')
    if 'glasses' in style['accessories']:
        for x,r in [(-11,16),(34,13)]:
            p.path('312535',[(x+r*sin(i*.157),-1+13*sin(i*.157+1.57)) for i in range(42)],1.6)
            p.path('f8d6a4',[(x-10,-10),(x-3,-13)],1)
        p.path('312535','5 -4 Q12 -8 21 -4',1.7)
        p.path('312535','-27 -6 L-42 -1',1.7)
    if 'freckles' in style['accessories']:
        for x,y in [(-21,12),(-14,14),(-10,11),(-24,10),(34,11),(38,12)]:
            p.oval('9d5242',x,y,.85,.8)
    if style['age']>=45:
        wrinkle = tone(style['skin'],.73)
        p.path(wrinkle,'-27 5 Q-21 12 -9 10',.85)
        p.path(wrinkle,'-7 -25 Q10 -22 22 -25',.8)
        if style['age']>=60:
            p.path(wrinkle,'2 24 Q-4 29 -3 37',.85)
            p.path('ecd5bf','-44 -22 L-38 0',2.3)


def wardrobe(p, outfit):
    fabric, accent = outfit['fabric'],outfit['accent']
    if outfit['style']=='coat':
        p.path(tone(fabric,.52),'-127 296 L132 296 L144 510 L-142 510')
        coat(p,True)
    else:
        p.path((fabric,tone(fabric,.54)),'-25 58 L-93 90 Q-112 102 -115 160 L-140 480 L125 480 L101 121 Q99 81 23 62')
        p.path(tone(fabric,.58),'-87 101 Q-70 156 -67 284 L-85 169')
        p.path(tone(fabric,1.5),'-114 145 Q-106 91 -76 85 L-104 108')
        if outfit['style']=='uniform':
            for sign in (-1,1):
                lapel = p.at(0,0,0,sign,1)
                lapel.path(tone(fabric,1.53),'30 58 L72 95 L50 109 L67 115 L0 174')
                lapel.path(accent,'0 174 L67 115',1.3)
                for y in (184,213,242):
                    lapel.oval(accent,18,y,4,4)
                lapel.path(accent,'59 79 L96 95',5)
        else:
            for y in range(130,230,10):
                p.path(accent if y in (150,170) else tone(fabric,1.24),
                       [(-96,y),(0,y+12),(98,y)],3 if y==150 else 1.1)
    if outfit['scarf']:
        scarf(p,0)
    else:
        p.path((accent,tone(accent,.66)),'-37 56 Q-12 79 25 62 L30 83 Q-3 106 -36 81')


def animate(p, identity, pose, t, weights):
    outfit = identity['outfits'][pose['outfit']]
    p = Palette(p,colors(identity,outfit))
    move = pose['action']
    smile,brows = {'smile':(.88,-.13),'worried':(-.63,.93),'sad':(-.9,.65),
                   'neutral':(.02,.08),'surprised':(.05,1.),'determined':(.02,-.9)}[pose['expression']]
    lift = ease(t,.1,.85)
    phase = t+.1*(sum(map(ord,pose['character']))%7)
    breathing = 1.9*sin(phase*2.6)
    tilt = .023*sin(phase*2)
    if move=='look_up':
        tilt += .12-.22*lift
    if move=='nod':
        tilt += .15*(lift-ease(t,.78,1.3))
    if move=='shake_head':
        tilt += .09*sin(t*10)*min(1,t*4)*max(0,1-t/1.6)
    body = p.at(0,breathing,.016*sin(phase*2),identity['shoulders'],1)
    body.path((tone(identity['skin'],.62),identity['skin']),'-31 10 L16 32 L25 80 L4 104 L-34 74')
    wardrobe(body,outfit)
    head = p.at(breathing,49+breathing,tilt).at(0,-49,0,identity['face_width'],1)
    if identity['hair']=='bob':
        head.at(0,0,.029*sin(t*4)).path(identity['hair_color'],
            '-63 61 Q-87 -42 -47 -73 C-3 -115 66 -75 55 -12 L64 47 L36 57 L24 11 L-32 15 L-34 71')
    blink = max(0,1-abs((phase%3.12)-1.1)/.16)
    portrait(head,identity['face']=='oval',blink,1.44*lift,brows*(.6+.4*lift),
             weights,smile*(.42+.58*lift),.05*sin(4*t),style=identity)
    hairstyle(head,identity,.08*sin(4*t))
    if move in ('wave','hand_to_heart'):
        wave = move=='wave'
        reach = lift-.22*ease(t,1.6,2.5)
        hand(body.at(-74+(2 if wave else 51)*reach,201-(179 if wave else 84)*reach,
                     .14+.34*sin(9*t) if wave else .3,.92))

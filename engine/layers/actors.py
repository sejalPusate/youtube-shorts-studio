"""Keyframed illustrated performance; pose space is mirrored for Tavi."""
from math import sin

from .portrait import portrait


def ease(t,a,b):
    u = min(1,max(0,(t-a)/(b-a)))
    return u*u*(3-2*u)


def coat(p,female):
    base = ('c75d37','572839') if female else ('225766','102034')
    fold = 'f09b54' if female else '357989'
    shade = '7c3432' if female else '102337'
    p.path(base,'-17 62 L-92 94 Q-110 100 -114 143 L-138 315 L135 315 L108 138 '
           'Q105 102 84 93 L34 66')
    p.path('ffbb68' if female else '7ea0a3','-116 166 Q-117 94 -89 92 L-39 72 L-92 99 Q-108 107 -116 166')
    p.path(shade,'-104 218 Q-70 136 -87 105 L-73 149 L-61 237')
    p.path(shade,'91 104 L68 144 L80 189')
    p.path('ffdfaf' if not female else '83233d','-39 73 L26 63 L56 96 L30 207')
    p.path(fold,'-48 57 L-74 112 L-50 108 L-63 132 L32 233 L-10 135')
    p.path(fold,'33 65 L71 102 L56 107 L75 122 L28 223 L40 125')
    p.path(shade,'-63 132 L27 223 L25 229')
    p.path(shade,'75 122 L30 227 L30 213')
    p.path('ffbc73' if female else '60939a','-72 111 L-48 57 L-67 109')
    p.path('ffc17a' if female else '467b81','-50 111 L-42 128 L-31 132 L-44 129')
    p.oval('dab46c',38,227,4.4,4.4)
    p.oval('735042',38,228,2.8,2.8)


def scarf(p, wind):
    p.at(-23,103,wind).path(('b43340','641335'),
        '-11 -5 Q-23 39 -7 141 L20 131 Q12 80 28 18')
    p.path(('cd3943','701332'),'-41 56 Q-15 85 35 68 L41 93 Q31 116 -8 121 L-39 105 Q-51 93 -41 56')
    p.path('ee6451','-42 60 Q-15 84 36 70 Q-6 99 -42 60')
    p.path('701735','-38 77 Q-23 95 30 85 Q-14 103 -38 77')
    p.path('ac233d','-46 88 Q-8 117 40 84 L46 105 Q12 136 -29 119')
    p.path('dd4444','-44 92 Q-5 115 32 93 Q-2 125 -44 92')


def hand(p):
    p.path(('fdbe83','b9523e'),'-25 44 L-18 16 L-17 -3 Q-18 -10 -13 -8 L-9 3 '
           'L-7 -21 Q-5 -27 -2 -23 L-2 -6 L5 -27 Q9 -31 10 -25 L7 -7 L15 -24 '
           'Q20 -27 19 -20 L14 -4 L21 -13 Q27 -14 24 -8 L17 6 Q14 17 3 26 L-2 48')
    for x in [-3,5,13]:
        p.path('bc5943',[(x+3,-9),(x,-1),(x-1,5)],.85)
    p.oval('f7c154',3,3,4,1.6)
    p.path('9e402f','-43 31 L-1 44 L-26 132 L-93 138')
    p.path('f3a559','-41 34 L0 45 L-2 55 L-47 44')


def draw_actor(p, female, t, weights):
    lift = ease(t,.18,.86)
    soften = ease(t,1.65,2.36)
    nod = ease(t,2.22,2.60)-ease(t,2.60,3.07)
    breathe = 1.6*sin(3*t)
    body = p.at(0,breathe,.023*sin(2*t))
    coat(body,female)
    body.path(('a44439','dd8660') if female else ('8b3c34','bf6749'),
              '-28 14 L16 33 L22 85 L5 106 L-35 72')
    if female:
        scarf(body,.055*sin(6*t))
    else:
        body.path(('f0bb84','ae6747'),'-34 57 Q-10 83 28 68 L36 109 L16 136 L-20 110')
        body.path('ffce8d','-34 59 Q-6 83 29 69 Q-2 93 -34 59')
    # Pivot around the base of the neck.
    angle = .135-.19*lift+.038*soften if female else -.07+.128*nod
    head = p.at(-4+breathe,49+breathe,angle).at(0,-49)
    close_at = .35 if female else 2.55
    blink = max(0,1-abs(t-close_at)/.13)
    portrait(head,female,blink,1.7*lift,(.94-.5*soften if female else -.17),
             weights,(-.33+.72*soften) if female else .2+.54*ease(t,2.38,2.93),
             .075*sin(7*t))
    if female:
        reach = ease(t,.05,1.31)-.34*soften
        hand(body.at(-68+46*reach,193-76*reach,.43-.2*reach,.98))


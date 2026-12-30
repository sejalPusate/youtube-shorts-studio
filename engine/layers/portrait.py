"""Original portrait shapes for the two rain-stop actors, in a shared 3/4 pose."""
from math import sin


def eye(p, female, blink, gaze, concern, side):
    # Brows and lids move independently. The whole eye closes about the lash line.
    brown = '362032' if female else '211928'
    brow = p.at(0,-13-2*concern,side*.21*concern,1,1 if female else 1.45)
    brow.path(brown,'-14 1 Q-6 -5 3 -4 L13 -2 Q15 1 10 1 Q-4 -3 -14 1')
    lid = p.at(0,1,-.07,1,max(.045,1-blink))
    if blink<.95:
        lid.path('a9554b','-13 0 Q-3 -13 12 -2 Q5 -6 -13 0')
        lid.path('fce5cb','-12 -1 Q-1 -10 11 0 Q3 9 -6 4 Q-9 3 -12 -1')
        x = 2+gaze
        lid.oval('392337',x,0,5.8,5.85)
        lid.oval('97513a',x,.5,4.5,4.9)
        lid.oval('191729',x,-.7,3.6,4.2)
        lid.oval('fff6cf',x-2,-2.1,1.45,1.45)
        lid.oval('fbc589',x+2,2.5,.8,.7)
    lid.path('271828','-15 -4 Q-12 -2 -9 -4 Q3 -10 12 0 Q3 -6 -9 -1 L-12 0 L-16 -3')
    if blink>.55:
        p.path('342034','-13 0 Q-3 5 11 0',1.15)
    else:
        p.path('a96354','-9 4 Q-5 8 2 7',.58)


def lips(p, female, weights, smile):
    aa,ee,o = weights
    gape = aa*7+ee*2.5+o*5.8
    width = 10+3*ee-4*o
    edge = -smile*3
    lip = 'a03c45' if female else '873e3c'
    p.at(sx=width/10,sy=1).path(lip,'-10 0 Q-4 -4 -1 -2 Q3 -4 10 0 Q1 7 -10 0')
    def arc(height):
        return [(width*(2*i/20-1),edge*(2*i/20-1)**2 + height*(1-(2*i/20-1)**2))
                for i in range(21)]
    p.path(lip,arc(-2)+arc(gape+2)[::-1])
    p.path('451a2b',arc(-.55-gape*.26)+arc(.5+gape)[::-1])
    if gape>2.5:
        p.oval('db7370',0,gape*.72,width*.42,gape*.17)
    if ee>.24 or aa>.25:
        p.path('fff1d4',arc(-gape*.22)[4:17]+arc(.8)[4:17][::-1])
    p.path('fcaf8a',arc(gape+1)[8:14],.55)


def portrait(p, female, blink, gaze, concern, weights, smile, wind, *, style=None):
    shadow = 'b25442' if female else '8f4134'
    hair = '27182a' if female else '121a29'
    shine = '603041' if female else '293145'
    if (style['hair']=='bun' if style else female):
        p.oval(('643046','20172c'),-48,-3,33,41)
        p.path('e49768','-67 -32 Q-92 -13 -73 22 Q-97 -11 -67 -32')
        p.path('a54843','-69 -24 Q-80 -5 -69 17',1.25)
    p.path(hair,'-40 33 C-82 -10 -67 -86 -18 -88 C49 -99 69 -54 44 -4 L-28 41')
    p.path(('ffc78a','dd7762') if female else ('ec9c67','bc624a'),
           '-47 -13 Q-58 -62 -8 -68 Q44 -77 47 -21 L45 2 Q47 18 38 32 '
           'L25 55 Q19 64 8 61 Q-23 49 -34 33 L-47 -13' if female else
           '-49 -8 L-44 -48 Q4 -78 46 -48 L46 4 L41 32 L25 57 Q19 65 5 61 L-27 43 L-38 25')
    p.path(shadow,'-41 -17 Q-31 37 10 61 Q-30 47 -37 23 L-49 3')
    p.path('ffce8a','42 -24 Q49 12 38 32 L32 43 L44 14 L45 -18')
    p.oval('d37656' if female else 'b46246',-41,8,10,14)
    p.path(shadow,'-46 3 Q-40 -4 -36 8 Q-44 6 -40 14 Q-47 9 -46 3')
    if ('earrings' in style['accessories'] if style else female):
        p.oval('ffcf66',-42,20,2.6,2.6)
        p.oval('ffed9c',-42,25,1.3,3.8)
        p.path('eb876a','-29 13 Q-13 9 -3 14 Q-21 19 -29 13')
        p.oval('b05243',-20,12,.85,.85)
        p.oval('b05243',-16,14,.62,.62)
    # Bridge and light plane on the nose.
    p.path('c86c53' if female else 'aa523e','19 -5 Q18 9 25 15 L17 19 L11 16 L16 15')
    p.path('ffcf99' if female else 'f3a26e','20 1 L25 15 L20 14')
    p.path('954536','14 18 Q17 20 19 18',.7)
    p.path('a25242','9 42 Q16 45 20 42 Q13 47 9 42')
    if ('beard' in style['accessories'] if style else not female):
        p.path('884538','-35 14 Q-29 36 -2 44 Q13 51 30 45 L24 58 Q17 65 4 60 L-26 43')
        for i in range(13):
            x = i*3-21
            y = 42+.46*(x+21)
            p.path('673538',[(x,y),(x+.4,y+1.4)],.54)
    for side,x in [(-1,-11),(1,34)]:
        scale = style['eye_scale'] if style else 1
        eye(p.at(x,-2+side,-.015,(1 if side<0 else .76)*scale,(.98 if female else .88)*scale),
            female,blink,gaze,concern,side)
    lips(p.at(15,33,-.04),female,weights,smile)
    if style and style['hair'] not in ('bun','swept'):
        return
    if (style['hair']=='bun' if style else female):
        p.path(('472035','23192b'),'-38 17 C-37 -36 6 -27 23 -61 Q35 -40 47 -30 L49 -8 '
               'C66 -40 41 -95 -8 -90 C-61 -88 -72 -50 -54 -6 Q-41 -8 -38 17')
        p.path(shine,'-52 -24 Q-48 -83 20 -77 C-7 -69 -22 -43 -52 -24')
        p.path('844037','-60 -29 Q-55 -93 18 -83 Q-46 -80 -60 -29')
        p.path('f4ad65','-61 -29 Q-54 -98 18 -88 Q-49 -88 -61 -29')
        p.path('874039','-48 -14 C-25 -53 15 -43 21 -71 C17 -38 -25 -44 -48 -14')
        p.at(-35,-24,wind).path('382030','4 -7 C-15 18 15 41 -2 61 C11 36 -22 24 4 -7')
        p.path('dda05c','25 -73 Q47 -57 46 -35',.95)
        p.path('f8c665','-45 -27 L-30 -40',1.65)
        p.path('f8c665','-43 -23 L-34 -32',1.5)
    else:
        p.path(hair,'-41 15 L-52 -12 Q-73 -44 -50 -67 L-60 -65 Q-40 -91 -17 -85 '
               'C3 -107 52 -88 59 -70 L48 -71 Q70 -56 53 -33 Q48 -26 36 -24 '
               'Q48 -37 35 -50 Q-2 -24 -29 -42 L-35 15')
        p.path(shine,'-52 -34 Q-34 -79 24 -77 Q-3 -73 -14 -57 L6 -61 Q-13 -43 -41 -44')
        p.path('42465b','-43 -55 Q-23 -81 13 -81 Q-17 -76 -43 -55')
        p.path('804738','-48 -69 Q-15 -101 24 -88 L2 -87 Q-22 -85 -48 -69')
        p.path('f4af75','-46 -70 Q-18 -95 5 -91',1.4)
        p.path('303345','-4 -32 Q20 -37 26 -65 C41 -55 11 -25 -4 -32')
        p.path('202231','35 -60 C57 -53 50 -29 26 -20 Q44 -33 35 -60')


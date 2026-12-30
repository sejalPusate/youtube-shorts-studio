"""Offline 270x480 layered proof on a fixed Phase 6 dialogue excerpt."""
import json
from functools import lru_cache
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

from studio.visemes import sample
from .art import Pen, S, SIZE, ink
from .actors import draw_actor

cv.setNumThreads(2)
Y,X = np.ogrid[:480,:270]
Y,X = Y.astype('f'),X.astype('f')
VIGNETTE = (1-.22*((X-135)/165)**2-.26*((Y-220)/264)**2)[:,:,None]


@lru_cache(maxsize=4)
def glow(x,y,r,color,amount):
    # Soft additive light from the shelter and passing traffic.
    g = np.exp(-((X-x)**2+(Y-y)**2)/(2*r*r))[:,:,None]
    return (g*(amount*np.array(ink(color),dtype='f'))).astype('uint8')


@lru_cache(maxsize=2)
def drops(depth):
    rng = np.random.default_rng(20+depth)
    return rng.uniform([0,0,.6],[330,540,1.2],(210//depth,3))


def rain(img,t,depth):
    layer = img.copy()
    for x,y,v in drops(depth):
        y = (y+t*v*depth*212)%540-30
        x = (x-t*depth*45)%330-30
        cv.line(layer,(int(x),int(y)),(int(x-2*depth),int(y+10*v*depth)),
                (215,202,163),1,cv.LINE_AA)
    return cv.addWeighted(img,.85,layer,.15,0)


def street(t,pan):
    rng = np.random.default_rng(128)
    img = np.empty((480,270,3),np.uint8)
    img[:] = np.linspace(ink('06182e'),ink('237177'),480)[:,None,:]
    p = Pen(img,np.eye(3)).at(-pan*.16,0)
    for i in range(85):
        x,y = rng.uniform(-18,288),rng.uniform(85,300)
        p.oval(rng.choice(['376e92','e49a58','449ba9','f7bf68','3e7596']),x,y,3,8)
    p.path('152a40','-30 310 L310 310 L310 494 L-30 494')
    for i in range(14):
        x = ((i*17-t*70)%360)-32
        p.oval('ff6945' if i%3 else 'ffd876',x,298-8*(i%2),7,5)
        p.oval('af5244',x,353,2,37)
    img = cv.GaussianBlur(img,(0,0),3.5)
    img = rain(img,t,1)
    shelter = Pen(img,np.eye(3)).at(-pan*.58,0)
    shelter.path('0d2737','-60 0 L330 0 L330 20 L-60 89')
    shelter.path('195165','-60 82 L310 14 L310 25 L-60 95')
    shelter.path('ffda86','-60 80 L310 12 L310 17 L-60 89')
    shelter.path('0a2939','18 68 L41 67 L41 480 L18 480')
    shelter.path('397485','39 68 L41 67 L41 480 L39 480')
    for j in range(3):
        shelter.at(0,340+j*32).path('804130','-35 0 L320 0 L320 28 L-35 28')
    return cv.GaussianBlur(img,(0,0),1.2)


def frame(lines,t):
    female = t < 2.3
    drift = t if female else 3-t
    pan = 13*drift if female else -16+drift*12
    img = cv.resize(street(t,pan),(SIZE[1],SIZE[0]))
    zoom = 1.15+.095*drift if female else 1.29-.06*drift
    x = 128-pan*.44 if female else 143-pan*.28
    body = Pen(img).at(x,205+drift*3,0,zoom if female else -zoom,zoom)
    draw_actor(body,female,t,sample(lines,'mira' if female else 'tavi',5.5+t))
    img = cv.resize(img,(270,480),interpolation=cv.INTER_AREA)
    img = cv.add(img,glow(15 if female else 264,75,85,'ff9543',.37))
    img = cv.add(img,glow(240 if female else 0,330,108,'28769b',.23))
    # Out-of-focus reverse shoulder and near raindrops travel faster than the street.
    near = img.copy()
    edge = Pen(near,np.eye(3)).at(290-pan*1.35 if female else -4-pan*1.35,0,0,1 if female else -1,1)
    edge.path('0c1a2c' if female else '281c2a','-2 -20 C-24 100 -22 187 4 230 L8 277 Q-53 315 -65 505 L180 505 L180 38')
    edge.path('123145' if female else '6c3132','-63 505 Q-52 320 8 278 L8 303 Q-43 328 -63 505')
    # Feather the silhouette only, keeping the speaking face sharp.
    mask = cv.threshold(cv.cvtColor(cv.absdiff(img,near),cv.COLOR_BGR2GRAY),
                        0,255,cv.THRESH_BINARY)[1]
    mask = cv.GaussianBlur(mask,(15,15),3)[:,:,None].astype('f')/255
    img = (img*(1-mask)+cv.blur(near,(7,7))*mask).astype('uint8')
    # Keep large near streaks out of the focused portrait.
    wet = rain(img,t,3)
    wet[:,55:210] = img[:,55:210]
    img = np.clip(wet*VIGNETTE,0,255).astype('uint8')
    grain = np.random.default_rng(round(10*t)).normal(0,1.3,(480,270,1))
    return np.clip(img+grain,0,255).astype('uint8')


if __name__ == '__main__':
    dest = Path(sys.argv[1])
    lines = json.loads((dest/'cue.json').read_text())['lines']
    for i in range(30):
        path = dest/'layers'/f'frame_{56+i:04d}.png'
        if not cv.imwrite(str(path),frame(lines,(i+.5)/10)):
            raise OSError(path)


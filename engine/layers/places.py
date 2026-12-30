"""Repaint only moving details. Reuse a wide static plate across shots and frames."""
from math import sin
from pathlib import Path
import cv2 as cv
import numpy as np

from .art import Pen, ink
from .render import drops


def plate(scene, scale, cached: Path, image=None):
    if cached.is_file():
        saved = cv.imread(str(cached))
        if saved is not None and saved.shape==(480*scale,350*scale,3):
            return saved
    h,w = 480*scale,350*scale
    if image:
        layer = cv.imdecode(np.fromfile(image,np.uint8),cv.IMREAD_COLOR)
        if layer is None:
            raise ValueError(f'Invalid illustration {image}')
        ratio = max(w/layer.shape[1],h/layer.shape[0])
        rh,rw = round(layer.shape[0]*ratio),round(layer.shape[1]*ratio)
        if rh*rw > 18000000:
            raise ValueError('Use a portrait or square background')
        y,x = (rh-h)//2,(rw-w)//2
        layer = cv.resize(layer,(rw,rh))[y:y+h,x:x+w]
    else:
        top,bottom = {'day':('61aec2','fff4cd'),'dusk':('643963','ffa06a'),
                      'night':('091733','276585')}[scene['time']]
        layer = np.empty((h,w,3),np.uint8)
        layer[:] = np.linspace(ink(top),ink(bottom),h)[:,None,:]
        p = Pen(layer,np.diag([scale,scale,1]))
        rng = np.random.default_rng(24)
        if scene['time']!='day' and scene['weather']=='clear':
            for x,y in rng.uniform([0,0],[350,207],(64,2)):
                p.oval('f6daaa',x,y,.6,.6)
        if 'moon' in scene['props']:
            p.oval('ffdb99',262,68,30,30)
            p.oval('fff0b9',262,68,28,28)
        if scene['setting']=='coast':
            p.path(('195877','06182b'),'0 206 L350 206 L350 480 L0 480')
            p.path('183048','0 179 Q38 147 90 202 L170 213 L0 220')
            p.path('091a2e','0 212 L60 176 L127 228 L0 243')
            if 'beacon' in scene['props']:
                p.path('fbdfbb','40 190 L53 65 L73 65 L88 190')
                for y in (94,137):
                    p.path('ad443b',[(50,y),(76,y),(79,y+20),(47,y+20)])
                p.path('0f2031','44 70 L46 41 L63 26 L81 41 L84 70')
                p.path('ffce62','48 45 L79 45 L79 61 L48 61')
        else:
            # Sea-facing workshop window with pane divisions.
            p.path('3d2934','0 0 L100 0 L100 480 L0 480')
            p.path('452b37','242 0 L350 0 L350 480 L242 480')
            for x in (100,171,241):
                p.path('1d1827',[(x,0),(x,340)],7)
            for y in (93,255):
                p.path('271f2b',[(98,y),(243,y)],7)
            p.path(('955035','3c2431'),'0 286 L350 286 L350 480 L0 480')
            if 'books' in scene['props']:
                for y in (161,246):
                    for x in range(16,94,10):
                        color = rng.choice(['bf734b','275964','af513d','8c763f'])
                        p.path(color,[(x,y),(x,y-rng.integers(29,60))],8)
                        p.path('eabc7d',[(x-3,y-14),(x+3,y-14)],2)
                    p.path('be6941',[(0,y),(104,y)],6)
            if 'clock' in scene['props']:
                for r,c in [(38,'241e2c'),(34,'c28342'),(30,'fde0a8')]:
                    p.oval(c,57,59,r,r)
                p.path('31293a','40 53 L57 59 L69 39',2.5)
            if 'lamp' in scene['props']:
                p.path('171a27','274 0 L274 46',4)
                p.oval('ffde75',274,84,18,15)
                p.path('ad512d','237 80 L262 39 L284 39 L313 80')
                p.path('ffb945','237 80 L313 80',3)
    cached.parent.mkdir(parents=True,exist_ok=True)
    ok,buf = cv.imencode('.png',layer)
    if not ok:
        raise RuntimeError('Background cache write failed')
    temp = cached.with_suffix('.tmp')
    temp.write_bytes(buf.tobytes())
    temp.replace(cached)
    return layer


def environment(background,scene,t,pan,scale):
    x = round((40+pan*.43)*scale)
    layer = background[:,x:x+270*scale].copy()
    p = Pen(layer,np.diag([scale,scale,1])).at(-40-pan*.71,0)
    if scene['setting']=='coast':
        for i in range(68):
            xx = (i*61 + t*10)%350
            y = 212+(i*31)%226+1.6*sin(t*2+i)
            color = 'e7ad66' if 223<xx<272 and 'moon' in scene['props'] else '23718a'
            p.path(color,[(xx,y),(xx+9+6*sin(i+t),y)],1.4)
        if 'boat' in scene['props']:
            boat = p.at(242-5*t,223+2*sin(t*3),.05*sin(t*3))
            boat.path('132134','-43 -8 L44 -8 L35 7 L-27 7')
            boat.path('b34c39','-29 4 L35 4 L30 8 L-23 8')
            boat.path('d89b57','-18 -9 L-18 -23 L13 -23 L17 -9')
            boat.path('ffd476','-12 -15 L8 -15',5)
            boat.path('1c2733','-5 -23 L-5 -42',1.8)
            boat.oval('ff8259',-5,-42,2,2)
        p.path('081424','-30 372 Q84 340 167 390 L330 332 L400 480 L-30 480')
    elif scene['setting']=='room':
        for i in range(24):
            p.oval('f7c978', (i*47+3*t)%330, (i*13-6*t)%290, .83,.83)
    if scene['weather']=='snow':
        for i in range(110):
            p.oval('e7efff',(i*87+5*t)%335,(i*47+t*(23+i%17))%480,1.2,1.2)
    if scene['weather']=='rain':
        # Keep the plate at native resolution even when adding weather.
        wet = layer.copy()
        for x,y,v in drops(1):
            x = int(((x-t*58)%330-30)*scale)
            y = int(((y+t*v*240)%540-30)*scale)
            cv.line(wet,(x,y),(x-4*scale,y+int(16*v*scale)),
                    (247,215,166),scale,cv.LINE_AA)
        layer = cv.addWeighted(layer,.68,wet,.32,0)
    return layer


def light(img, scene):
    x = 1. if scene['light']=='warm' else 0.
    color = 'ff9e47' if x else '77aaff'
    ygrid,xgrid = np.ogrid[:480,:270]
    field = np.exp(-((xgrid-(238 if x else 23))**2+(ygrid-78)**2)/15700)
    glare = (field[:,:,None]*ink(color)*.49).astype('uint8')
    if scene['setting']=='illustration':
        factor = {'day':1.,'dusk':.8,'night':.56}[scene['time']]
        img = cv.convertScaleAbs(img,alpha=factor)
    if scene['light']!='neutral':
        img = cv.add(img,cv.resize(glare,(img.shape[1],img.shape[0])))
    return img

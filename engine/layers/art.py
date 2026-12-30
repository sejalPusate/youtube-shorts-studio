"""Small affine vector drawing layer. Local anchors are in design pixels."""
from math import cos, sin
from functools import lru_cache
import re

import cv2 as cv
import numpy as np

S = 3
SIZE = (480*S,270*S)
U = np.linspace(0,1,14)[:,None]


@lru_cache(maxsize=256)
def ink(value):
    return tuple(bytes.fromhex(value)[::-1])


@lru_cache(maxsize=512)
def shape(path):
    """A single contour: x y followed by L, Q or C segments."""
    tokens = iter(re.findall(r'[LQC]|-?\d+(?:\.\d+)?',path))
    def pair():
        return np.array([float(next(tokens)),float(next(tokens))])
    p = pair()
    pts = [p]
    for cmd in tokens:
        if cmd=='L':
            p = pair()
            pts.append(p)
        elif cmd=='Q':
            q,r = pair(),pair()
            pts.extend((1-U)**2*p + 2*(1-U)*U*q + U**2*r)
            p = r
        elif cmd=='C':
            q,r,s = pair(),pair(),pair()
            pts.extend((1-U)**3*p+3*(1-U)**2*U*q+3*(1-U)*U**2*r+U**3*s)
            p = s
        else:
            raise ValueError(path)
    return np.array(pts)


class Pen:
    def __init__(self, img, matrix=None):
        self.img = img
        self.m = np.diag([S,S,1]) if matrix is None else matrix

    def at(self,x=0,y=0,angle=0,sx=1,sy=None):
        a,b = cos(angle),sin(angle)
        sy = sx if sy is None else sy
        return Pen(self.img,self.m @ [[sx*a,-sy*b,x],[sx*b,sy*a,y],[0,0,1]])

    def path(self, color, path, stroke=0):
        points = shape(path) if isinstance(path,str) else np.array(path)
        pts = np.rint(points @ self.m[:2,:2].T + self.m[:2,2]).astype('int32')
        if stroke:
            width = max(1, round(stroke*np.linalg.norm(self.m[:2,0])))
            cv.polylines(self.img,[pts],False,ink(color),width,cv.LINE_AA)
        elif isinstance(color,tuple):
            x,y,w,h = cv.boundingRect(pts)
            a,b = max(0,x),max(0,y)
            roi = self.img[b:max(b,y+h),a:max(a,x+w)]
            if not roi.size:
                return
            mask = np.zeros(roi.shape[:2],np.uint8)
            cv.fillPoly(mask,[pts-(a,b)],255)
            gradient = np.linspace(ink(color[0]),ink(color[1]),h,dtype=np.uint8)[b-y:b-y+len(roi)]
            cv.copyTo(cv.resize(gradient[:,None,:],(roi.shape[1],len(roi))),mask,roi)
        else:
            cv.fillPoly(self.img,[pts],ink(color),cv.LINE_AA)

    def oval(self,color,x,y,w,h):
        angles = np.linspace(0,2*np.pi,40)
        self.path(color,np.column_stack([x+w*np.cos(angles),y+h*np.sin(angles)]))


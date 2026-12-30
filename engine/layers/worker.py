"""Bounded-memory OpenCV shot worker. No model or Pydantic import required."""
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

from .art import Pen
from .people import animate
from .places import environment, light, plate
from .render import VIGNETTE
from studio.visemes import sample

cv.setNumThreads(2)


def frames(job):
    scale = job['scale']
    width,height = scale*270,scale*480
    # Supersample draft portraits only. Final paths are drawn at 1080 pixels.
    draw = max(2,scale)
    shot, scene = job['shot'],job['location']
    backdrop = plate(scene,scale,Path(job['plate']),job['image'])
    shade = cv.resize(VIGNETTE,(width,height))
    shade = np.repeat(shade[:,:,None],3,axis=2)
    total = job['frames']
    for i in range(total):
        t = (i+.5)/job['fps']
        u = (i+.5)/total
        progress = {'push':u, 'pull':1-u, 'pan':.35, 'still':0}[shot['move']]
        pan = (u-.5)*{'push':16,'pull':-16,'pan':57,'still':0}[shot['move']]
        picture = environment(backdrop,scene,t,pan,scale)
        if shot['camera']!='establish':
            picture = cv.GaussianBlur(picture,(0,0),1.05*scale)
        if draw!=scale:
            picture = cv.resize(picture,(270*draw,480*draw))
        pen = Pen(picture,np.diag([draw,draw,1]))
        for index,pose in enumerate(shot['actors']):
            key = pose['character']
            actor = job['cast'][key]
            sign = 1 if pose['facing']=='right' else -1
            if shot['camera']=='two_shot':
                x,y,size = (68 if index==0 else 202),217,.63+.047*progress
            else:
                size = (.87 if shot['camera']=='medium' else 1.14)+.12*progress
                x,y = 135-sign*13, (195 if shot['camera']=='portrait' else 164)
            y -= 97*(actor['height']-1)
            pose_pen = pen.at(x-pan*.37,y,0,sign*size,size)
            animate(pose_pen,actor,pose,t,sample(job['lines'],key,t))
        if draw!=scale:
            picture = cv.resize(picture,(width,height),interpolation=cv.INTER_AREA)
        picture = light(picture,scene)
        # Rim of the shelter or railing at a faster parallax depth.
        if shot['camera']=='establish' and scene['setting']=='coast':
            fg = Pen(picture,np.diag([scale,scale,1])).at(-pan*1.3,0)
            fg.path('101824','-60 394 L360 352',12)
            for x in range(-40,371,84):
                fg.path('101824',[(x,381-x*.1),(x,490)],9)
        if shot['camera']=='establish' and shot['move'] in ('push','pull'):
            crop = int(progress*width*.05)
            if crop:
                y = round(crop*height/width)
                picture = cv.resize(picture[y:-y,crop:-crop],(width,height))
        if shot['transition']=='fade':
            picture = cv.convertScaleAbs(picture,alpha=min(1,(i+1)/(job['fps']*.25)))
        yield cv.multiply(picture,shade,dtype=cv.CV_8U)


if __name__=='__main__':
    job = json.loads(Path(sys.argv[1]).read_text(encoding='utf8'))
    for number,image in enumerate(frames(job),1):
        sys.stdout.buffer.write(image.tobytes())
        if number%job['fps']==0 or number==job['frames']:
            print(f"  {job['shot']['id']} {number}/{job['frames']} frames",file=sys.stderr,flush=True)

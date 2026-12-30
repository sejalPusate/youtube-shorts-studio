"""FFmpeg titles, burned subtitles and the final hold. Uses installed Windows fonts."""
import argparse
import json
from pathlib import Path
import subprocess

from .lipsync import FFMPEG


def filters(out: Path, data: dict) -> str:
    package = data['package']
    ending = package['ending']
    chain = ['tpad=stop_mode=clone:stop=30','format=rgb24']

    def title(name, text, font, size, y, start, stop, color='fff4da', extra=''):
        (out/f'{name}.txt').write_text(text,encoding='utf8')
        chain.append(f"drawtext=fontfile='C\\:/Windows/Fonts/{font}.ttf':"
                     f"textfile={name}.txt:expansion=none:fontsize={size}:fontcolor=0x{color}:"
                     f"x=(w-text_w)/2:y={y}:shadowx=1:shadowy=2:shadowcolor=black@0.7:"
                     f"{extra}enable='gte(t,{start})*lt(t,{stop})'")

    intro = "alpha='min(1,min(t/0.35,(3.7-t)/0.5))':"
    title('part','P A R T   1','segoeuib',11,17,0,3.7,'ffcb82',intro)
    title('title',package['episode']['title'],'georgiab',20,38,0,3.7,extra=intro)
    for row in data['lines']:
        start, stop, text = row['caption']
        title(row['line'],text,'segoeuib',19,349,start,stop,'ffffff',
              'box=1:boxcolor=0x06101c@0.78:boxborderw=7:')
    chain.extend(["gblur=sigma=5:enable='gte(t,21)'",
                  "drawbox=x=0:y=0:w=iw:h=ih:color=0x051426@0.79:t=fill:enable='gte(t,21)'",
                  "drawbox=x=108:y=267:w=54:h=2:color=0xeab46b:t=fill:enable='gte(t,21)'"])
    before, last = ending['line'].rsplit(' the ',1)
    title('question',before,'georgiab',27,177,21,24)
    title('note','the '+last,'georgiab',27,211,21,24)
    title('cta',ending['cta'],'segoeuib',19,295,21,24,'ffcc83')
    chain += ['fade=in:st=0:d=0.3','fade=out:st=23.7:d=0.3','format=yuv420p']
    return ','.join(chain)


def finish(out: Path, check: bool):
    data = json.loads((out/'edit.json').read_text(encoding='utf8'))
    vf = filters(out,data)
    args = [FFMPEG,'-v','error','-filter_threads','1']
    if check:
        for n,t in [(1,1),(200,12),(200,22)]:
            subprocess.run(args+['-y','-i',f'frames/f{n:04d}.png','-vf',
                           f'settb=1/10,setpts={t*10},'+vf,'-frames:v','1',
                           f'layout{t}.png'],cwd=out,check=True)
        return
    for n in range(1,211):
        frame = out/f'frames/f{n:04d}.png'
        if not frame.is_file() or not frame.stat().st_size:
            raise ValueError(f'Missing frame {n}')
    subprocess.run(args+['-n','-framerate','10','-start_number','1','-i','frames/f%04d.png',
                   '-i','mix.wav','-vf',vf,'-map','0:v','-map','1:a','-c:v','libx264',
                   '-threads','2','-crf','15','-c:a','aac','-b:a','128k','-movflags',
                   '+faststart','The-Folded-Promise.mp4'],cwd=out,check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('--check',action='store_true')
    args = parser.parse_args()
    finish(args.out,args.check)


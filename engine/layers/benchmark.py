"""Windows child-process benchmark. Include startup and PNG writes, exclude muxing."""
import ctypes as c
from ctypes import wintypes as w
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter


class Counters(c.Structure):
    _fields_ = [('cb', w.DWORD), ('faults', w.DWORD)] + [
        (name,c.c_size_t) for name in ('peak','current','pool','used','nonpool','used_nonpool','page','peak_page')
    ]


def measure(command, log):
    stats = Counters()
    stats.cb = c.sizeof(stats)
    get_memory = c.WinDLL('psapi', use_last_error=True).GetProcessMemoryInfo
    get_memory.argtypes = (w.HANDLE, c.POINTER(Counters), w.DWORD)
    maximum = 0
    with log.open('w') as stream:
        start = perf_counter()
        with subprocess.Popen(command, stdout=stream, stderr=subprocess.STDOUT) as p:
            while True:
                if get_memory(int(p._handle), c.byref(stats), stats.cb):
                    maximum = max(maximum, stats.peak)
                try:
                    code = p.wait(timeout=.02)
                    break
                except subprocess.TimeoutExpired:
                    continue
        elapsed = perf_counter()-start
    if code or not maximum:
        raise RuntimeError(f'Benchmark failed ({code}); inspect {log}')
    return {'seconds':round(elapsed,3),'peak_working_set_MiB':round(maximum/2**20,2)}


if __name__ == '__main__':
    source, dest = map(Path,sys.argv[1:3])
    mode = sys.argv[3]
    target = dest/mode
    target.mkdir(parents=True,exist_ok=True)
    if mode == 'cycles':
        cmd = ['D:/Tools/blender-4.5.18-windows-x64/blender.exe','-b','--factory-startup',
               '--offline-mode',str(source/'episode.blend'),'-t','4','-s','56','-e','85',
               '-o',str(target/'frame_####'),'-F','PNG','-a']
    elif mode == 'layers':
        cmd = [sys.executable,'-m','engine.layers.render',str(dest)]
    else:
        raise ValueError('Use cycles or layers')
    result = measure(cmd,dest/(mode+'.log'))
    frames = list(target.glob('frame_*.png'))
    assert len(frames)==30 and all(p.stat().st_size for p in frames)
    result.update(frames=len(frames),command=cmd)
    (dest/(mode+'.json')).write_text(json.dumps(result,indent=2))
    print(result)


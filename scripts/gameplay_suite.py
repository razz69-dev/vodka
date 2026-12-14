"""Run an isolated native UHD session using the local team scheduler's locks.

Layout for the private lab and constraints are in docs/GAMEPLAY.md.
"""
import argparse, hashlib, json, os, shutil, subprocess, sys, time
from pathlib import Path
from gameplay_metrics import SCENES, WINDOW, report

PROFILES = {
    'factory011': ('8',1), 'five': ('5',1), 'five-direct': ('5',0),
    'eight-direct': ('8',0), 'auto': ('auto',1), 'tuned': ('5',1),
}

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def seed_hash(folder):
    return {str(p.relative_to(folder)):digest(p) for p in folder.rglob('*') if p.is_file()}

def plan(args):
    if args.scene == 'extended' and args.windows < 1440:
        raise ValueError('Extended route needs at least 1440 complete five-second windows')
    if args.windows < 1 or args.settle < 0:
        raise ValueError('Invalid session length')
    if args.build == 'up' and args.profile in ('auto','tuned'):
        raise ValueError('Use explicit five or eight workers for upstream')
    if args.scene != 'deck' and not args.route:
        raise ValueError('A scene-specific input file and matched seed are required')
    if not args.route:
        args.route = args.lab / 'title.txt'
    if not args.seed:
        args.seed = args.lab / 'seed'
    if not (args.seed/'7952987A').is_dir() or not args.route.is_file():
        raise ValueError('Missing isolated seed or route')
    base = args.lab / args.build
    exe = base / ('vodka.exe' if args.build == 'up' else 'whiskey.exe')
    ini = base / 'ultrawide/uw-options.ini'
    if not (base/'D3D12/D3D12Core.dll').is_file() or not (base/'shader-replace').is_dir():
        raise ValueError('Missing D3D12 or replacement shaders')
    if not args.game.is_file() or shutil.disk_usage(args.lab).free < 12*1024**3:
        raise RuntimeError('Missing game executable or low free space')
    return exe,ini

def close_child(child):
    # Only the process created by this runner. No global keyboard input.
    if child.poll() is not None:
        return
    subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',
        f'$app=Get-Process -Id {child.pid}; if ($app) {{ [void]$app.CloseMainWindow() }}'],
        creationflags=subprocess.CREATE_NO_WINDOW,timeout=10,check=False)
    try:
        child.wait(timeout=25)
    except subprocess.TimeoutExpired:
        child.kill()
        child.wait()
        raise RuntimeError('Isolated session did not close gracefully. Discard this trial.')

def run(args, gpu):
    exe,ini = plan(args)
    if not gpu.uhd_options(ini) or gpu.busy():
        raise RuntimeError('Invalid native UHD config or machine busy')
    tag = time.strftime('%Y%m%d-%H%M%S-') + '-'.join([args.scene,args.build,args.profile])
    out = args.lab/'runs'/tag
    out.mkdir(parents=True,exist_ok=False)
    print(out, flush=True)
    before = seed_hash(args.seed)
    data = out/'data'
    shutil.copytree(args.seed,data)
    workers,queue = PROFILES[args.profile]
    env = {k:v for k,v in os.environ.items() if not k.upper().startswith('LARP_')}
    env['NO_COLOR'] = '1'
    opts = dict(LOG='info',GAME_DIR=args.game.parent,CACHE_DIR=args.lab/(args.build+'-cache'),
                DATA_DIR=data,MNK_BINDINGS=data/'bindings.ini',SHADER_REPLACE=exe.parent/'shader-replace',
                RESOLUTION='3840x2160',RT='hardware',UPSCALER='off',FRAME_GENERATION='off',
                FRAME_RATE=60,ULTRAWIDE=1,REFLEX='off',PERF_OVERLAY=0,ALIAS_OVERLAP_LIMIT=1,
                ALIAS_TILED=0,ASYNC_COMPUTE=queue,SUBRENDER_WORKERS=workers,LAZY_PIPELINES=int(args.selective),
                WAIT_PIPELINES=1,QUAD_VARIANT_WAIT=1,PRELOAD_NO_DEPTH='auto',HITCH_MS=65,
                INPUT_SCRIPT=args.route)
    # CUT_TRACE also writes a message on every shadow buffer pad. It
    # produced 169838 extra lines in one earlier visual verification run.
    if args.build == 'candidate':
        opts['PRESENT_INTERVALS']=1
    if args.raw_legacy:
        opts['CUT_TRACE']=1
    if args.profile == 'tuned':
        opts['REBAR_FAST_PATH']='auto'
    if args.trace:
        opts['THIN_TRACE_MS']=args.trace
    env.update({'LARP_'+k:str(v) for k,v in opts.items()})
    metadata = dict(settings=opts, scene=args.scene,sha256=digest(exe),seed=before,
                    route=digest(args.route),options=digest(ini),settle=args.settle,
                    requested=args.windows,weather='uncontrolled',diagnostic=bool(args.trace or args.raw_legacy))
    (out/'trial.json').write_text(json.dumps(metadata,default=str,indent=2))
    logfile = out/'engine.log'
    creation = subprocess.CREATE_NO_WINDOW
    with logfile.open('xb') as log, (out/'stdout.log').open('xb') as stdout, (out/'gpu.csv').open('xb') as samples:
        smi = subprocess.Popen(['nvidia-smi','--query-gpu=timestamp,clocks.gr,clocks.mem,power.draw,memory.used,temperature.gpu',
            '--format=csv,nounits','-l','1'],stdout=samples,stderr=subprocess.STDOUT,creationflags=creation)
        try:
            cmd = [str(exe),'run',str(args.game),'--execute','--console','series-x','--','-skipToIIS']
            child = subprocess.Popen(cmd,env=env,cwd=exe.parent,stdout=stdout,stderr=log,creationflags=creation)
            try:
                (out/'pid').write_text(str(child.pid))
                limit=time.monotonic()+args.startup_budget+7*(args.windows+args.settle)
                entered=False
                seen=0
                pending=''
                with logfile.open(encoding='utf8',errors='replace') as stream:
                    while child.poll() is None and seen < args.windows+args.settle:
                        if (args.lab/'STOP').exists() or time.monotonic()>limit:
                            raise RuntimeError('Stopped or timed out')
                        if shutil.disk_usage(args.lab).free < 8*1024**3:
                            raise RuntimeError('Space guard')
                        lines = (pending+stream.read()).split('\n')
                        pending = lines.pop()
                        for line in lines:
                            if 'DXGI_ERROR_DEVICE' in line:
                                raise RuntimeError('Device failure')
                            if m := WINDOW.search(line):
                                entered |= int(m[3])>=1000
                                if entered:
                                    seen+=1
                        time.sleep(.5)
            finally:
                close_child(child)
        finally:
            if smi.poll() is None:
                smi.terminate()
            smi.wait(timeout=10)
    result = report(logfile,args.settle,args.windows)
    result.update(exit_code=child.returncode, unchanged_seed=before==seed_hash(args.seed))
    (out/'result.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result),flush=True)
    if (not result['unchanged_seed'] or not result['complete'] or result['errors'] or child.returncode
            or result['refused'] or not result['observed_4k'] or not result['rt_capability']
            or result['full_from_entry']['drop_windows']):
        raise RuntimeError('Session incomplete or failed. Inspect the log.')

if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    for name in ('lab','game','team','seed','route'):
        parser.add_argument('--'+name,type=lambda s:Path(s).resolve(),required=name in ('lab','game','team'))
    parser.add_argument('--build',choices=('up','public','candidate'),required=True)
    parser.add_argument('--scene',choices=SCENES,required=True)
    parser.add_argument('--profile',choices=PROFILES,required=True)
    parser.add_argument('--windows',type=int,default=24)
    parser.add_argument('--settle',type=int,default=3)
    parser.add_argument('--trace',type=int,default=0)
    parser.add_argument('--selective',action='store_true',help='Preload compute and previous draws only. Compare like with like.')
    parser.add_argument('--raw-legacy',action='store_true',help='Verbose diagnosis only. Perturbs older builds.')
    parser.add_argument('--startup-budget',type=int,default=420,help='Allow extra seconds for cold PSO building')
    args=parser.parse_args()
    sys.path.insert(0,str(args.team))
    import gpu
    with gpu.mutex('GPU'),gpu.mutex('CompilePeer'):
        run(args,gpu)

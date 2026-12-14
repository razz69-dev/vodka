"""Local, read-only comparison of a series file and its trial directories."""
import json
import sys
from pathlib import Path
from gameplay_metrics import report
from deferred_report import explain

def rows(series):
    root = series.resolve().parent / 'runs'
    for line in series.read_text(encoding='utf-8-sig',errors='replace').splitlines():
        if not line.startswith(str(root)):
            continue
        session = Path(line)
        if session.resolve().parent != root or not (session/'trial.json').exists():
            continue
        meta = json.loads((session/'trial.json').read_bytes())
        log = session/'engine.log'
        end = session/'result.json'
        if not end.exists():
            yield [session.name,'incomplete']
            continue
        run = json.loads(end.read_bytes())
        stats = report(log,meta['settle'],meta['requested'])
        warm = stats['after_settling']
        if not warm:
            yield [session.name,'no gameplay windows']
            continue
        with log.open(encoding='utf-8',errors='replace') as stream:
            worst = max(explain(stream),key=lambda v:v['frame_ms'],default={})
        holds=[]
        if run['exit_code'] or not run['unchanged_seed'] or not stats['complete']:
            holds.append('incomplete')
        if meta['diagnostic']:
            holds.append('instrumented')
        if stats['errors'] or stats['refused'] or stats['full_from_entry']['drop_windows']:
            holds.append('render failure')
        if not stats['observed_4k'] or not stats['rt_capability']:
            holds.append('check mode')
        if warm['missing_draws'] is None:
            holds.append('rounded counters')
        if warm['worst_ms'] > 100:
            holds.append('hitch')
        if warm['compiling_windows']:
            holds.append('compiling')
        if stats['actual_workers']==5 and meta['settings']['ASYNC_COMPUTE'] and not stats['async_observed']:
            holds.append('no observed async')
        sensors=stats['warm_sensors'] or {}
        yield [session.name,meta['settings']['LAZY_PIPELINES'],warm['pooled_fps'],warm['median_draws'],
               warm['p99_ms'],warm['p999_ms'],warm['worst_ms'],warm['over100'],worst.get('frame_ms'),
               worst.get('thin_ms'),stats['actual_workers'],stats['async_observed'] or None,
               stats['min_budget_margin_mb'],sensors.get('graphics_mhz'),sensors.get('mean_watts'),
               ', '.join(holds) or 'review scene']

def render(series):
    header=['Session','Selective startup','FPS','Draws','p99','p99.9','Worst','Over 100','Busy hitch','Deferred',
            'Workers','Async observed','Min budget margin MiB','MHz min/median/max','Watts','Flags']
    yield '# Native UHD screening'
    yield ''
    yield 'FPS and frame times in ms cover the settled portion only. Busy hitch and deferred time refer to the largest logged busy-frame stall over the whole run. A dash means unavailable. Match scene, weather, draw density, clock and startup mode before comparing. All runs require visual review.'
    yield ''
    for row in [header,['---']*len(header),*rows(series)]:
        row += [None]*(len(header)-len(row))
        yield '| '+' | '.join(str(v) if v is not None else '–' for v in row)+' |'

if __name__=='__main__':
    print('\n'.join(render(Path(sys.argv[1]))))

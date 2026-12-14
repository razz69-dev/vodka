"""Meter log analysis. Draw count is a phase marker, not a scene label."""
import math, json, statistics, re, sys, csv
from datetime import datetime, timedelta
from pathlib import Path

SCENES = ('prologue', 'deck', 'urban', 'combat', 'foliage', 'shoreline', 'transition', 'extended')
INTERVAL = re.compile(r'times between presents over (\d+) frames: .*?99th ([\d.]+), longest ([\d.]+);.*?total interval (\d+) us')
WINDOW = re.compile(r'([\d.]+) fps, [\d.]+ ms/frame \(([\d.]+) ms preparing: .*? (\d+) draws/frame; dropped per frame: ([\d.]+) without a host pipeline \((\d+) being made\), ([\d.]+) indirect executions')
MEM = re.compile(r'\bcard_mb=(\d+) budget_mb=(\d+)')
HITCH = re.compile(r'dt_ms=([\d.]+).*thin_wait_ms=([\d.]+).*draws=(\d+)')

def parse(lines):
    raw, timing = [], None
    for line in lines:
        if 'transition presents' in line and 'intervals_us=[' in line:
            raw = json.loads(line.partition('intervals_us=')[2].split(']', 1)[0] + ']')
        elif m := INTERVAL.search(line):
            n,p99,worst,us = m.groups()
            if len(raw) != int(n) or sum(raw) != int(us):
                raw = []
            try:
                end=datetime.fromisoformat(line.split()[0].replace('Z','+00:00'))
            except ValueError:
                end=None
            timing = dict(end=end, count=int(n), window_p99=float(p99), worst=float(worst), duration=int(us), raw=raw)
            raw = []
        elif m := WINDOW.search(line):
            if timing and timing['duration'] > 0:
                fps,prep,draws,dropped,making,indirect = m.groups()
                exact = re.search(r'missing_draws=(\d+) missing_indirect=(\d+)',line)
                yield dict(**timing, missing=tuple(map(int,exact.groups())) if exact else None, fps=float(fps), prep=float(prep), draws=int(draws),
                           dropped=float(dropped), making=int(making), indirect=float(indirect))
            timing, raw = None, []

def summarize(windows):
    if not windows:
        return None
    intervals = sorted(us for w in windows for us in w['raw'])
    frames = sum(w['count'] for w in windows)
    def pct(fraction):
        if not intervals or len(intervals) != frames:
            return None
        return intervals[math.ceil(fraction * frames) - 1] / 1000
    exact = all(w['missing'] is not None for w in windows)
    return dict(windows=len(windows),
                missing_draws=sum(w['missing'][0] for w in windows) if exact else None,
                missing_indirect=sum(w['missing'][1] for w in windows) if exact else None, frames=frames,
                pooled_fps=round(frames * 1e6 / sum(w['duration'] for w in windows), 3),
                median_window_fps=statistics.median(w['fps'] for w in windows),
                median_prep_ms=statistics.median(w['prep'] for w in windows),
                median_draws=statistics.median(w['draws'] for w in windows),
                median_window_p99_ms=statistics.median(w['window_p99'] for w in windows),
                p99_ms=pct(.99), p999_ms=pct(.999), worst_ms=max(w['worst'] for w in windows),
                over100=sum(us > 100000 for us in intervals) if frames == len(intervals) else None,
                drop_windows=sum(any(w['missing']) if w['missing'] is not None else bool(w['dropped'] or w['indirect']) for w in windows),
                compiling_windows=sum(w['making'] > 0 for w in windows))

def sensors(path, windows):
    if not windows or not path.exists() or not windows[0]['end'] or not windows[-1]['end']:
        return None
    start=windows[0]['end']-timedelta(microseconds=windows[0]['duration'])
    end=windows[-1]['end']
    values=[]
    with path.open(encoding='utf-8-sig',errors='replace') as stream:
        for row in csv.reader(stream):
            if len(row)!=6:
                continue
            try:
                when=datetime.strptime(row[0],'%Y/%m/%d %H:%M:%S.%f').astimezone()
                if start.tzinfo and end.tzinfo and start<=when<end:
                    values.append(tuple(map(float,row[1:])))
            except ValueError:
                continue
    if not values:
        return None
    graphics,mem,power,used,temp=zip(*values)
    return dict(samples=len(values),graphics_mhz=[min(graphics),statistics.median(graphics),max(graphics)],
                memory_clock_mhz=statistics.median(mem),mean_watts=round(statistics.mean(power),2),
                peak_used_mib=max(used),peak_temp_c=max(temp))

def report(path, skip=3, count=None):
    lines = Path(path).read_text(encoding='utf8', errors='replace').splitlines()
    windows = list(parse(lines))
    entry = next((i for i,w in enumerate(windows) if w['draws'] >= 1000), len(windows))
    world = windows[entry:]
    # Keep *all* subsequent windows including stalls and low-density scenes.
    warm = world[skip:][:count]
    mem = [(int(a),int(b)) for l in lines for a,b in MEM.findall(l)]
    hitches = [(float(t),float(wait),int(d)) for l in lines for t,wait,d in HITCH.findall(l)]
    workers = next((int(m[1]) for line in lines if (m:=re.search(r'Whiskey runtime workers=(\d+)',line))),None)
    return dict(entry_index=entry, warm_sensors=sensors(Path(path).with_name('gpu.csv'),warm),
                actual_workers=workers, async_observed=any('Whiskey runtime async_work=observed' in l for l in lines), full_from_entry=summarize(world), after_settling=summarize(warm),
                complete=count is not None and len(warm) == count,
                max_card_mb=max((a for a,b in mem),default=None),
                min_budget_margin_mb=min((b-a for a,b in mem),default=None),
                observed_4k=any('3840x2160 output' in l for l in lines),
                rt_capability=any('ray-tracing tier' in l for l in lines),
                errors=sum(' ERROR ' in l or 'DXGI_ERROR_DEVICE' in l for l in lines),
                refused=sum(bool(re.search(r'\brefused=[1-9]',l)) for l in lines),
                longest_busy_hitches=sorted((v for v in hitches if v[2]>=1000),reverse=True)[:5],
                critical_chunks=sum('deferred critical list:' in l for l in lines),
                visual_equivalence='unreviewed', scene_match='unreviewed')

if __name__ == '__main__':
    for name in sys.argv[1:]:
        print(name, json.dumps(report(name), indent=2))

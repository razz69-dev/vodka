"""Associate delayed submissions with actual frames, retaining older traces."""
from datetime import datetime
import json
from pathlib import Path
import re
import sys

STAGES = ('other','locks','descriptors','textures','detile','uploads','residency','pipeline','driver','dependency')
KEY = re.compile(r'\b([a-z_]+)=(?:"([^"]*)"|([^\s]+))')

def fields(line):
    return {name:quoted or plain for name,quoted,plain in KEY.findall(line)}

def explain(lines):
    batches = []
    for line in lines:
        if not any(label in line for label in ('hitch: frame interval','deferred lists: submission time','deferred critical list:')):
            continue
        try:
            stamp = datetime.fromisoformat(line.split()[0].rstrip('Z'))
        except (IndexError,ValueError):
            continue
        row = fields(line)
        if 'deferred lists: submission time' in line:
            batches.append((stamp,row,[]))
            continue
        if 'deferred critical list:' in line:
            for _,batch,records in reversed(batches):
                if row.get('submit_us') == batch.get('submit_us') and row.get('frame') == batch.get('frame'):
                    records.append(row)
                    break
            continue
        duration = float(row['dt_ms'])
        if duration < 100 or int(row.get('draws',0)) < 1000:
            continue
        matches = [(b,r) for t,b,r in batches if 0 <= (stamp-t).total_seconds()*1000 <= duration+1]
        batches.clear()
        detail = []
        for b,records in matches:
            # A recording can span multiple submissions. Only credit its
            # overlap with the blocked caller. Phase times are for the whole
            # chunk, and must never be added together across recordings.
            start = int(b.get('submit_us',0))
            end = start+int(b['total_us'])
            for r in records:
                overlap = min(end,int(r['chunk_end_us']))-max(start,int(r['chunk_start_us']))
                if overlap <= 0:
                    continue
                stages = {s:int(r[s]) for s in STAGES if s in r}
                detail.append(dict(overlap_us=overlap, last=r['last']=='true',
                    inline=r['inline']=='true', op=r['op'], op_us=int(r['slow_op_us']),
                    calls=int(r['calls']), whole_chunk_us={s:v for s,v in stages.items() if v>=1000}))
        yield dict(timestamp=stamp.isoformat(),frame_ms=duration,thin_ms=float(row.get('thin_wait_ms',0)),
                   draws=int(row['draws']),batches=len(matches),
                   inline_ms=sum(int(b['inline_us']) for b,_ in matches)/1000 if matches else None,
                   asleep_ms=sum(int(b['sleep_us']) for b,_ in matches)/1000 if matches else None,
                   longest=sorted(detail,key=lambda d:-d['overlap_us'])[:5])

if __name__ == '__main__':
    for arg in sys.argv[1:]:
        with Path(arg).open(encoding='utf8',errors='replace') as log:
            for frame in explain(log):
                print(Path(arg).stem,json.dumps(frame))

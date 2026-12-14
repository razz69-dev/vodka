import tempfile, unittest
from pathlib import Path
from gameplay_metrics import parse, report, summarize, sensors
from datetime import datetime, timedelta
from gameplay_suite import PROFILES
from deferred_report import explain

def window(frames,draws=1500,extra='',raw=True):
    samples = f'transition presents frame=40 intervals_us={frames}\n' if raw else ''
    return (samples + f'times between presents over {len(frames)} frames: shortest 1 ms, '
            f'median 1, 95th percentile 2, 99th 3, longest 4; total interval {sum(frames)} us\n'
            f'30 fps, 33.3 ms/frame (5.1 ms preparing: misc), {draws} draws/frame; dropped per frame: '
            '0 without a host pipeline (0 being made), 0 indirect executions'+extra+'\n')

class Measurements(unittest.TestCase):
    def test_no_fake_percentiles(self):
        result = summarize(list(parse((window([30000]*10)+window([23000]*2,raw=False)).splitlines())))
        self.assertEqual(result['frames'],12)
        self.assertIsNone(result['p99_ms'])
        self.assertIsNone(result['missing_draws'])
        self.assertEqual(result['pooled_fps'],round(12e6/346000,3))

    def test_counts_survive_per_frame_rounding(self):
        line=window([30000]*180,extra='; window totals missing_draws=1 missing_indirect=2')
        result=summarize(list(parse(line.splitlines())))
        self.assertEqual((result['drop_windows'],result['missing_draws'],result['missing_indirect']),(1,1,2))

    def test_keep_stalls_and_light_windows(self):
        with tempfile.TemporaryDirectory() as folder:
            log=Path(folder)/'test.log'
            log.write_text(window([5000]*60,2)+window([30000]*40)+window([30000]*98+[101000,810000],5))
            result=report(log,1,1)
            self.assertEqual(result['entry_index'],1)
            self.assertEqual(result['full_from_entry']['frames'],140)
            self.assertEqual(result['after_settling']['p99_ms'],101)
            self.assertEqual(result['after_settling']['p999_ms'],810)
            self.assertEqual(result['after_settling']['over100'],2)

    def test_capture_preceding_load_and_bound_caller_overlap(self):
        prefix = "2026-12-13T05:04:20.100000Z "
        frames=list(explain([
            prefix+"deferred lists: submission time frame=1 submit_us=3000 total_us=20000 inline_us=5 sleep_us=19995",
            prefix+'deferred critical list: frame=1 submit_us=3000 chunk_start_us=50 chunk_end_us=19000 last=true inline=false op="draw" calls=23 slow_op_us=15000 driver=14000',
            prefix+"hitch: frame interval dt_ms=1100 thin_wait_ms=20 draws=27000",
            prefix+"hitch: frame interval dt_ms=140 thin_wait_ms=5 draws=7400"
        ]))
        self.assertEqual(frames[0]["longest"][0]["overlap_us"],16000)
        self.assertEqual(frames[0]["asleep_ms"],19.995)
        self.assertIsNone(frames[1]["inline_ms"])

    def test_sensors_exclude_loading(self):
        end=datetime.now().astimezone().replace(microsecond=0)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"gpu.csv"
            with path.open("w") as f:
                for age,clock in [(7,210),(2,2690),(1,2700),(0,120)]:
                    print((end-timedelta(seconds=age)).strftime("%Y/%m/%d %H:%M:%S.%f"),clock,1000,200,14000,71,file=f,sep=",")
            result=sensors(path,[dict(end=end,duration=5000000)])
            self.assertEqual(result['graphics_mhz'],[2690,2695,2700])
            self.assertEqual(result['samples'],2)

    def test_four_is_unsupported(self):
        self.assertFalse(any(n=='4' for n,q in PROFILES.values()))

if __name__=='__main__':
    unittest.main()

# Whiskey gameplay qualification

The runner uses the local team's GPU and CompilePeer mutexes, native 3840×2160 Series X, hardware DXR, overlap protection, a 60 Hz frame cap, no upscaler and no generated frames. It makes a new copy of the saved state before each launch. Only run a reviewed local game, suite, team controller and input script. Keep test assets outside the source checkout. Never publish game files, saves, paths, profiler captures or telemetry.

## Lab layout

Use separate `up`, `public` and `candidate` directories for upstream 0.7.0, the signed 0.1.1 distribution and a local development build. Keep the runtime libraries and native `ultrawide/uw-options.ini` beside each executable. Each binary owns a separate `<build>-cache` directory. Populate it with that build's shader translations, then warm up each route separately. Place the offline profile snapshot in `seed` and the title input file in `title.txt`. Use `--seed` and `--route` for other scenes. Never point these at a live profile. A `STOP` file in the lab requests termination. The runner closes only its own child.

```powershell
python -B scripts/gameplay_suite.py --team $team --lab $lab --game $gameExe --build public --profile five --scene deck --windows 24
python -B scripts/gameplay_metrics.py $log
```

Use the fixed-density threshold only to identify the first busy window. Inspect the log and camera separately to verify its timing. The first three windows after crossing the threshold are included in the full sample and reported separately from subsequent windows. All later windows count regardless of draw count. Use the same settling interval, route, seed, weather, clock range and measurement length in each group. Record any uncontrolled conditions. Never call a stationary camera a driving, combat or extended gameplay result.

| Route | Required evidence |
| --- | --- |
| prologue | Same story state, title timing and arrival landmark |
| deck | Loaded open-world save, fixed camera, sunlight tile comparison |
| urban | Matched driving path, streaming and draw density |
| combat | Same encounter checkpoint and input sequence, effect and CPU bursts |
| foliage | Same tree line and camera motion, temporal stability |
| shoreline | Water edge and reflection checks at fixed times |
| transition | Comparable cut, pipeline and first-world waits |
| extended | Active traversal for at least two hours and at least 1,440 measured windows, RAM and WDDM trend |

## Matrix and interpretation

Compare `up` and `public` with `five` first. Repeat in reverse order. For the worker matrix compare `five`, `five-direct`, `eight-direct`, `factory011` (eight requested with async requested) and `auto` on the candidate. Here "direct" means the host direct queue type. It does not select direct VRAM writes. The `tuned` case separately enables the capability-checked ReBAR profile. The factory case represents only worker and queue settings with native graphics forced. The game supports a minimum of five subrender workers. Four would silently repeat five. Verify actual worker count and async work in each log. A host queue alone does not establish use.

Use matched ABBA blocks and replicate them. Discard partial runs or unsupported options. Compare pooled present time, window distributions, p99 and p99.9 where raw intervals exist, all intervals over 100 ms, render-command totals, visual checks, clock samples and local budget margin. Missing raw samples yield null percentiles. Rounded historical drop rates cannot establish zero missing commands. Verify internal surface dimensions and dispatch coverage separately. Only the output dimensions and RT capability are inferred from the engine log. Check the actual DXR path and equivalence before acceptance.

New engines can record all present intervals with `LARP_PRESENT_INTERVALS=1`. Use `--raw-legacy` only for separate Whiskey 0.1.1 diagnostics. That switch also logs per-draw padding, which disturbs the timing. Use `--trace 20` for diagnostic runs only. Read the submission wall-time split before attributing stalls to a worker. The critical-list records include queue and batch timing, thread, core endpoints, CPU cycles, largest chunk, command and exclusive phase times. Some lists begin before a submission. Check the overlap of timestamps. Thread CPU microseconds are coarse and cycles are not wall time. A driver scope can include other work around a driver call. Never sum per-thread elapsed time as frame time. A repeated hitch requires independent reproduction in the clean build.

The public update stays on 0.1.1 until average performance and lows pass matched controls, combat improves, no reproducible warm freezes remain, exact draw and indirect drops are zero, no new GPU errors or visual regressions appear and the extended route and updater checks pass.

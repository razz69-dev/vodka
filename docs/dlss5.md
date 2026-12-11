# DLSS 5 Neural Rendering (`DLSS-NR`)

Native, opt-in **DLSS 5 Neural Rendering** (NGX Feature `18`) in `larp`, disabled by default (`dlss_nr = off`) with zero startup or VRAM cost when off.

## How It Works
- Runs **post-tonemap on display-encoded SDR pre-HUD frames** (`hudless` in single-plane mode, or the primary scene plane in two-plane mode) **once per real frame before Frame Generation** (and works standalone when Frame Generation is off).
- Reuses `larp`'s captured render-resolution **engine depth** and **motion vectors** (`dlssfg::dispatched`) so both real and DLSS-G generated frames inherit neural lighting and detail without HUD distortion.
- **Dual backend (`backend = auto` in `dlss5.ini`):**
  - **RTX 50 (official driver):** Uses `_nvngx.dll` directly when `DLSSNR.Available == 1`.
  - **RTX 40 / 30 / 20 (`openNR`):** Loads a user-supplied `nvngx_dlssnr.dll` (built locally from NVIDIA's RTX Remix 1.6.1 `310.9.16.0` DLL via [`clshortfuse/openNR`](https://github.com/clshortfuse/openNR)), verifies its SHA-256 against known golden digests, and patches only that loaded DLL's own `GetModuleFileNameW`/`A` IAT slots with a thread-scoped caller alias during NR calls (no extra forwarder DLL, no process-wide hook).
- **Streamline frame generation:** with `LARP_FG_BACKEND=streamline` NR runs on the back buffer Streamline generates its frames from, and reads the frame's depth and motion vectors without taking them, so Streamline still gets them that present.
- **Colour defaults:** `style = natural`, `local_tone = 0.0`, `blend_mode = mix` at `mix_amount = 0.6`, so the title's grade is kept; the model's `default` style with local tone `0.5` and a direct resolve is still one setting away (`F10 -> DLSS 5`, `dlss5.ini`).
- **Safety:** 250 ms rebuild debounce for `310.9.16` create-time parameters, GPU-fence-safe retirement of all textures and NGX handles, and a 3-failure circuit breaker that cleanly disables NR without crashing the title.

## Setup & Trust Boundary (User-Supplied `nvngx_dlssnr.dll`)

- **No bundling, no download, no automatic execution:** `larp` never ships or downloads NVIDIA or `openNR` binaries, and **never calls `LoadLibraryExW` or executes any code in `nvngx_dlssnr.dll` while `dlss_nr = off`** (the default). Startup discovery only checks local file presence and computes SHA-256 over the raw file bytes; the DLL is loaded only after the user explicitly enables DLSS 5 (`dlss_nr = on`, `LARP_DLSS_NR=1`, or `F11`).
- **Project-pinned SHA-256 allowlist:** The three recognized SHA-256 digests below are **pinned in source by the project** (`crates/larp-gpu/src/dlssnr/runtime.rs`), not supplied externally, and are re-verified over the full file bytes immediately before `LoadLibraryExW`. Any local DLL whose digest is not in the project-pinned allowlist is refused by default unless the user explicitly opts in via `allow_unverified = on` in `dlss5.ini`.
- **Scoped IAT adapter:** When a direct compatibility DLL is loaded, `larp` patches only that DLL's own `GetModuleFileNameW`/`A` IAT slots with a thread-scoped caller alias during NR calls (no process-wide hook).

Place a locally supplied `nvngx_dlssnr.dll` in any of these locations (searched in order):
1. Explicit `LARP_DLSS_NR_PATH` (file or directory) or `dll_path` in `dlss5.ini`
2. `<LARP_DLSS_PATH>\nvngx_dlssnr.dll`
3. `<LARP_DATA_DIR>\..\runtime\nvngx_dlssnr.dll` (e.g. `Larp\runtime\nvngx_dlssnr.dll`)
4. `<larp.exe dir>\nvngx_dlssnr.dll` or `<larp.exe dir>\runtime\nvidia-nr\nvngx_dlssnr.dll`

### Project-Pinned SHA-256 Digests
- `2BC19BC09A7B89DD44F73E2AC0108FCC586E2154BDD0830F242F4F040E28789F` — NVIDIA official `310.9.16.0` (RTX 50 / Blackwell)
- `CDFA6C1EC784867182164C7836F324F087B5C9F374D0C9FE46F54999FEABF3ED` — `openNR` `compat-fp16-310.9.16` (RTX 40 / 30 / 20)
- `E67DEE209320CDAFE0E93E45675D7AA34323A53ACC57A72B2E40A181581C989A` — `openNR` `compat-fp16-310.8` (legacy)

Unknown/custom builds are refused by default; set `allow_unverified = on` in `dlss5.ini` to allow them.

## Live Controls & Configuration

| Method | What You Can Change Live |
|---|---|
| **`F10 -> DLSS 5`** *(persisted to `settings.ini`)* | `dlss_nr`, `dlss_nr_preset` (`B (fast)` / `A (main)` / `auto`), `dlss_nr_style` (`standard` / `natural` / `cinematic`), `dlss_nr_passes` (`1x` / `2x`), `dlss_nr_split` (`off` / `25%` / `50%` / `75%`), `dlss_nr_intensity`, `dlss_nr_local_tone`, `dlss_nr_local_structure`, `dlss_nr_auto_mask`, `dlss_nr_skin_structure`, `dlss_nr_mask_blend`, `dlss_nr_blend` (`direct` / `mix` / `ratio`, default `mix`), `dlss_nr_mix` (0.0 to 1.0, default 0.6: how much of the DLSS 5 picture `mix` and `ratio` keep), `dlss_nr_depth`, `dlss_nr_mvec` |
| **Hotkeys** | **`F11`** toggles DLSS 5 On/Off live; **`Ctrl+F11`** toggles the 50% split-screen A/B comparator (left = original, right = DLSS 5) |
| **`dlss5.ini`** *(beside `settings.ini`)* | Auto-generated on first enable and hot-reloaded every ~1 second on save; accepts arbitrary floats (`intensity`, `local_tone`, `local_structure`, `mix_amount`, `mvec_scale_x/y`, `hud_delta_gain`, `compare_split`), `color_format = fp16\|rgba8`, `control_mask_rgb`, and one-shot `force_rebuild = 1` / `force_reset = 1` |
| **`F9` Perf Overlay** | Displays active preset/style/intensity, real GPU timestamp timing (`eval/total ms`), and live sparse-grid mean pixel delta (`d=X.XX%`) |

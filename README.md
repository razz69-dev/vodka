# Whiskey 0.1.2

**Windows x64 · NVIDIA RTX · Direct3D 12**  
Created by [@frizzynero on X](https://x.com/frizzynero)  
Credit goes to Skuza and Vodka for the foundation.

Whiskey is a Windows compatibility layer for the Xbox Series platform. The Bourbon launcher lets you choose a game folder, install runtimes, prepare shaders, edit controls and manage graphics settings. Whiskey 0.1.2 uses the [VODKA v0.7.1 engine](https://github.com/skuza-oss/vodka/releases/tag/v0.7.1).

**Bring your own legally obtained game files.** This independent project includes no game installation, saves, shader cache or proprietary runtime downloads. It has no affiliation with the publisher or platform holder.

**[Download for Windows x64](https://github.com/nerofrizzy/Whiskey/releases/latest/download/whiskey-win64.zip)** · [Releases](https://github.com/nerofrizzy/Whiskey/releases) · [Report an issue](https://github.com/nerofrizzy/Whiskey/issues)

## What’s new in 0.1.2

- Updated the engine foundation to [VODKA v0.7.1](https://github.com/skuza-oss/vodka/releases/tag/v0.7.1) while preserving Whiskey's Bourbon launcher, isolated settings, and signed GitHub Releases updater. Credit goes to Skuza and VODKA for the foundation.
- Fixed flickering and color-stippling on store doors, metal panels, and reflective surfaces (`AliasPolicy` `R11G11B10_FLOAT` isolation on both placed and tiled alias pools, `ACCESS_COMMON` barrier preservation, DLSS bias mask, and full-res reflection temporal resolve updates).
- Fixed colorful neon-green and orange-red edge artifacts at night along shorelines, docks, water, and islands (`CS_TemporalResolve2_Water` guards + zero-clearing discarded pooled `R11G11B10_FLOAT` RT/UAV targets).
- Smoother open-world traversal, shoreline/street transitions, driving, and close-up hair/shadow rendering via default first-visit pipeline prewarming, reusable VRAM slab ranges for small buffer copies, Wave32 wave-local shadow-mask bodies, and 128 KiB fed graphics/window heap alignment padding.
- Retains **PC Setup** link to optional [Spotify Radio v2.0.1](https://github.com/alexguale0508/LARP-SpotifyRadio/releases/tag/v2.0.1) (requires separate installation; compatibility unverified).

## Engine highlights

- Built on the [VODKA v0.7.1](https://github.com/skuza-oss/vodka/releases/tag/v0.7.1) engine with full hardware ray tracing and Direct3D 12 support for NVIDIA RTX GPUs.
- Direct GPU resource bindings (`.cbvs`, `.srvs`, `.tsrvs`, `.tuavs`) and NVIDIA-tuned shader translation with verified replacement shaders.
- Overlapping graphics and compute execution with VRAM alias pooling and residency management.

## Start playing

1. Download **whiskey-win64.zip** and **SHA256SUMS.txt** from the same release. Compare the ZIP's SHA-256 with the matching entry before extraction.
2. Extract everything into a writable folder outside your game installation. Keep both executables, the shader folder and the support files together.
3. Open **whiskey-launcher.exe**. Select your game folder in **Settings → Game & Paths**. Check the data and cache locations before playing. Back up an existing profile before switching builds.
4. Install Direct3D 12 Agility and SDL3 through the runtime manager. Leave free space for the shader and pipeline caches. Initial preparation can take several minutes. If the cache drive fills up, exit and free space before trying again.
5. Choose a console preset and resolution, then select **Play**. Use **F9** for performance and **F10** for the in-game menu.

Use Windows 10 or 11 x64, a CPU with x86-64-v3 support, Microsoft Edge WebView2 and an NVIDIA RTX GPU with a compatible driver. The renderer needs Direct3D 12, Shader Model 6.6, Resource Binding Tier 3, 32-lane waves and DXR for hardware ray tracing.

## Known issues

- Frame rate can dip during firefights.
- The first transition into the open world can still hitch. Keep space free for shader preparation.

## Updates

Whiskey checks [GitHub Releases](https://github.com/nerofrizzy/Whiskey/releases) at startup. Choose **Update & Restart** when prompted or enable **Automatic updates** under **Settings → Game & Paths** to install while idle. The launcher verifies the publisher signature on the versioned manifest and the SHA-256 of the downloaded ZIP. Windows executables are not Authenticode signed. Keep both executables together.

If reporting a problem, include the scene, camera movement, GPU, driver, settings and whether the shader cache was warm. Remove local paths and personal information from logs.

## Downloads and development

- **whiskey-win64.zip** contains the launcher, engine and replacement shaders.
- **whiskey-source.zip** contains the corresponding buildable source and dependency locks.

```powershell
Get-FileHash -Algorithm SHA256 .\whiskey-win64.zip
```

## Build from source

Use a short checkout path. Install Rust via rustup, Visual Studio Build Tools with the C++ x64 workload, a Windows SDK with x64 DXC, Git, Node.js, pnpm and WebView2. See `rust-toolchain.toml` for the pinned Rust toolchain. The reference build used DXC from Windows SDK 10.0.26100.0. Set the DXC environment variable to select that compiler explicitly.

The packaging script uses a clean Git commit for the build ID. If starting from an extracted ZIP, initialize a repository first.

```powershell
git init -b main
git add --all
git -c user.name=Builder -c user.email=builder@localhost commit -m "Import Whiskey 0.1.2"
```

From a clean checkout run the following command.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\build-release.ps1
```

Find the Windows package in `dist`. Builds use a fresh identifier each time. Official updates use the pinned public key in the launcher and the nerofrizzy/Whiskey repository. The publisher signs the ZIP digests using scripts/sign-release.ps1. Forks must use their own repository, key pair and signing manifest.

## Project history

The native UHD lighting dispatch correction and the stable renderer carry over from the playtest build. Historical version labels in third-party notices and research records refer to the projects or experiments that used them.

## License and credits

Whiskey is licensed under **GPL-3.0-or-later**. Third-party source retains its upstream notices. Publish each binary release alongside equivalent access to the complete corresponding source for that exact build at no additional charge, including its build scripts, shader sources, and launcher sources when applicable. See [LICENSE](LICENSE) and [GPLv3 section 6](https://www.gnu.org/licenses/gpl-3.0.html#section6).

- **VIctory**, by Marvisak and contributors, provides the original Xbox Series compatibility layer. [VIctory](https://github.com/Marvisak/VIctory).
- **XCL**, by ivall and contributors, served as a reference for title behavior. The resulting fixes were written in VIctory's code. [XCL](https://github.com/ivall/xcl).
- **Darner**, by TrustNo1 and contributors, provided mouse and keyboard bindings, 1:1 mouse look, map and menu hooks, and post-processing shader/hook strips (`depth_of_field`, `vignette`, `aim_vignette`, `dark_edges`, originally by way of VIda and ZiZc3's VI-Patch) ported from `v2026.12.04.01`. Darner also provided the benchmark baseline. [Darner](https://git.gtahub.st/TrustNo1/Darner).
- **larp (CNF build)** and its contributors provided the source base for VODKA. [CNF-larp-GTA-6](https://github.com/roystonfernz21/CNF-larp-GTA-6).
- **Community Enhanced larp** (`gamingwithhomie/larp`) and its contributors provided several ported correctness, stability, performance, and screen-effect toggles (save recovery, indirect-record validation, BC7 dictionary decoding, GPU buffer sync/readback, `Wait32BitValueX` mask, Chapter 1 hang fix, upload deduplication, VRAM/RT/query optimizations, and PR #591 screen-effect wiring). [gamingwithhomie/larp](https://github.com/gamingwithhomie/larp).
- **VI-Ultrawide**, by outcome, provides ultrawide and any-resolution support with a scaled HUD (v0.1.9, built in as `crates/larp-ultrawide`). [outcome/VI-Ultrawide](https://github.com/outcome/VI-Ultrawide).
- **Universal MFG-Unlocker** (`dashdogy/MFG-Unlocker`), downloaded on demand with pinned SHA-256 verification by the launcher and `scripts/get-runtimes.ps1`, unlocks native Streamline DLSS Frame Generation on RTX 20/30/40 GPUs. [dashdogy/MFG-Unlocker](https://github.com/dashdogy/MFG-Unlocker).
- **OceanDrive**, by SpaYco and contributors (GPL-3.0), provided async depth-tested geometry / depth-only / shadow / quad-mask PSO compilation, slow PSO stall diagnostics, Series S native TAAU upscaler fallback, and automatic NVIDIA shader-heap profile setup. [OceanDrive](https://oceanport.site/SpaYco/OceanDrive).
- **Upstream `larpcity/larp`** contributors (GPL-3.0-or-later) provided dozens of ported CPU/GPU/DXR/shader/correctness improvements integrated across `v0.3.0`–`v0.4.0` (including `#930`, `#1017`, `#1092`, `#1127`, `#1140`, `#1400`, `#1403`, `#1418`, `#1432`, `#1436`, `#1437`, `#1444`, `#1447`, `#1459`, `#1465`, `#1477`, `#1526`, `#1549`, `#1585`, `#1640`, `#1679`, `#1684`, `#1700`, `#1712`, `#1713`, `#1716`, `#1717`, `#1719`, `#1735`, `#1755`, `#1769`, `#1774`, `#1818`, `#1820`, `#1837`, `#1860`, `#1864`, `#1874`, `#1965`, `#2458`, `#3096`, `#3121`, `#3145`, `#3251`, `#3531`). [larpcity/larp](https://github.com/larpcity/larp).
- **GIMZZY** (`GimzzyLarpSrcV3.0.0`, GPL-3.0-or-later) provided the audio crackling fix suite (MMCSS `"Pro Audio"` + `THREAD_PRIORITY_TIME_CRITICAL`, x86_64 MXCSR FTZ+DAZ denormal flushing, 60 ms XMA decoded-ahead lead buffer, pooled XMA/Opus buffers, non-blocking refill, 50 ms dry-hold), RAM/VRAM leak & settle-hitch cures (`drivercache` NVIDIA DXCache working-set trimmer, `sweepfree`, `cardwait`, placed-view shape ring & descriptor normalization), GPU overlap/RT improvements (`sendprep`, `placeline`, `cullfirst`, `LARP_RT_FAST_TRACE`), and `larp-shader` passes (`meshexact`, `interphigh`, `f16native`).
- **DropItLikeItsHot** (`RicerBoy/DropItLikeItsHot`, GPL-3.0-or-later), **MiniXS** (`Androtim/MiniXS`, GPL-3.0-or-later), and **Boxon** (`CaullenOmdahl/Boxon`, GPL-3.0-or-later) provided `LARP_FILLED_LEVELS` (`#764`), the `descriptor::remake` / `with_host_or_pending` fixes (`#469`/`#471`), 64-way address-striped `watch.rs` + 4 KiB dirty tracking + 2 MiB `cold_skip` + hybrid `frame.rs` spin-sleep + dynamic MMCSS `"Games"` worker boost (`MiniXS #482`).

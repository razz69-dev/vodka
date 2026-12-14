# Whiskey changelog

## 0.1.2

- Fixed flickering and color-stippling artifacts on glossy store doors, metal frames, and reflective surfaces under DLSS/tiled aliasing (`AliasPolicy` `R11G11B10_FLOAT` isolation on both placed and tiled alias pools, `ACCESS_COMMON` barrier preservation, DLSS bias mask, and full-res reflection temporal resolve updates from VODKA v0.7.1).
- Fixed neon green and orange-red colorful edge fringes at night along shorelines, islands, docks, and water (`CS_TemporalResolve2_Water` guards + zero-clearing discarded pooled `R11G11B10_FLOAT` RT/UAV targets, PR #1596).
- Improved open-world, shoreline, close-up, and driving smoothness by prewarming 23 verified first-visit G-buffer and shoreline/street/evening pipelines by default, reusing freed VRAM slab ranges for small buffer copies (PR #1441), running `CS_GenerateShadowMasks*` bodies wave-local on NVIDIA Wave32 (PR #1850), and padding fed graphics/window alias heaps by 128 KiB for low `element=12` typed SRVs (PR #302).
- Updated the engine foundation to VODKA v0.7.1 while preserving Whiskey's native promoted shader ABI, Ada compiler optimizations, Bourbon launcher, isolated settings, and signed GitHub Releases updater.

## 0.1.1

- Fixed flickering black squares on sunlit railings, docks and foliage by preserving the shadow flags for each tile.
- Updated the engine to the VODKA v0.7.0 foundation while retaining Whiskey’s launcher and signed updates.
- Kept translated shaders available on disk write failures, corrected masked pipeline fallback and expanded pipeline preloading.
- Added a link to [Spotify Radio v2.0.1](https://github.com/alexguale0508/LARP-SpotifyRadio/releases/tag/v2.0.1) in PC Setup. This optional add-on is distributed separately.

## 0.1.0

- Verify new releases against the publisher key and archive checksum before installation.
- First Whiskey preview for Windows x64 with the Bourbon launcher and @frizzynero creator credit.
- Includes the native UHD lighting dispatch correction, shader replacement set and hardware ray tracing support from the playtested renderer.
- The release ships source and a separate archive of performance research. Frame drops in gunfights and texture flicker near trees remain open.

Earlier version numbers belong to the upstream project. See the historical changelog in the research archive.

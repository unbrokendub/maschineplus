# Terminus performance and reliability audit

The largest avoidable costs were in the bitmap overlay. The theme keeps NI's page model, control handlers, vector selection and native meter logic. It reads native state and uses one widget per cached word or per character on a cache miss. It can therefore cost more than stock on a cold page even when subsequent updates are cheap.

The local inventory resolved 62 distinct registered pages and 207 linked Lua files for the 3.7.3 export. The runtime tests below cover named paths only. No end-to-end speedup over stock has been measured on the device.

## Repeated page entry compared with 1.0.2

The page hook now waits for NI to finish its forced layout, then paints immediately before returning. BROWSER refreshes after the enclosing event has updated both bank and results. Timer updates, encoder feedback and CPU warnings remain live. The lifecycle test executes the exported Page.onShow and generated browser methods with simulated services. Across 1,000 returns, synchronous overlay calls dropped from three to one per BROWSER return and from two to one per browser, bank or results database notification. The instrument and effect selector also dropped from two synchronous paints to one per return. Separate events can still cause separate paints.

The build packs 734 exact text and color pairs into 14 extra strips. They add 44,861 bytes with the tested zlib encoder and 2,291,200 bytes of raw RGBA pixels before any renderer overhead. The build verifies each row against the original glyph strips. User-defined names that miss the lookup use individual glyphs. The same widget can switch between word and character frames.

| Simulated subset | Widgets created on first draw, 1.0.2 → current | First-draw writes, 1.0.2 → current |
| --- | ---: | ---: |
| IDEAS, 8 × 8 default pattern names | 712 → 144 | 4,275 → 867 |
| MIXER, 8 group and 8 sound names, values at −2.2 dB | 240 → 112 | 1,488 → 720 |
| PLUG-IN, info bar and 8 identical Pitch parameters | 104 → 51 | 654 → 336 |
| BROWSER, synthetic uncached tag names | 293 → 293 | 1,758 → 1,758 |

Both builds already reuse widgets after warm-up. These counts describe the size of the simulated widget tree and initial setup work. They do not measure switch latency. Unchanged IDEAS, MIXER and PLUG-IN updates performed zero writes on both builds. A one-digit change still required one write. Warm Lua times were similar. Repeating the fixed 100,000-update stress workload retained 652 simulated labels compared with 1,401 in 1.0.2. Neither run showed retained heap growth after full collection.

## Hardware trace on 3.7.3

The player reported no perceptible change in page-switch speed relative to 1.0.2. A separate diagnostic session on the updated theme recorded 51 page entries. Removing the first entry for each of the 14 page classes left 37 returns. Application log timestamps have 1 ms resolution. Consecutive calibration messages were 0–1 ms apart. Screenshots were disabled during the timing interval.

| Page | Returns | Page.onShow range | Final synchronous UD816.update range |
| --- | ---: | ---: | ---: |
| Control (PLUG-IN / CHANNEL) | 6 | 43–50 ms | 0–1 ms |
| BROWSER | 3 | 30–33 ms | 0–1 ms |
| PATTERN | 7 | 2–3 ms | 0–1 ms |
| MIXER | 8 | 0–3 ms | 0–1 ms |

Across all 37 returns the final pass fell in the same millisecond as its start 19 times and the next millisecond 18 times. A zero here means both log messages shared a timestamp. Page.onShow includes selecting the root bar and a forced screen update, including theme hooks executed inside those methods. The final pass only measures the separate Lua overlay callback. The first entry after reload took 160 + 3 ms for Control and 170 + 4 ms for BROWSER.

This trace has no stock baseline. It excludes time before the page hook, deferred layout, rasterization, compositing and physical display updates. The next comparison should separate `setTop`, forced vector refreshes and `updateRightDisplay` on the same project in stock and themed configurations. The interval to the next controller timer cannot identify when the first pixels changed.

The hardware test also caught a blank module title after leaving GROOVE via another page. The control page now restores the plug-in pane before releasing the shared editor. The return to PLUG-IN was verified on the device.

## Earlier measurements

The baseline is Terminus at `7597bcd`. Each value is the median of five batches of 500 calls after warm-up, measured with `os.clock()` on macOS and Lua 5.5.1. Widgets, models and native calls are simulated. Each batch exercises the listed subset of the page. Timing excludes device I/O, native text processing, graphics composition, display scanout and audio work.

| Lua workload | Baseline µs/update | Revised µs/update | Temporary bytes/update, before → after |
| --- | ---: | ---: | ---: |
| BROWSER, 300 tags, idle | 139.97 | 1.59 | 79,448 → 3 |
| BROWSER, tag selection moves within one model | 147.70 | 25.09 | 79,456 → 16 |
| BROWSER, database invalidated on every update | 147.52 | 95.30 | 79,456 → 6 |
| IDEAS, 8 groups × 8 patterns and 8 scenes | 65.92 | 41.86 | 7,754 → 6 |
| MIXER, 8 sounds and 8 group headers | 42.66 | 15.25 | 209 → 3 |
| MIXER, one volume changes and the sound vector reloads | 43.64 | 24.10 | 210 → 3 |
| PLUG-IN, info bar and 8 parameters | 20.19 | 15.76 | 510 → 3 |

Temporary allocation is estimated from Lua heap growth across 100 additional updates with collection paused. It includes harness noise. The mixer test simulates vector invalidation and excludes NI's own load callback. The tag scroll case assumes no database notification. Real browsing can trigger multiple callbacks in one frame.

## Findings and changes

- **BROWSER** rebuilt the full tag layout on every tick. Cache geometry until the database, file type, group range or counts change. Recheck selection and touch focus each time. Use binary search for the first visible row. An idle test now does zero tag-name reads and zero GUI writes.
- **Tag memory** grew with the longest word ever seen in each position. Moving a 56-character name through 121 positions among one-character tags created 6,448 simulated labels including markers. The same test now creates 228. Free cells stay with the same parent and can be used by any tag. The bound is two 7 × 56 viewports plus five markers.
- **IDEAS** created per-cell tables every tick. Reuse bounded buffers and keep reading the live model so edits, mute and bank changes remain visible. Unsupported layouts use native text.
- **MIXER** reprocessed all names even when only the meters changed. Reuse headers until the vector loads items or changes bank. Keep value and peak updates live.
- **PLUG-IN** repeatedly asked NI's picture manager for dimensions across the chain. Retain dimensions for internal modules by position, ID and display name. Remeasure hosted modules on every layout. Current builds also reuse internal dimensions on forced page entry. A simulated 1,000 focus changes required no additional internal picture lookups by the theme. NI can still request pictures independently.
- **Timer order** previously read values before NI's base timer updated them. The overlay now resolves the active subpage after that callback. The synchronous page-entry and CPU warning paths remain in place.
- **CPU indicator** was the one direct stock comparison. The exported and patched `updateCPUMeter` methods were run separately against mock controls. With a constant sampled value and alternating overload warning, the stock method made four widget writes per call. The revised method averaged 0.067, preserving the 60-call sample interval. The isolated method took 0.23 versus 0.09 µs per call over five batches of 60,000. This excludes the bitmap callback. A separate 30,000-step trace with changing levels, forced updates and visibility changes matched stock at every step.
- **Recovery** previously depended on every cleanup call succeeding. Isolate failed components, hide partial glyphs and restore native controls independently. A failed component may stay native until the next hardware script reload.
- **SD resources** fell from 1,790,724 to 38,001 bytes for 42 PNGs in the earlier audit. The decoded pixels are identical. If the local zlib produces an unknown stream, the installer selects the verified portable encoding. Decoded texture memory is unchanged.

## Reproduce locally

Follow the offline setup in [AGENTS.md](AGENTS.md). Use the same Lua binary for both revisions. Keep assembled files inside the ignored `state` directory.

```sh
python3 deploy.py build --stock "$stock"
lua test_render.lua
lua test_dynamic.lua
lua test_dialogs.lua
lua test_words.lua
lua test_switch.lua "$stock"
lua benchmark.lua "$stock" '' stress
python3 test_install.py "$stock"
python3 test_record.py
```

For a baseline comparison, use a separate checkout of the baseline revision to run its offline build with the same export. Supply a fixture directory containing the old `state/release/` copied as `release/`. Run the current harness with `lua benchmark.lua "$stock" /path/to/fixture`. For the 1.0.2 lifecycle baseline run `lua test_switch.lua "$stock" /path/to/fixture/release`. Do not copy exported scripts into Git.

The stress run cycles through tags, IDEAS, MIXER and PLUG-IN. It checks for new labels and retained heap growth after warm-up. This tests a fixed set of pages. It cannot detect native memory leaks. Expected errors prefixed with “simulated stale widget” in the dynamic tests exercise recovery.

## Device acceptance

Use the same saved test project, firmware, audio settings, playback state and background library scan state for stock and theme. Keep unrelated customizations identical. Alternate the order and separate cold opens from repeated opens. Disable screenshot polling and log streaming during timing runs.

1. Film the control and both displays together at a known frame rate. Measure from the same physical action to the first correct frame and to the final stable frame. Compare the median and 95th percentile of at least 30 repeats per scenario. Report frame quantization.
2. Check fast reversals in BROWSER, tag changes with equal result counts, PLUG-IN focus and bypass, MIXER volume and pan under playback, and dense IDEAS bank changes. Look for wrong selection, missing or overlapping labels, delayed values, old-font flashes and audible interruptions.
3. Run a longer playback session with repeated switches. Check for rising memory, new audio dropouts and unexpected native fallbacks. Observe CPU warnings only if they occur naturally. Re-enable diagnostic capture separately.
4. Keep stock as the reference until measurements show an improvement. Do not infer input latency or audio stability from screenshot intervals or the CPU percentage alone.

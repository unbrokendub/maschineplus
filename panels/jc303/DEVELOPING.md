# JC-303 for Maschine+

An independent headless port of the [midilab JC-303 v0.14.1](https://github.com/midilab/jc303/tree/v0.14.1) synthesis engine for standalone Maschine+ 3.7.3. The VST3 uses the upstream Open303 DSP, a dedicated single-component VST3 adapter and a dual-display editor for the existing CreativeCave PanelPage framework. It has a distinct class ID and its own parameter state. Desktop JC-303 presets and projects are not interchangeable with this port.

## Version 0.1.1

The vendor and instrument both read **JC-303**. The VST3 class ID and parameter IDs are unchanged. CUTOFF spans 40–2394 Hz logarithmically, with the original 820 Hz default. Try a low C with CUTOFF at 80–150 Hz, low ENV MOD and moderate resonance. The first two filters retain their original 200 Hz modulation floor above the old 314 Hz knob minimum. Below it the floor falls smoothly to 20 Hz. Envelope and accent can move the instantaneous filter frequency away from the displayed knob value.

The plug-in translates saved 0.1.0 cutoff values to the new range in Hz when loading its own state. Host automation stored as normalized positions can change sound. Keep a copy of older projects before saving them again. Version 0.1.0 cannot read 0.1.1 state.

## Play

Select **Instrument → VST3 → JC-303 → JC-303** in a Sound slot. Play or record notes with Maschine. Overlap notes for legato slides and use velocity 100 or above for accents by default. Start with **WAVE** at zero for saw and turn it up to blend in the square. **ACCENT** changes the intensity of accented notes. The threshold is on the LFO page.

Press **PLUG-IN → B4 PANEL**. B1 returns to PLUG-IN. B2–B5 select the following banks. The eight column positions correspond to the encoders. The red trace illustrates a control setting, without sampling audio.

| Button | Page | Encoders 1–4 | Encoders 5–8 |
| --- | --- | --- | --- |
| B2 | Synth | Wave, tuning, cutoff, resonance | Env mod, decay, accent, volume |
| B3 | Mod | Attack, slide, amp decay, accent decay | Accent sweep, sub level, sub blend, reverse |
| B4 | Filter | Model, morph, drive, FM | Bass compensation, resonance trim, feedback HPF, square model |
| B5 | LFO | Shape, rate, destination, depth | Phase, key sync, contour, accent threshold |

The filter starts on TeeBee. Try Diode to explore morph, drive and resonance trim. Some controls depend on the filter model. LFO phase applies in key-sync mode. The instrument is monophonic with a stereo output. Maschine handles note sequencing. The desktop editor, internal step sequencer, GuitarML stage, extra oscillator engines and full modulation matrix are outside this port. Parameter automation is applied at block boundaries. Note events use sample offsets.

## Install and restore

Build first or use the prepared local workspace. The Mac needs Python 3.9+, OpenSSH and luac. Enable Custom VSTs, Custom Resources, MCP Server and SSH Access. The installer expects a working multi-instrument PanelPage framework with B4 support. Save the project, stop transport and close dialogs. For updates, unload all JC-303 instances by opening an empty project and use the original installation folder.

1. Run `python3 device.py install` on the Mac. Enter the SSH password only in the local prompt. The installer verifies the ELF, only upgrades a different binary if it matches this folder’s installation record, merges into the current SD scripts and keeps backups in `state/backup/`. Updates retain a copy of the previous binary in state/ and skip rewriting identical panel resources. Use `--no-capture` to skip the 150-second local display capture. Release launchers already set this option.
2. On Maschine+ select **Settings → System → Advanced → Custom VSTs → RESCAN**. If LIST shows JC-303 but the vendor menu is stale, save your work, reload Custom Resources and reopen the menu. This rebuilds the Lua vendor cache. Load the instrument and open the panel. Keep the local backup and `state/instrument.json` for removal.
3. To restore, unload JC-303 and save a project without it. Run `python3 device.py restore` and rescan. A previously existing identical binary stays in place. Restore the newest panel first when multiple panels share scripts.

The plug-in alone also works with ordinary host controls. Its bundle goes in `Native Instruments/VST/` on the SD card. Avoid copying another machine's panel scripts over a customized installation.

## Build and tests

Run from this directory. The cross-build uses Zig 0.14.1 and targets baseline x86-64 Linux, glibc 2.35. The host checks use clang++, Node.js, Lua, luac and Python. Git fetches pinned source revisions. Install Zig on PATH or run `python3 -m pip install --target state/toolchain ziglang==0.14.1`.

```sh
python3 build.py
python3 panel.py
lua test.lua
python3 test_device.py
ffmpeg -f f32le -ar 48000 -ac 1 -i state/demo.f32 -c:a pcm_s16le state/JC-303-demo.wav
```

For panel tests, pass the path to a compatible Custom/3.7.3 export as the argument to `panel.py`. The default matches the sibling CoreFM project. The network installer reads the live export. Generated files, local backups, downloaded code and screenshots stay in the ignored `state/` tree. Only run Lua tests on trusted input. The output is `state/JC-303.vst3/Contents/x86_64-linux/JC-303.so`. The host test exercises the same C++ source natively, including note timing, release, state and parameter strings at three sample rates. The demo renders 64 steps at 120 BPM. It is not a recording of Maschine+.

## Source and notices

The port uses Robin Schmidt's Open303 and the additional JC-303 DSP by midilab and contributors, including David Lowenfels. The build patches a math symbol collision, extends the cutoff range in Open303 and its two ladder filters, and replaces dynamic note-list allocation with storage for 128 MIDI pitches. See [build.py](build.py) for exact revisions and modifications. The new VST3 adapter is AGPL-3.0-or-later. See [licenses](licenses/) for the upstream GPL, AGPL, MIT and BSD terms and attributions. The VST3 interface headers are from Steinberg Media Technologies GmbH. The math approximation library is from Chowdhury DSP. Display text uses [Terminus](../../themes/terminus-8x16/src/OFL.txt) by Dimitar Toshkov Zhekov under SIL OFL 1.1. The repository excludes assembled device files. Include corresponding source and all applicable notices with any binary distribution.

## Packaging

After building the instrument, artwork and WAV, run `python3 package_local.py`. To rebuild the VST3 from the release ZIP, copy the three directories inside `sources/` to `panels/jc303/state/` and run `python3 build.py --local-sources` from `panels/jc303/` with Zig 0.14.1 on PATH. The VST3 class ID belongs to this port. The source revisions are pinned in `build.py`.

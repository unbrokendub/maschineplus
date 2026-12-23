# CoreFM panel

A dual-display editor for CoreFM Audio's CoreFM v1.1 VST3 on standalone Maschine+ 3.7.3. It extends an existing multi-instrument PanelPage installation. It includes a slot thumbnail, browser artwork and both compact and wide PLUG-IN views. The instrument itself must already be installed.

Load CoreFM in PLUG-IN and press **B4 PANEL**. Press **B1 BACK** to exit. Maschine owns parameter changes, automation, page focus and undo. The panel reads names, values and normalized positions from the current host page.

| Button | Page | Control driving the illustration |
| --- | --- | --- |
| B2 | FM CORE | 8 · Feedback |
| B3 | FM ENV | 4 · A decay |
| B4 | FM ADV+ | 6 · Drift |
| B5 | FILTER | 2 · Frequency |
| B6 | AMP/VOX | 1 · Attack |
| B7 | LFO | 1 · LFO 1 speed |
| B8 | MOD+ | 2 · Width |

The trace above the right-hand controls illustrates one normalized parameter. It does not sample audio or measure the filter response. Each display uses a 480×237 panel below the standard 35-pixel button row. The 64-frame knob strip is shared across all 56 controls. Bitmap labels reuse their cells. Long names and values are compacted to 14 and 12 characters respectively.

## Build and verify

Use Node.js 18+, Python 3.9+, Lua and luac. No additional packages are needed. Run from this directory. The default local export path is defined by `MIRROR` in `assemble.py`. For an offline build, pass the path to the exported Custom/3.7.3 directory as the first argument.

```sh
python3 assemble.py
lua test.lua
python3 test_install.py
```

The build requires the existing PanelPage framework with its JN-106 artwork resolver and wide instrument support. A stock export alone lacks this framework. If the optional CoreFM v1.1 B1–B7 selector is present, the installer recognizes its exact marked block by SHA-256 and detaches it so B4 can open PANEL. Restore reinstates the original selector. Unknown CoreFM hooks stop installation. The builder checks the patch points. It writes only to the ignored `state/` directory. The generated examples in `state/CoreFM-All.png` use simulated values and a representative header. The device supplies its own header and parameter data.

## Installation and recovery

The network installer uses the generated artwork, local `luac` and the sibling Terminus deployment utilities. Keep `state/backup/` intact until you restore. Enable Custom Resources, MCP Server and SSH Access. Save the project, stop playback and close any open dialogs. Run `python3 install.py install` on the Mac. Enter any SSH password only in the local prompt. On first install it reads the four shared files from the SD card and merges the panel into that version. It parses the merged Lua scripts locally without running them, backs up the exact originals, rechecks their hashes after staging and verifies the installed files before reloading the UI. Each session keeps its inputs and build output under the ignored `state/` directory on the Mac. New graphics live under `pictures/Maschine/HW/MH1071/CoreFM/`. Use `--no-capture` to skip the 90-second local display capture. Release launchers already set this option.

To remove the panel run `python3 install.py restore` from the same directory. This restores the verified shared files and removes the registered CoreFM artwork. The installer refuses unknown file changes. Keep the VST3 and other panel resources in place.

## Credits

The renderer uses [Terminus regular 8×16](../../themes/terminus-8x16/src/ter-u16n.bdf), copyright 2020 Dimitar Toshkov Zhekov, under the [SIL Open Font License 1.1](../../themes/terminus-8x16/src/OFL.txt). Preserve the license and attribution with redistributed font assets. This panel package excludes the CoreFM plug-in, device exports and display captures.

## Packaging

After generating the artwork, run `python3 package_panel.py`. The output in `state/` includes the panel and installer only.

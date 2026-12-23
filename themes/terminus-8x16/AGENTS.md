# Agent guide for Terminus 8×16

Work from this directory. The target is a standalone Maschine+ running 3.7.3. The build uses the owner's export. The network installer requires Python 3.9+, OpenSSH and local network access. Keep the system partitions and built-in resources unchanged.

## SD card edition

For a manual installation, point users to the named ZIP on the [release page](https://github.com/unbrokendub/maschineplus/releases/tag/terminus-8x16-v1.0.2) and [SD-INSTALL.txt](SD-INSTALL.txt). This route requires no Python or device network access. The network instructions below apply only to the optional installer.

## Before connecting

1. Match the user's request to an operation. Use `check` for inspection. Run install or restore only when requested. Publishing a repository update does not require changing the device.
2. Make sure important work is saved. The owner needs to enable Custom Resources, run EXPORT for 3.7.3, and enable MCP Server and SSH Access under ADVANCED. See the [user guide](README.md).
3. Run commands on a computer that can resolve `maschine-plus.local`. MCP uses `http://maschine-plus.local:3019/mcp` and SSH uses `root@maschine-plus.local`. Let the owner verify an unfamiliar SSH host key and enter any password in their local SSH prompt. Do not request passwords in chat. If interactive SSH is unavailable, the macOS owner can double-click the relevant launcher in this directory.
4. Check the target. Investigate failures before writing.

```sh
python3 deploy.py check
```

This checks standalone mode, software version, hostname, exported resource hashes from `inputs.json` and existing overrides against `versions.json`. It does not modify resources. The device resource root is `/run/media/mmcblk0p1/Native Instruments/Maschine Resources`.

## Install or update

```sh
python3 deploy.py install
```

The installer checks transport, dialogs and the project modification flag before writing. It waits up to three minutes for the owner to stop the transport or dismiss a dialog. If the project has unsaved changes, ask the owner to save it. Do not switch projects, stop recording or bypass the guard automatically.

The build reads 42 verified files from Built-in/3.7.3 into a temporary directory. The installer verifies 77 outputs, stages them on the SD card, checks for conflicts again, replaces corresponding files under Custom/3.7.3 and calls `reload_hardware_scripts`. A fallback transfer mode works without tar or base64 on the device.

Leave unknown hashes untouched and report the exact path. Never add third-party overrides to the trusted file list. If the reload fails after writing, distinguish a completed SD update from a missing MCP confirmation. The owner can press ADVANCED → Custom Resources → RELOAD. If power was interrupted, preserve `.ud816-stage` until the previous files and backup have been reviewed.

## Verify the result

Run `python3 deploy.py check` to recheck compatibility. A passing check alone does not establish that the theme is active. With the owner's agreement, run `python3 record.py` to capture both displays for 150 seconds. Keep project data private. Have the owner demonstrate the following states without loading other projects.

- First entry into PATTERN and SCENE, IDEAS with a pattern, SHIFT and SONG.
- BROWSER with short and long types, a product change, scrolling and SET ★.
- FILE → RECENT and PLUG-IN in both directions. Check instrument format, ENGINE, bypass, the final add slot and chains longer than two plug-ins. Check the status text during naturally occurring CPU warnings. Do not deliberately overload the device.
- MIXER volume, pan, normal and muted scales and FX badges on a test sound. Compare bypass colors with the PLUG-IN strip.
- PLUG-IN titles on the right with short, long and hosted names. Check that the preset list stays clear and the title disappears on CHANNEL and the add slot. Visit CHANNEL → GROOVE → MIXER → PLUG-IN and confirm the large module name returns.
- FILE → SAVE AS, content type, the name prompt, both letter rows, digits, punctuation, SPACE, BACKSPACE and CANCEL. Use a disposable name. Verify the cursor at the end of long text. Do not confirm an overwrite. Avoid password screens during capture.

Images stay in `state/`. Never publish them. With ImageMagick 7 available, replace HHMMSS with the capture identifier printed by record.py.

```sh
python3 verify_pages.py HHMMSS
python3 verify_session.py HHMMSS
```

Inspect frames marked review manually. Report installation, visual evidence and untested states separately. Sampling cannot rule out momentary flashes between captures.

## Restore

When the owner requests removal or has authorized a recovery, run the following command.

```sh
python3 deploy.py restore
```

Verify the reload and return of native labels. If SSH or MCP is unavailable, use the recovery instructions in README.md. Never delete the entire Custom directory.

## Offline development

Point the commands at a local resource export. Tests use Lua 5.4+ with luac, POSIX sh, tar and sha256sum. The static inventory uses the Lua 5.5 compiler listing. These development tools are optional for installation.

```sh
resources="/path/to/Native Instruments/Maschine Resources"
stock="$resources/Built-in/3.7.3"
python3 deploy.py build --stock "$stock"
python3 test_install.py "$stock"
python3 test_package.py "$stock"
python3 test_record.py
lua test_render.lua
lua test_dynamic.lua
lua test_dialogs.lua
lua test_words.lua
lua test_switch.lua "$stock"
lua benchmark.lua "$stock" '' stress
python3 scan_ui.py "$resources"
```

See [PERFORMANCE.md](PERFORMANCE.md) for benchmark scope and the device acceptance procedure.

After source changes, use `build.build(Path(stock))` to review the resulting files. Update `versions.json` only for verified builds. Keep past release hashes for upgrade and removal. Keep `state`, `audit`, `release`, exports and local mods out of Git. Check the index for unexpected files and secrets before committing. Keep all repository content in English.

## Packaging for maintainers

Set `version` to the intended new theme version and run `python3 package_sd.py --version "$version" --stock "$stock"`. The script writes the ZIP and its checksum under ignored `state/releases/`. It assembles only the files in the approved manifest. Compare each payload file with the tested build, run the package test and verify the checksum before publication. Keep the assembled files out of Git. When the owner requests publication, attach the ZIP and checksum to a GitHub Release targeting the matching source commit. Update the versioned download links for the new release.

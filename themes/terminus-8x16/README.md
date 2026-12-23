# Terminus 8×16 for Maschine+

A regular-weight bitmap theme for both displays on Maschine+ in standalone mode. Most characters occupy an 8×16 pixel cell. The installer writes UI overrides to **Custom Resources** on the SD card. It leaves projects, samples, firmware and built-in resources unchanged.

**Compatibility** — standalone Maschine+ software 3.7.3 only. Try the theme outside a live set. For automation, see [AGENTS.md](AGENTS.md).

## Install by SD card

**[Download Terminus-8x16-v1.0.3-MaschinePlus-3.7.3.zip](https://github.com/unbrokendub/maschineplus/releases/download/terminus-8x16-v1.0.3/Terminus-8x16-v1.0.3-MaschinePlus-3.7.3.zip)** · [Release notes and checksum](https://github.com/unbrokendub/maschineplus/releases/tag/terminus-8x16-v1.0.3)

This ready-to-copy package requires no Python, Terminal, SSH or MCP setup. Choose the named asset on the release page. GitHub's automatic source archives contain the developer tools.

1. Save your project, stop playback and recording and power down before removing the card.
2. Extract the ZIP. Copy **3.7.3** into `Native Instruments/Maschine Resources/Custom/` on the card. Create missing parent folders. **If 3.7.3 already exists, back it up off the card first.** See [SD-INSTALL.txt](SD-INSTALL.txt) for merging other mods safely.
3. Check that `Scripts`, `pictures` and `stylesheets` are directly inside `Custom/3.7.3/`. Leave `Built-in` untouched.
4. Eject the card, insert it into Maschine+, power on, enable **ADVANCED → Custom Resources** and press **RELOAD**.

To revert, disable Custom Resources or restore your previous folder with the device powered off. Disabling Custom Resources affects other mods. The [SD guide](SD-INSTALL.txt) covers removal after a merge.

## Optional network installer

Use this alternative to build from a matching [resource export](inputs.json) and check for conflicting overrides automatically.

### Prepare the device

1. Save your project, stop recording and playback, and close open dialogs. If you already use custom resources, back up `Native Instruments/Maschine Resources/Custom` from the SD card.
2. Connect your Mac and Maschine+ to the same trusted network. You need [Python 3.9 or later](https://www.python.org/downloads/macos/) and the system SSH client. No extra Python packages are needed.
3. On Maschine+, open **ADVANCED**, enable **Custom Resources**, select **EXPORT** and wait for it to finish. This creates `Native Instruments/Maschine Resources/Built-in/3.7.3` on the SD card. If you already exported this version, run the check below first.
4. In **ADVANCED**, enable **MCP Server** and **SSH Access**. Keep the password shown by the device private. Enter it only at the SSH prompt on your own computer. The installer expects `root@maschine-plus.local` and `http://maschine-plus.local:3019/mcp`.
5. [Download the ZIP](https://github.com/unbrokendub/maschineplus/archive/refs/heads/main.zip), extract it and open `themes/terminus-8x16`. Keep the files together.

### Install on macOS

1. Double-click **Check-Maschine.command**. If SSH asks you to trust a host key, first verify that the host is your Maschine+. This checks the software version, the resource export and potential conflicts with existing overrides.
2. Double-click **Install-Terminus.command**. Leave the window open until it says “Terminus installed.” The installer reads 42 original files, builds 77 theme files locally, writes them to `Native Instruments/Maschine Resources/Custom/3.7.3` and requests a UI reload via MCP. Keep the SD card inserted throughout the operation. If recording, playback or a dialog is active, the installer waits up to three minutes and resumes when you clear the reported condition. It never presses STOP or dismisses a dialog for you.
3. Open PATTERN and SCENE. In BROWSER, scroll through results, select short and long types, and hold SHIFT to see SET ★. Check FILE → RECENT, IDEAS and SONG. In PLUG-IN, scroll a chain of three or more plug-ins in both directions, open the instrument selector and try the ENGINE menu. Check MIXER volume, pan, scale numbers and FX badges on a test sound.
4. In FILE → SAVE AS, check the content selector and the name prompt. Try a few letters, SPACE and BACKSPACE. Choose CANCEL to leave without saving.
5. You can turn SSH and MCP off after testing. Leave Custom Resources enabled.

If macOS does not run the launchers from a ZIP, run these commands from the theme directory. Linux users with Python 3.9+, OpenSSH and working `.local` name resolution can use the same commands. Development testing used macOS.

```sh
python3 deploy.py check
python3 deploy.py install
```

### Network removal and diagnostics

- **Restore-Terminus.command** or `python3 deploy.py restore` removes only known theme files and requests a UI reload. Save your project first and re-enable SSH and MCP. Removal restores the stock appearance in affected areas. To return to an earlier revision of a mod, use your backup.
- If the UI misbehaves, disable **Custom Resources** under ADVANCED. This also temporarily disables other mods. If the UI is unavailable, power off before removing the SD card. Save a copy of the current Custom folder and restore your backup on a computer.
- A file conflict stops installation and identifies the path. Review it before proceeding. Never delete the whole Custom folder. If stock files differ, check the version and export. After a power failure, preserve any `.ud816-stage` directory under Maschine Resources until you have checked it for previous files.
- If the SD card was updated but the reload could not be confirmed, press **RELOAD** under Custom Resources. Check the displays before retrying installation.
- **Capture-Maschine.command** optionally records the two displays via MCP for 150 seconds. It saves frames locally under `state/`. Project names and typed characters may be visible. Avoid entering sensitive text while recording. Installation does not start a capture.

## Coverage and limits

Version 1.0.3 packs common words into 14 bitmap strips. Each matching label uses a single widget. Custom names and changing values can still use individual characters. The cache has a fixed size and never records new words. This version also removes redundant refreshes in BROWSER and the instrument selector and restores the large plug-in title after leaving GROOVE through another page.

The theme covers common headers, status text, encoder labels, selected lists and menus, settings and channel tiles, the mixer, pad labels and parts of IDEAS. The CPU overload indicator remains visible while the surrounding text uses the bitmap font. The plug-in strip uses three columns, or two for larger thumbnails and longer names. Only a subset of device states has been tested. The selected row can briefly appear blank during browser filter changes. Short transitions between captured frames can still be missed.

MIXER and PLUG-IN use compact 12×12 FX badges. The MIXER volume scales use native 6×12 Terminus digits. The 5×8 digit shapes leave two clear pixels before each tick. Tick positions and mute contrast stay unchanged. The large PLUG-IN title uses two pixels per source pixel on each axis. It replaces the logo on the right with the module name on a dark background, leaving room for the preset list. If the name needs more than three lines or contains unsupported characters, the original logo or name is shown.

The on-screen keyboard uses 8×16 glyphs inside the native selection borders. Long names scroll to show the cursor. Save prompts and confirmation dialogs use centered bitmap text when the entire message fits. Password fields keep native rendering.

Some editors, timelines, plug-in artwork and system dialogs keep the native text. IDEAS uses the native pattern labels when a bank has gaps or more than eight rows. Long names may be shortened. The bitmap set covers printable ASCII plus a separate favorite star. Unsupported strings use native text where possible.

See the [performance and reliability audit](PERFORMANCE.md) for measured Lua costs, test coverage and the on-device comparison procedure.

## Source and font

The build applies changes to a matching export. The SD release includes modified UI resources derived from Maschine+ 3.7.3. The Git tree excludes factory exports, assembled overrides and personal data. See [AGENTS.md](AGENTS.md) for offline builds and tests.

The [8×16 font](src/ter-u16n.bdf) and the [four 6×12 scale digits](tiles.py) come from Terminus Font © 2020 Dimitar Toshkov Zhekov, distributed under the [SIL Open Font License 1.1](src/OFL.txt). The favorite star is a separate icon added during the build.

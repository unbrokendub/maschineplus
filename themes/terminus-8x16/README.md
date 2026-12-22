# Terminus 8×16 for Maschine+

A regular-weight bitmap theme for both displays on Maschine+ in standalone mode. Each character occupies an 8×16 pixel cell. The installer writes UI overrides to **Custom Resources** on the SD card. It leaves projects, samples, firmware and built-in resources unchanged.

**Compatibility** — Maschine+ software 3.7.3 with an export matching [inputs.json](inputs.json). This is an experimental theme. Try it outside a live set. For automation, see [AGENTS.md](AGENTS.md).

## Prepare the device

1. Save your project, stop recording and playback, and close open dialogs. If you already use custom resources, back up `Native Instruments/Maschine Resources/Custom` from the SD card.
2. Connect your Mac and Maschine+ to the same trusted network. You need [Python 3.9 or later](https://www.python.org/downloads/macos/) and the system SSH client. No extra Python packages are needed.
3. On Maschine+, open **ADVANCED**, enable **Custom Resources**, select **EXPORT** and wait for it to finish. This creates `Native Instruments/Maschine Resources/Built-in/3.7.3` on the SD card. If you already exported this version, run the check below first.
4. In **ADVANCED**, enable **MCP Server** and **SSH Access**. Keep the password shown by the device private. Enter it only at the SSH prompt on your own computer. The installer expects `root@maschine-plus.local` and `http://maschine-plus.local:3019/mcp`.
5. [Download the ZIP](https://github.com/unbrokendub/maschineplus/archive/refs/heads/main.zip), extract it and open `themes/terminus-8x16`. Keep the files together.

## Install on macOS

1. Double-click **Check-Maschine.command**. If SSH asks you to trust a host key, first verify that the host is your Maschine+. This checks the software version, the resource export and potential conflicts with existing overrides.
2. Double-click **Install-Terminus.command**. Leave the window open until it says “Terminus installed.” The installer reads 39 original files, builds 59 theme files locally, writes them to `Native Instruments/Maschine Resources/Custom/3.7.3` and requests a UI reload via MCP. Keep the SD card inserted throughout the operation. If recording, playback or a dialog is active, the installer waits up to three minutes and resumes when you clear the reported condition. It never presses STOP or dismisses a dialog for you.
3. Open PATTERN and SCENE. In BROWSER, scroll through results, select short and long types, and hold SHIFT to see SET ★. Check FILE → RECENT, IDEAS and SONG. In PLUG-IN, scroll a chain of three or more plug-ins in both directions, open the instrument selector and try the ENGINE menu. Check MIXER volume and pan in a test project.
4. In FILE → SAVE AS, check the content selector and the name prompt. Try a few letters, SPACE and BACKSPACE. Choose CANCEL to leave without saving.
5. You can turn SSH and MCP off after testing. Leave Custom Resources enabled.

If macOS does not run the launchers from a ZIP, run these commands from the theme directory. Linux users with Python 3.9+, OpenSSH and working `.local` name resolution can use the same commands. Development testing used macOS.

```sh
python3 deploy.py check
python3 deploy.py install
```

## Remove the theme or diagnose a problem

- **Restore-Terminus.command** or `python3 deploy.py restore` removes only known theme files and requests a UI reload. Save your project first and re-enable SSH and MCP. Removal restores the stock appearance in affected areas. To return to an earlier revision of a mod, use your backup.
- If the UI misbehaves, disable **Custom Resources** under ADVANCED. This also temporarily disables other mods. If the UI is unavailable, power off before removing the SD card. Save a copy of the current Custom folder and restore your backup on a computer.
- A file conflict stops installation and identifies the path. Review it before proceeding. Never delete the whole Custom folder. If stock files differ, check the version and export. After a power failure, preserve any `.ud816-stage` directory under Maschine Resources until you have checked it for previous files.
- If the SD card was updated but the reload could not be confirmed, press **RELOAD** under Custom Resources. Check the displays before retrying installation.
- **Capture-Maschine.command** optionally records the two displays via MCP for 150 seconds. It saves frames locally under `state/`. Project names and typed characters may be visible. Avoid entering sensitive text while recording. Installation does not start a capture.

## Coverage and limits

The theme covers common headers, status text, encoder labels, selected lists and menus, settings and channel tiles, the mixer, pad labels and parts of IDEAS. The CPU overload indicator remains visible while the surrounding text uses the bitmap font. The plug-in strip uses three columns, or two for larger thumbnails and longer names. Only a subset of device states has been tested. Short transitions between captured frames can still be missed.

The on-screen keyboard uses 8×16 glyphs inside the native selection borders. Long names scroll to show the cursor. Save prompts and confirmation dialogs use centered bitmap text when the entire message fits. Password fields keep native rendering.

Some editors, timelines, plug-in artwork and system dialogs keep the native text. IDEAS uses the native pattern labels when a bank has gaps or more than eight rows. Long names may be shortened. The bitmap set covers printable ASCII plus a separate favorite star. Unsupported strings use native text where possible.

See the [performance and reliability audit](PERFORMANCE.md) for measured Lua costs, test coverage and the on-device comparison procedure.

## Source and font

The build applies changes to the owner's export. Native Instruments originals, assembled overrides and personal data are excluded from this repository. See [AGENTS.md](AGENTS.md) for offline builds and tests.

[Terminus Font](src/ter-u16n.bdf) © 2020 Dimitar Toshkov Zhekov, distributed under the [SIL Open Font License 1.1](src/OFL.txt). The favorite star is a separate icon added during the build.

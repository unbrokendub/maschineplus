# JC-303 for Maschine+

[Download JC-303 0.1.1 with the panel and source](https://github.com/unbrokendub/maschineplus/releases/download/maschine-panels-3.7.3-v1/JC-303-MaschinePlus-0.1.1.zip)

This independent Maschine+ port uses the original [JC-303](https://github.com/midilab/jc303) synthesis engine from [midilab v0.14.1](https://github.com/midilab/jc303/tree/v0.14.1). Thank you to midilab and all JC-303 contributors, Robin Schmidt for [Open303](https://github.com/RobinSchmidt/Open303), and David Lowenfels for his filter and LFO work.

![Synth page with example values](preview.png)

## Install on Maschine+ 3.7.3

The four-page editor requires the CreativeCave multi-instrument PanelPage framework with B4 PANEL. Use a Mac with Python 3.9+, OpenSSH and luac on the same network. If installing both panels, install CoreFM first.

1. Extract the ZIP. Save your project, stop playback and close dialogs. Unload JC-303 before updating.
2. In **Settings → System → Advanced**, enable **Custom VSTs**, **Custom Resources**, **MCP Server** and **SSH Access**. Open **Install-JC303.command** on the Mac.
3. Press **Custom VSTs → RESCAN**. If the vendor list is stale, reload Custom Resources or restart Maschine+.
4. Load **Instrument → VST3 → JC-303 → JC-303**. Press **PLUG-IN → B4 PANEL**. Use **B2–B5** for Synth, Mod, Filter and LFO. **B1** goes back.

**Instrument only** — Copy `panels/jc303/state/JC-303.vst3` from the ZIP into `Native Instruments/VST/` on the SD card, enable Custom VSTs and rescan. Standard controls work without PanelPage.

**Play** — Overlap notes for slides. Velocity 100 or higher triggers accents by default. Try 80–150 Hz cutoff with low Env Mod for a darker bass. Maschine patterns handle sequencing. Desktop presets and the original built-in sequencer are outside this port. Older cutoff automation may sound different.

**Remove** — Keep the extracted folder with its backups. Unload JC-303, save your project, run **Restore-JC303.command** and rescan. Remove panels in reverse installation order.

[Controls, build and source notes](DEVELOPING.md) · [Licenses](licenses/)

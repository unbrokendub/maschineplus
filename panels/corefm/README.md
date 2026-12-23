# CoreFM panel for Maschine+

[Download the CoreFM panel 0.1.0](https://github.com/unbrokendub/maschineplus/releases/download/maschine-panels-3.7.3-v1/CoreFM-Panel-MaschinePlus-0.1.0.zip)

Seven pages of controls for **CoreFM Audio CoreFM v1.1**. The download contains the editor and its artwork only. Install the CoreFM VST3 separately.

![FM Core page with example values](preview.png)

## Install on Maschine+ 3.7.3

Requires the CreativeCave multi-instrument PanelPage framework with B4 PANEL and wide artwork support. Use a Mac with Python 3.9+, OpenSSH and luac on the same network. If installing both panels, install CoreFM first.

1. Extract the ZIP. Save your project, stop playback and close dialogs.
2. Under **Settings → System → Advanced**, enable **Custom Resources**, **MCP Server** and **SSH Access**. Keep **Custom VSTs** enabled.
3. Open **Install-CoreFM.command** on the Mac. Keep the extracted folder with its backups.
4. Load CoreFM and press **PLUG-IN → B4 PANEL**. **B2–B8** select FM Core, FM Env, FM Adv+, Filter, Amp/Vox, LFO and Mod+. **B1** goes back.

**Remove** — Restore any panels added later first. Save your project and run **Restore-CoreFM.command** from the original folder. The CoreFM instrument stays installed.

[Compatibility, build and recovery notes](DEVELOPING.md)

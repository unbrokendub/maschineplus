# Maschine+

Independent tools and interface experiments for Native Instruments Maschine+ in standalone mode.

## Display themes

[Terminus 8×16](themes/terminus-8x16/) renders regular-weight bitmap text on both displays. It targets Maschine+ 3.7.3 and uses Custom Resources on the SD card.

**[Download the SD card edition for Maschine+ 3.7.3](https://github.com/unbrokendub/maschineplus/releases/download/terminus-8x16-v1.0.3/Terminus-8x16-v1.0.3-MaschinePlus-3.7.3.zip)** · [Release notes](https://github.com/unbrokendub/maschineplus/releases/tag/terminus-8x16-v1.0.3)

Extract the ZIP and copy the **3.7.3** folder into `Native Instruments/Maschine Resources/Custom/` on the SD card. Back up any existing folder first. On Maschine+, enable **ADVANCED → Custom Resources** and press **RELOAD**. No computer-side scripts or network connection to the device are required.

- [SD card installation and removal](themes/terminus-8x16/SD-INSTALL.txt)
- [Compatibility, coverage and optional installer](themes/terminus-8x16/README.md)
- [Agent instructions and developer tests](themes/terminus-8x16/AGENTS.md)

The Git tree contains source and build tools. Release assets contain the assembled theme overrides. Firmware, complete factory exports and project files are excluded.

## Instruments and panels

| Project | Package for Maschine+ 3.7.3 | Controls |
| --- | --- | --- |
| [JC-303](panels/jc303/) | [VST3 instrument and panel](https://github.com/unbrokendub/maschineplus/releases/download/maschine-panels-3.7.3-v1/JC-303-MaschinePlus-0.1.1.zip) | 4 pages · 32 controls |
| [CoreFM](panels/corefm/) | [Panel only](https://github.com/unbrokendub/maschineplus/releases/download/maschine-panels-3.7.3-v1/CoreFM-Panel-MaschinePlus-0.1.0.zip) · requires CoreFM v1.1 | 7 pages · 56 controls |

Both panels extend the CreativeCave multi-instrument PanelPage framework. Install CoreFM first if you want both panels. The JC-303 instrument also works with standard host controls.

Thanks to [midilab and the original JC-303 contributors](https://github.com/midilab/jc303) for the open-source synth behind our Maschine+ port.

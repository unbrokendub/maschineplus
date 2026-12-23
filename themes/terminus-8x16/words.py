"""Pack fixed UI strings into bounded strips using the same pixels as c0..c20."""
import json
from collections import defaultdict
from functools import lru_cache

from atlas import chars, pixels, png, u32


def vocabulary():
    # Fixed vocabulary only. Do not retain edited names or a history of values.
    buttons = set("""
        MASTER GROUP SOUND CHANNEL PLUG-IN MIXER VOLUME PAN CUE AUX SENDS
        BROWSER USER FACTORY PREV NEXT LOAD CANCEL OK INSERT REPLACE REMOVE
        RESET EDIT SELECT ALL NONE SHIFT TYPE TYPES MODE MODES BANK PRODUCT
        FILE PROJECT NEW OPEN SAVE RECENT EXPORT ERASE DELETE RENAME DUPLICATE
        COPY PASTE CLEAR CREATE APPEND PATTERN SCENE SECTION SONG IDEAS LOOP
        START LENGTH POSITION GRID PAD KEYBOARD CHORDS SCALE OCTAVE FIXED
        SNAP SYNC AUTO FOLLOW EVENTS NOTES TEMPO SWING TUNE PITCH VELOCITY
        MUTE SOLO BYPASS MACRO INPUT OUTPUT GROOVE AUDIO MIDI FX ROUTING
        RECORD PLAY HISTORY FAVORITES SAMPLING SLICE ZONE SETTINGS SYSTEM
        GENERAL HARDWARE PLUG-INS LIBRARY ADVANCED FORMAT VST INTERNAL PANEL
        PROJECTS GROUPS SOUNDS INSTRUMENTS EFFECTS SAMPLES LOOPS PREVIOUS EMPTY
    """.split())
    buttons.update(("SAVE AS", "PAD MODE", "STEP MODE", "FIXED VEL", "ADD SLOT",
                    "PREV PAGE", "NEXT PAGE", "PREV BANK", "NEXT BANK", "NEW PATTERN"))
    plugins = set("""
        Sampler Audio Kick Snare Hi-Hat Tom Percussion Cymbal Bass Synth
        Filter EQ Compressor Limiter Maximizer Saturator Reverb Delay Chorus
        Flanger Phaser Distortion Gate Transient Bite BITE MASSIVE MONARK
        FM8 PRISM RAUM Raum Metaverb
    """.split())
    plugins.update(("Bass Synth", "Poly Synth", "Beat Delay", "Hi-hat", "Maschine"))
    tags = set("""
        Bass Drums Kick Snare Synth Percussion Piano Guitar Lead Pad Strings
        Acoustic Analog Digital Electronic Loop Loops Samples Vocal Effects
        Keys Pluck Organ Bells Brass Noise Soundscapes
    """.split())
    params = set("""
        CPU BPM Hz kHz dB ms Pan Volume Tune Pitch Level Gain Engine Decay
        Attack Sustain Release Filter Cutoff Resonance Width Drive Mix Balance
        Amount Speed Depth Rate Type Mode Shape Size Time Feedback Output
        Input Sample Sound Bank Product Category Subtype Character Name
        Start Length End Tempo Swing Velocity Pattern Scene Group Master
        FORMAT VENDOR PRESET RANDOM BREATH AIR MOTION SOURCE
    """.split())
    params.update({s.upper() for s in params} | {"LFO SHAPE"})
    labels = {"On", "Off", "None", "All", "Main", "Internal", "Master", "Group",
              "Sound", "Audio", "MIDI", "Pattern", "Scene", "Loop", "Volume",
              "Pan", "New Project", "Group A1", "Sound 1", "Scene 1", "-inf",
              "Instr.", "NI", "VST", "All Types",
              "Type", "Freq", "Mod", "LFO", "1/2", "1/3", "2/2"}
    groups = {"Group " + letter + "1" for letter in "ABCDEFGH"}
    sounds = {f"Sound {i}" for i in range(1, 17)}
    patterns = {f"Pattern {i}" for i in range(1, 17)}
    return {
        0: labels | plugins | {"0.0 dB"},
        2: sounds | {"Group A1", "NO PATTERN", "Kick", "Sampler", "Pattern 1"},
        5: {f"Scene {i}" for i in range(1, 9)},
        17: buttons | groups | sounds | plugins | {s.upper() for s in plugins},
        18: buttons | groups | sounds | patterns | plugins | tags,
        19: params | plugins | tags | groups,
        20: {"-inf", "PREVIOUS", "PREV", "NEXT", "LOAD", "SAVE", "SAVE AS", "PASTE",
             "DELETE", "CREATE", "REMOVE", "CLEAR", "INSERT", "DUPLICATE"},
    }


def strips():
    by_length = defaultdict(list)
    for ink, words in sorted(vocabulary().items()):
        for word in sorted(words):
            assert 2 <= len(word) <= 13 and word.isascii() and word.isprintable()
            by_length[len(word)].append((ink, word))
    for length, values in sorted(by_length.items()):
        for start in range(0, len(values), len(chars)):
            yield f"w{length}_{start // len(chars)}", length, values[start:start + len(chars)]


def build_words(files, colors, approved):
    @lru_cache(maxsize=None)
    def row(ink, mask):
        pixel = bytes.fromhex(colors[ink]) + b'\xff'
        return b''.join(pixel if mask & (128 >> i) else bytes(4) for i in range(8))

    lookup = defaultdict(list)
    css = []
    masks = pixels()
    for sheet, length, entries in strips():
        name = f"Maschine/HW/MH1071/UD816/{sheet}.png"
        path = "pictures/" + name
        raw = bytearray()
        for frame, (ink, word) in enumerate(entries):
            lookup[ink].append(f'[{json.dumps(word)}]={{"{sheet}",{frame}}}')
            for y in range(16):
                raw.append(0)
                for c in word:
                    raw.extend(row(ink, masks[(ord(c) - 32) * 16 + y]))
        header = u32(length * 8) + u32(len(entries) * 16) + bytes([8, 6, 0, 0, 0])
        files[path] = png(header, bytes(raw), approved.get(path))
        css.append(f'Label.UD816Glyph[udink={sheet}] {{ width: {length * 8}; '
                   f'image: url("{name}"); animations: {len(entries)}; }}\n')
    lua = ['    local words={']
    for ink, entries in sorted(lookup.items()):
        lua.append(f'        [{ink}]={{' + ','.join(entries) + '},')
    lua.append('    }')
    return '\n'.join(lua), ''.join(css)

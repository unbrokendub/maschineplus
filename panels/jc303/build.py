"""Reproducible headless JC-303 build for Maschine+ and native test host."""
import os
import shutil
import subprocess as sp
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

HERE = Path(__file__).resolve().parent
os.chdir(HERE)
STATE = HERE/'state'
BUNDLE = STATE/'JC-303.vst3/Contents/x86_64-linux/JC-303.so'
PINS = {
    'upstream': ('midilab/jc303','1bb7e49cd29813db9fdee93659d8de0f42a27743'),
    'math_approx': ('Chowdhury-DSP/math_approx','e1614a45185738bd6085a7693e69a59b5f6f7eab'),
    'pluginterfaces': ('steinbergmedia/vst3_pluginterfaces','4f547e8e102b47de4a8b8aaf343c73b700786372'),
}


def run(*cmd):
    sp.run(cmd, check=True)


def prepare():
    STATE.mkdir(exist_ok=True)
    for name,(repo,rev) in PINS.items():
        dest=STATE/name
        if '--local-sources' in sys.argv:
            if not dest.is_dir():
                raise FileNotFoundError(dest)
            continue
        if not dest.exists():
            run('git','init','-q',dest)
            run('git','-C',dest,'fetch','--depth=1',f'https://github.com/{repo}.git',rev)
            run('git','-C',dest,'checkout','--detach','FETCH_HEAD')
        if sp.check_output(['git','-C',dest,'rev-parse','HEAD']).decode().strip()!=rev:
            raise ValueError('Wrong source revision in '+name)
        run('git','-C',dest,'diff','--quiet','HEAD','--')
    dsp=STATE/'dsp'
    if dsp.exists():
        shutil.rmtree(dsp)
    for part in ('open303','tuning'):
        shutil.copytree(STATE/'upstream/src/dsp'/part,dsp/part)
    funcs=dsp/'open303/GlobalFunctions.h'
    funcs.write_text(funcs.read_text().replace('double exp10(', 'double jcExp10('))
    header=dsp/'open303/rosic_Open303.h'
    code=header.read_text()
    # Allow sub-bass cutoff while preserving the original 200 Hz lower
    # stop for the two ladder models over the original knob range.
    for filename in ('rosic_TeeBeeFilter.h','dfl_DiodeLadderFilter.h'):
        path=dsp/'open303'/filename
        text=path.read_text()
        assert text.count('200.0')==2
        path.write_text(text.replace('200.0','20.0'))
    old='    filter.setCutoff(instCutoff);\n    diodeFilter.setCutoff(instCutoff);'
    assert code.count(old)==1 and code.count('CUTOFF_KNOB_MIN = 314.0;')==1
    code=code.replace('CUTOFF_KNOB_MIN = 314.0;', 'CUTOFF_KNOB_MIN = 40.0;')
    code=code.replace(old, '''    const double ratio = std::min(smoothedCutoff / 314.0, 1.0);
    const double ladderCutoff = std::max(instCutoff, 200.0 * ratio * ratio);
    filter.setCutoff(ladderCutoff);
    diodeFilter.setCutoff(ladderCutoff);''')
    assert code.count('list<MidiNoteEvent> noteList;')==1
    # The upstream MIDI list allocates a node on every attack. One entry per
    # MIDI pitch preserves last-note priority and bounds real-time memory.
    header.write_text(code.replace('list<MidiNoteEvent> noteList;', '''struct HeldNotes {
      MidiNoteEvent notes[128];
      unsigned size = 0;
      bool empty() const { return size == 0; }
      void clear() { size = 0; }
      MidiNoteEvent& front() { return notes[size-1]; }
      void remove(const MidiNoteEvent& e) {
        for (unsigned i=0; i<size; ++i) if (notes[i].getKey()==e.getKey()) {
          for (unsigned j=i+1; j<size; ++j) notes[j-1]=notes[j];
          --size;
          break;
        }
      }
      void push_front(const MidiNoteEvent& e) {
        remove(e);
        if (size<128) notes[size++] = e;
      }
    } noteList;'''))


def compile_engine(native=False,engine_only=False):
    mode = 'host' if native else 'linux'
    out=STATE/mode
    out.mkdir(exist_ok=True)
    zig=STATE/'toolchain/ziglang/zig'
    os.environ['ZIG_GLOBAL_CACHE_DIR']=str(STATE/'zig-cache')
    os.environ['ZIG_LOCAL_CACHE_DIR']=str(STATE/'zig-local')
    cc=['clang++'] if native else [zig if zig.exists() else 'zig','c++','-target','x86_64-linux-gnu.2.35','-mcpu=baseline']
    flags=['-std=c++17','-O2','-fPIC','-fvisibility=hidden','-fvisibility-inlines-hidden','-DNDEBUG',
           '-Istate','-Istate/math_approx/include','-Istate/dsp/open303','-Wno-deprecated-declarations','-Wno-pragma-pack']
    def compile(source):
        obj=out/(source.stem+'.o')
        run(*cc,*flags,'-c',source,'-o',obj)
        return obj
    if '--link' in sys.argv:
        objects=[out/(s.stem+'.o') for s in sorted((STATE/'dsp/open303').glob('*.cpp'))]
    else:
        with ThreadPoolExecutor(4) as pool:
            objects=list(pool.map(compile,sorted((STATE/'dsp/open303').glob('*.cpp'))))
    if engine_only:
        if not native:
            run(*cc,'-shared',*objects,'-o',out/'engine.so')
        return
    if native:
        run(*cc,*flags,'test.cpp',*objects,'-o',out/'test')
        run(out/'test')
    else:
        BUNDLE.parent.mkdir(parents=True,exist_ok=True)
        run(*cc,*flags,'-shared','-Wl,-z,defs','-Wl,--version-script=exports.map','-s',
            'plugin.cpp',*objects,'-o',BUNDLE)
        print(BUNDLE,BUNDLE.stat().st_size)


if __name__=='__main__':
    if '--link' not in sys.argv:
        prepare()
    for native in (False,True):
        compile_engine(native,'--engine' in sys.argv)

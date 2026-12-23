"""Package the Maschine+ instrument alongside its complete build inputs."""
from panel import HERE, STATE, FILES
from build import BUNDLE
from package_panel import pack

files = ['device.py', 'build.py', 'params.h', 'plugin.cpp', 'test.cpp', 'exports.map',
         'panel.py', 'panel.lua', 'test.lua', 'test_device.py', 'ui.js', 'README.md',
         'preview.png', 'DEVELOPING.md', 'package_local.py']
files += ['licenses/' + name + '.txt' for name in
          ('AGPL-3.0', 'JC303-GPL-3.0', 'Open303-MIT', 'VST3-MIT', 'math-approx-BSD')]
extras = [(BUNDLE, 'panels/jc303/' + str(BUNDLE.relative_to(HERE)))]
for key in ('assemble.py', 'install.py', 'raster.js', 'package_panel.py'):
    extras.append((HERE.parent / 'corefm' / key, 'panels/corefm/' + key))
for key in ('JC-303-pages.png', 'JC-303-demo.wav'):
    extras.append((STATE / key, key))
for folder in ('upstream/src/dsp/open303', 'upstream/src/dsp/tuning',
               'pluginterfaces/base', 'pluginterfaces/gui', 'pluginterfaces/vst',
               'math_approx/include'):
    for path in sorted((STATE / folder).rglob('*')):
        if path.is_file() and not path.name.startswith('.'):
            extras.append((path, 'sources/' + str(path.relative_to(STATE))))
pack('jc303', 'JC303', 'JC-303-MaschinePlus-0.1.1', files, FILES, extras)

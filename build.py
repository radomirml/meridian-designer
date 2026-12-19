"""Generate the static site in public/. Only this directory goes to Pages."""
import json
from pathlib import Path
import shutil

from catalog import compile_config, render_designer

root = Path(__file__).resolve().parent
config = json.loads((root / 'profiles.json').read_text())
if not isinstance(config, dict) or 'updateUrl' in config:
    raise SystemExit('Expected public profiles.json without an updateUrl')
compiled = compile_config(config, root)
if not compiled.encoded:
    raise SystemExit('Update too large. Limit to two embedded images and 6000 bytes.')
site = root / 'public'
site.mkdir(exist_ok=True)
(site / 'resources').mkdir(exist_ok=True)
for image in ('MeridianIcons', 'MeridianWeather', 'pomeranian', 'reindeer'):
    shutil.copyfile(root / f'resources/{image}.png', site / f'resources/{image}.png')
(site / 'profiles.json').write_text(json.dumps(config, indent=2)+'\n')
(site / 'meridian-update.json').write_text(compiled.encoded)
template = (root / 'layout-lab.html').read_text()
(site / 'index.html').write_text(render_designer(template, config))
print(f'Revision {compiled.revision}, {len(compiled.profiles)} profiles, {len(compiled.encoded)} bytes')

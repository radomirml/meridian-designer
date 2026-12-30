"""Generate the static site in public/. Only this directory goes to Pages."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

from catalog import compile_config, render_designer, write_download

root = Path(__file__).resolve().parent
config = json.loads((root / 'profiles.json').read_text())
if not isinstance(config, dict) or 'updateUrl' in config:
    raise SystemExit('Expected public profiles.json without an updateUrl')
compiled = compile_config(config, root)
if not compiled.encoded:
    raise SystemExit('Update too large. Limit to 12,000 bytes of layout and 48 KiB of packed artwork.')
site = root / 'public'
site.mkdir(exist_ok=True)
(site / 'resources').mkdir(exist_ok=True)
for image in ('MeridianIcons', 'MeridianWeather'):
    shutil.copyfile(root / f'resources/{image}.png', site / f'resources/{image}.png')
(site / 'profiles.json').write_text(json.dumps(config, indent=2)+'\n')
for name in ('resources/Dial.js','FONT-LICENSE.txt'):
    shutil.copyfile(root/name,site/name)
for font in ('Classic','Bold','Sport','Outline'):
    for size in range(4):
        name = f'resources/Clock{font}{size}.png'
        shutil.copyfile(root/name,site/name)
write_download(compiled,site)
# An optional frozen version for watches installed before the v3 protocol.
if (root/'legacy-v4.json').exists():
    shutil.copyfile(root/'legacy-v4.json',site/'meridian-update.json')
template = (root / 'layout-lab.html').read_text()
# Only the hosted editor can write. Bind saves to the repository that built
# this page and the exact Git blob it loaded, never to imported JSON or a URL.
repo = os.environ.get('GITHUB_REPOSITORY', '')
if os.environ.get('GITHUB_ACTIONS') == 'true' and re.fullmatch(r'[\w-]+/[\w.-]+', repo, re.ASCII):
    sha = subprocess.check_output(['git', 'hash-object', 'profiles.json'], cwd=root, text=True).strip()
    target = json.dumps({'repo': repo, 'sha': sha})
    template = template.replace('const publishing = null;', f'const publishing = {target};')
(site / 'index.html').write_text(render_designer(template, config, bundled=compiled.bundled))
print(f'Revision {compiled.revision}, {len(compiled.profiles)} profiles, {len(compiled.encoded)} bytes')

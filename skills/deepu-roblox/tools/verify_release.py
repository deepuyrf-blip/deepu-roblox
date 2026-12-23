"""Check the contents of an extracted AST release. Requires only Python 3.10+."""
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]

def digest(path):
    sha=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):sha.update(block)
    return sha.hexdigest()

def verify(root):
    manifest=json.loads((root/'release.json').read_text(encoding='utf8'))
    if manifest['skill']!='deepu-roblox' or manifest['version']!='6.3.0-blender' or (root/'template/VERSION').read_text().strip()!=manifest['version']:
        raise ValueError('Wrong release version')
    files=manifest['files']
    bad=[]
    for folder in ('template/faces','template/hair'):
        if (root/folder).exists():
            bad.append('Mixed installation: '+folder+'. Extract the full package into an empty folder.')
    for pattern in ('Studio-*.blend','Motion-*.blend','Deepu-*-Phone.html'):
        for p in (root/'assets').glob(pattern):
            if p.relative_to(root).as_posix() not in files:
                bad.append('Move the unlisted example outside this installation: '+p.name)
    for name,stamp in files.items():
        f=root/name
        if not f.resolve().is_relative_to(root) or not f.is_file() or f.is_symlink():
            bad.append('Missing or external: '+name)
        elif f.stat().st_size!=stamp['bytes'] or digest(f)!=stamp['sha256']:
            bad.append('Changed: '+name)
    if bad:raise ValueError('\n'.join(bad))
    print(manifest['version'],len(files),'listed files verified. Natural installation complete.')

if __name__=='__main__':
    try:verify(ROOT)
    except (OSError,ValueError,KeyError) as exc:sys.exit('STOP: '+str(exc))

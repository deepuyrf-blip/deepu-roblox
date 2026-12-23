"""Write a portable Colab GPU notebook. It has no credentials or project data."""
import json
from pathlib import Path
import motion

SETUP="""#@title AST 6.3 • Check the GPU and install the verified Blender build
from pathlib import Path
import hashlib, os, requests, subprocess, sys, shutil
from google.colab import files
print('AST_DEVICE',subprocess.check_output(['nvidia-smi','--query-gpu=name','--format=csv,noheader'],text=True).strip(),flush=True)
work=Path('/content/ast-motion-62')
work.mkdir(exist_ok=True)
os.chdir(work)
if not shutil.which('ffmpeg'):
    subprocess.run(['apt-get','-qq','update'],check=True)
    subprocess.run(['apt-get','-qq','install','-y','ffmpeg'],check=True)
name='blender-5.2.3-linux-x64'
checksum='78486c018b4443efe5e75ab54c290ed8c15abafd249b862c2c9ce2530a918eec'
blender=work/name/'blender'
tar=work/(name+'.tar.xz')
if not blender.is_file():
    for base in ('https://download.blender.org/release/','https://mirrors.dotsrc.org/blender/release/','https://ftp.halifax.rwth-aachen.de/blender/release/'):
        try:
            h=hashlib.sha256()
            with requests.get(base+'Blender5.2/'+tar.name,stream=True,timeout=65) as res:
                res.raise_for_status()
                with tar.open('wb') as fp:
                    for block in res.iter_content(1048576):
                        fp.write(block);h.update(block)
            if h.hexdigest()==checksum:break
            print('Unexpected archive digest; trying the next mirror.')
        except requests.RequestException as exc:print(str(exc)[:180])
    else:raise RuntimeError('Cannot verify Blender archive')
    subprocess.run(['tar','-xf',str(tar)],check=True)
    tar.unlink()
print(subprocess.check_output([str(blender),'--version'],text=True).splitlines()[0])
"""
UPLOAD="""#@title Upload the motion input ZIP from Studio and keep this tab open
import importlib.util
spec=importlib.util.spec_from_file_location('astmotion',str(work/'motion.py'))
engine=importlib.util.module_from_spec(spec)
spec.loader.exec_module(engine)
print('AST_UPLOAD',flush=True)
upload=files.upload()
if len(upload)!=1:raise ValueError('Choose one motion input ZIP')
source=work/'uploaded.zip'
source.write_bytes(next(iter(upload.values())))
del upload
result=engine.run(source,work/'jobs',blender)
files.download(str(result))
"""

def code(version=motion.VERSION):
    source=Path(motion.__file__).read_bytes().decode('utf8')
    if version not in motion.VERSIONS:raise ValueError('Unknown Blender version')
    setup=SETUP
    if version=='4.5.9':
        setup=setup.replace('5.2.3','4.5.9').replace('Blender5.2/','Blender4.5/').replace(
            '78486c018b4443efe5e75ab54c290ed8c15abafd249b862c2c9ce2530a918eec',
            'dcdc3eca6c9825bb35a8033b689c053f3cb5a9b0cd2a61b2eac2a49436b4ad3d')
    return setup+"\n(work/'motion.py').write_bytes("+repr(source)+".encode('utf8'))\n"+UPLOAD

def notebook(dest,version=motion.VERSION):
    text=code(version)
    compile(text,'colab-preview','exec')
    intro=('### AST Studio 6.3 · Motion preview\\n'
           'Select an approved GPU runtime and run the cell. Upload your own `motion-…zip` from '
           '`studio.py bundle`. Keep the same runtime for resume. Save the result locally and use '
           '`studio.py review-motion --input /path/to/preview-…zip`. The scene contains visible assets '
           'and timeline labels. Audio stays in your project. Review access before sharing.').replace('\\n','\n')
    nb=dict(nbformat=4,nbformat_minor=5,metadata=dict(accelerator='GPU',colab=dict(gpuType='T4'),
            kernelspec=dict(name='python3',display_name='Python 3')),cells=[
            dict(id='intro',cell_type='markdown',metadata={},source=intro.splitlines(True)),
            dict(id='astgpu',cell_type='code',metadata={},execution_count=None,outputs=[],source=text.splitlines(True))])
    dest.write_text(json.dumps(nb,ensure_ascii=False,indent=1)+'\n',encoding='utf8')

if __name__=='__main__':
    import sys
    notebook(Path(sys.argv[1]))

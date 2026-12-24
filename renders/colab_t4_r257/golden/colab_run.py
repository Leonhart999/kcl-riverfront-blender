from pathlib import Path
src=Path('/content/kcl/benchmark.py').read_text()
src=src.replace('assert m.configure','from render_golden_shots_pack import setup_golden_hour\nsetup_golden_hour(s)\nassert m.configure').replace('test_','gold_').replace('(13,128,.5),','')
Path('/content/kcl/gold.py').write_text(src)
# KCL T4 render test
import hashlib, zipfile, subprocess as sp
from pathlib import Path
from google.colab import files
assert hashlib.sha256(Path('/content/kcl/scene.blend').read_bytes()).hexdigest().upper()=='D32EB9176F66FDDBB0BCAD711C8D113853349F787D85881E43A62417C90DB25E'
print('KCL Golden Hour',flush=True)
cmd=[str(base/'blender'),'-b','--disable-autoexec','/content/kcl/scene.blend','--python-exit-code','1','-P','/content/kcl/gold.py']
with open('goldrender.log','w') as log:
    p=sp.Popen(cmd,stdout=sp.PIPE,stderr=sp.STDOUT,text=True,errors='replace')
    for line in p.stdout:
        log.write(line)
        if line.startswith(('BENCH','CYCLES_CINEMA_READY','Saved:')):
            print(line.strip(),flush=True)
        if 'Sample 0/' in line: print(line.strip()[-80:],flush=True)
    rc=p.wait()
print('KCL exit',rc,Path('goldrender.log').read_text()[-450:])
if rc==0:
    with zipfile.ZipFile('KCL_T4_Golden_R257.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
        for f in [*Path('/content').glob('gold_*.png'), Path('goldrender.log')]:
            z.write(f,f.name)
    files.download('KCL_T4_Golden_R257.zip')

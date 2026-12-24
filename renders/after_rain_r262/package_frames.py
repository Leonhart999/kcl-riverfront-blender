from pathlib import Path
from zipfile import ZipFile,ZIP_STORED
import json,hashlib
wd=Path(__file__).resolve().parent
info=json.loads((wd/"verification.json").read_text(encoding="utf-8"))
dest=wd/"KCL_R262_1080p_5frames.zip"
with ZipFile(dest,"w",compression=ZIP_STORED) as z:
    for obj in info['frames']:
        name=f"KCL_R262_{obj['second']:02d}s.png"
        z.write(wd/obj['file'],arcname=name)
with ZipFile(dest) as z:
    assert len(z.namelist())==5 and z.testzip() is None
    for name,entry in zip(z.namelist(),info['frames']):
        assert hashlib.sha256(z.read(name)).hexdigest()==entry['sha256']
print(dest.name,dest.stat().st_size,'OK')

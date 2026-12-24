from pathlib import Path
import json,hashlib
from PIL import Image,ImageStat
root=Path(__file__).resolve().parent
audit=[]
for k in [150,180,210,234,261]:
    fp=root/'final'/('R260_%.1fs.png'%(k/30))
    prev=root.parent/'temple_r259'/'mac_farm'/'frames'/('%03d.png'%k)
    assert prev.exists()
    with Image.open(prev) as im:
        assert im.size==(1920,1080)
        old=ImageStat.Stat(im.convert("L")).mean[0]
    buf=fp.read_bytes()
    assert buf[24:26]==bytes((16,2))
    with Image.open(fp) as im:
        assert im.size==(1920,1080) and im.format=='PNG'
        im.verify()
    with Image.open(fp) as im:
        st=ImageStat.Stat(im.convert("L"))
        luma,sd=st.mean[0],st.stddev[0]
        assert 50<luma<208 and sd>24 and abs(old-luma)<32
    print(fp.name, "1920x1080 RGB16", "R259c / R260 %.1f / %.1f"%(old,luma))
    audit.append(dict(frame=k+301,seconds=k/30,file=fp.name,resolution=[1920,1080],depth=16,luma=round(luma,2),old_luma=round(old,2),sha256=hashlib.sha256(buf).hexdigest()))
assert len(set(r["sha256"] for r in audit))==5
(root/'checked.json').write_text(json.dumps(audit,indent=2),encoding='utf8')


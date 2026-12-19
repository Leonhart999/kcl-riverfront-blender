from pathlib import Path
from PIL import Image, ImageStat
import json,hashlib,re,os
d=Path(r"D:\modeling\KCL_Riverfront_20261214\renders\r255b_dramatic_20261219"); source=Path(r"D:\modeling\KCL_Riverfront_20261214\versions\KCL_Riverfront_dotR253_AfternoonSunGodRays.blend"); blend=Path(r"D:\modeling\KCL_Riverfront_20261214\versions\KCL_Riverfront_dotR255b_GoldenHourDramatic.blend")
rc=json.loads((d/"final-v5-status.json").read_text());assert rc=={"final_exit":0,"reopen_exit":0},rc
s=(d/"final.log").read_text(encoding="utf-8",errors="replace")
v=(d/"verify.log").read_text(encoding="utf-8",errors="replace")
saved=json.loads(next(x.split(" ",1)[1] for x in v.splitlines() if x.startswith("R255B_REOPEN_OK ")))
def digest(f):
 with f.open("rb") as h:return hashlib.file_digest(h,"sha256").hexdigest()
s_hash=digest(source);assert s_hash=="e8938a2745e3d7759f63326834628ebcd4e2744a9a73e5709404941f1ffc7cfd"
result={"return_codes":rc,"source_sha256":s_hash,"source_bytes":source.stat().st_size,"blend_sha256":digest(blend),"script_sha256":digest(d/"build_and_render_r255b.py"),"saved":saved,"render_device":json.loads(next(x.split(" ",1)[1] for x in s.splitlines() if x.startswith("R255B_RENDER_DEVICE "))),"render_times":[x for x in s.splitlines() if x.startswith("Time:")],"water":next((x for x in s.splitlines() if x.startswith("R255B_WATER ")),""),"render_errors":[x for x in (s+"\n"+v).splitlines() if re.match(r'^\s*(?:Traceback \(|Error:|CUDA error|OptiX error|Failed to (?:render|load|read))',x,re.I)]}
assert not result["render_errors"],result["render_errors"]
assert result["script_sha256"]=="5d8add3b4dfa97f3c1ef4b4add8877c04365d9a5ced3e8385d7c2a0ff6a05f4b"
qa=[]; sheet=Image.new("RGB",(890,1002))
for i,n in enumerate(["01_River_85mm_GoldenDramatic.png","02_Embankment_50mm_GoldenDramatic.png"]):
 p=d/n
 with Image.open(p) as im:im.verify()
 with Image.open(p) as im:
  im.load();assert im.size==(1600,900) and im.format=="PNG";rgb=im.convert("RGB"); small=rgb.resize((890,501),Image.Resampling.LANCZOS);sheet.paste(small,(0,i*501))
  hist=rgb.convert("L").histogram();freq=sum(hist);acc=0;loc=[]
  for b,ct in enumerate(hist):
   acc+=ct
   while len(loc)<2 and acc>=freq*(.01 if not loc else .99):loc.append(b)
  assert len(loc)==2 and loc[1]-loc[0]>40
  m=ImageStat.Stat(rgb).mean; q={"name":n,"mode":im.mode,"size":im.size,"bytes":p.stat().st_size,"sha256":digest(p),"p01_p99":loc,"mean_rgb":[round(z,1) for z in m]};assert q["sha256"]==saved["stills"][n]["sha256"]; qa.append(q)
result["PIL_full_decode"]=qa
out=d/"qa_contact.jpg";tmp=d/"qa_contact.jpg.tmp";sheet.save(tmp,format="JPEG",quality=86,optimize=True);os.replace(tmp,out)
out=d/"qa_data.json";tmp=d/"qa_data.json.tmp";tmp.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf-8");os.replace(tmp,out)
print(json.dumps(result,ensure_ascii=True))
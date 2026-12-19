from pathlib import Path
import sys,subprocess
D=Path(__file__).resolve().parent
MODE,LABEL=sys.argv[1:]
assert MODE in ("preview","final","coverage") and LABEL.isalnum()
log=D/(LABEL+".log")
if log.exists():
    raise SystemExit("Attempt log already exists; refusing duplicate launch")
args=[r"D:\AI\tools\blender\blender-4.3.2-windows-x64\blender.exe","-b","--factory-startup","--disable-autoexec",str(D.parent.parent/"versions/KCL_Riverfront_dotR253_AfternoonSunGodRays.blend"),"--python-exit-code","1","-P",str(D/"build_and_render_r255a.py"),"--",MODE]
if MODE in ("preview","final"): args[-2:-2]=["-P",str(D/"check_cloud_cover.py")]
with log.open("xb") as out:
    out.write(("CYCLERENDER "+MODE+"\n").encode());out.flush()
    rc=subprocess.run(args,cwd=D,stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.STDOUT).returncode
    out.write(("R255A_BLENDER_EXIT "+str(rc)+"\n").encode());out.flush()
    if MODE=="final" and rc==0:
        candidate=D.parent.parent/"versions/KCL_Riverfront_dotR255a_GoldenHourCinematic.blend"
        check=[args[0],"-b","--factory-startup","--disable-autoexec",str(candidate),"--python-exit-code","1","-P",str(D/"verify_r255a.py")]
        rc=subprocess.run(check,cwd=D,stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.STDOUT).returncode
        out.write(("R255A_REOPEN_EXIT "+str(rc)+"\n").encode())
print("R255A_BLENDER_EXIT",rc,flush=True)
raise SystemExit(rc)

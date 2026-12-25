"""Deploy, launch, monitor, and pull R262 1800-frame render across Mac1-Mac6 via remote-control."""
from pathlib import Path
import concurrent.futures as cf
import hashlib
import os
import re
import subprocess as sp
import sys
import time

WD = Path(__file__).resolve().parent
ROOT = WD.parents[2]
SCENE = ROOT / "versions" / "KCL_Riverfront_dotR262_After_Rain.blend"
SCRIPT = WD / "render_mac.py"
OUT_DIR = ROOT / "renders" / "after_rain_r262" / "sequence"
RC = "D:/AI/scratch/rc-win-preview/remote-control.exe"
REMOTE_DIR = "KCL_R262"

# Rebalanced split: Mac5/Mac6 paused from R263-affected segments (1501-1800, 1201-1260)
# and reassigned to confirmed-clean segments (451-600, 751-900).
JOBS = {
    "Mac1": (1, 300),
    "Mac2": (301, 390),
    "Mac3": (601, 750),
    "Mac4": (901, 1140),
    "Mac5": (451, 600),
    "Mac6": (751, 900),
}

ACTIVE_DEFAULT = ["Mac1", "Mac2", "Mac3", "Mac4", "Mac5", "Mac6"]


def log(*args):
    print(time.strftime("%H:%M:%S"), *args, flush=True)


def run_rc(*args, timeout=90):
    r = sp.run(
        [RC, *args],
        capture_output=True,
        timeout=timeout,
        creationflags=getattr(sp, "CREATE_NO_WINDOW", 0),
    )
    out = r.stdout.decode("utf8", "replace")
    err = r.stderr.decode("utf8", "replace")
    if r.returncode != 0:
        raise RuntimeError(f"rc exit={r.returncode} stderr={err[-240:]!r} stdout={out[-240:]!r}")
    return out


def sh(node, cmd, timeout=45):
    return run_rc("exec", node, "--shell", "sh", "--timeout", str(timeout), cmd, timeout=timeout + 20)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def upload_verified(node: str, local_path: Path, remote_name: str, expected_hash: str):
    sh(node, f'mkdir -p "$HOME/{REMOTE_DIR}/frames"')
    check = sh(
        node,
        f'if [ -f "$HOME/{REMOTE_DIR}/{remote_name}" ]; then shasum -a 256 "$HOME/{REMOTE_DIR}/{remote_name}"; fi',
        timeout=60,
    ).strip()
    if check.startswith(expected_hash):
        log(node, f"already verified {remote_name}")
        return
    log(node, f"uploading {remote_name} ({local_path.stat().st_size / 1048576:.1f} MB)...")
    run_rc("cp", str(local_path.resolve()), f"{node}:{REMOTE_DIR}/{remote_name}.part", timeout=1800)
    got = sh(node, f'shasum -a 256 "$HOME/{REMOTE_DIR}/{remote_name}.part"', timeout=90).strip()
    if not got.startswith(expected_hash):
        raise RuntimeError(f"{node} hash mismatch for {remote_name}: {got[:64]} != {expected_hash}")
    sh(node, f'mv "$HOME/{REMOTE_DIR}/{remote_name}.part" "$HOME/{REMOTE_DIR}/{remote_name}"')
    log(node, f"verified {remote_name}")


def find_blender_cmd() -> str:
    return (
        'B=""\n'
        'for p in "$HOME/KCL_R262/mnt/Blender.app/Contents/MacOS/Blender" '
        '"$HOME/KCL_RenderTest_259c/mnt/Blender.app/Contents/MacOS/Blender" '
        '"/Applications/Blender.app/Contents/MacOS/Blender"; do\n'
        '  if [ -x "$p" ]; then B="$p"; break; fi\n'
        'done\n'
        'if [ -z "$B" ]; then echo "NO_BLENDER"; exit 6; fi\n'
    )


def deploy_and_launch(nodes):
    scene_hash = sha256_file(SCENE)
    script_hash = sha256_file(SCRIPT)
    log(f"Scene SHA-256: {scene_hash[:16]}... ({SCENE.stat().st_size / 1048576:.1f} MB)")

    def worker(node):
        start_f, end_f = JOBS[node]
        try:
            upload_verified(node, SCRIPT, "render_mac.py", script_hash)
            upload_verified(node, SCENE, "scene.blend", scene_hash)
            cmd = (
                find_blender_cmd()
                + f'cd "$HOME/{REMOTE_DIR}" || exit 3\n'
                + 'if pgrep -ix Blender >/dev/null 2>&1; then echo "ALREADY_RUNNING"; exit 0; fi\n'
                + 'rm -f pause\n'
                + f'nohup "$B" -b --disable-autoexec "$PWD/scene.blend" --python-exit-code 1 '
                + f'-P "$PWD/render_mac.py" -- {start_f} {end_f} 1 >> batch.log 2>&1 </dev/null &\n'
                + 'PID=$!\n'
                + 'echo "$PID" > render.pid\n'
                + 'sleep 2\n'
                + 'ps -p "$PID" -o pid=,comm= || echo "EXITED_EARLY"\n'
            )
            res = sh(node, cmd, timeout=45).strip()
            log(node, f"launched frames {start_f}-{end_f}: {res}")
            return (node, "OK", res)
        except Exception as e:
            log(node, f"ERROR: {e}")
            return (node, "ERR", str(e))

    with cf.ThreadPoolExecutor(max_workers=len(nodes)) as pool:
        results = list(pool.map(worker, nodes))
    for r in results:
        print("SUMMARY", *r, flush=True)


def status(nodes):
    def worker(node):
        start_f, end_f = JOBS[node]
        try:
            cmd = (
                f'cd "$HOME/{REMOTE_DIR}" 2>/dev/null || {{ echo "NO_DIR"; exit 0; }}\n'
                'PROC=$(pgrep -ix Blender | tr "\\n" "," | sed "s/,$//")\n'
                'DONE_CNT=$(ls frames/R262_*.png 2>/dev/null | wc -l | tr -d " ")\n'
                'DISK=$(df -h ~ | awk "NR==2{print \\$4}")\n'
                'LAST=$(grep -E "^(PROFILE|START|DONE|COMPLETE|PAUSED|Error:|Traceback)" batch.log 2>/dev/null | tail -3)\n'
                'echo "PROC=${PROC:-STOPPED} DONE=$DONE_CNT DISK=$DISK"\n'
                'echo "$LAST"\n'
            )
            out = sh(node, cmd, timeout=25).strip()
            return (node, f"{start_f}-{end_f}", out)
        except Exception as e:
            return (node, f"{start_f}-{end_f}", f"ERR: {e}")

    with cf.ThreadPoolExecutor(max_workers=len(nodes)) as pool:
        for node, rng, out in pool.map(worker, nodes):
            print(f"=== {node} ({rng}) ===\n{out}\n", flush=True)


def pull(nodes):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for node in nodes:
        try:
            listing = sh(node, f'ls -1 "$HOME/{REMOTE_DIR}/frames"/R262_*.png 2>/dev/null || true', timeout=30).splitlines()
            pulled = 0
            for remote_path in listing:
                name = Path(remote_path).name
                dst = OUT_DIR / name
                if dst.exists() and dst.stat().st_size > 100000:
                    continue
                tmp = OUT_DIR / f"{name}.part"
                run_rc("cp", f"{node}:{REMOTE_DIR}/frames/{name}", str(tmp.resolve()), timeout=300)
                tmp.replace(dst)
                pulled += 1
            log(node, f"pulled {pulled} new frames (total remote: {len(listing)})")
        except Exception as e:
            log(node, f"pull ERR: {e}")


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else "status"
    targets = sys.argv[2:] if len(sys.argv) > 2 else ACTIVE_DEFAULT
    if action == "launch":
        deploy_and_launch(targets)
    elif action == "status":
        status(targets)
    elif action == "pull":
        pull(targets)
    else:
        raise SystemExit(f"Unknown action: {action} (use launch|status|pull)")

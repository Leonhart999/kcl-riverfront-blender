"""Unified Mac1-Mac7 farm controller for R263 (affected segments) + R262 (confirmed-clean segments)."""
from pathlib import Path
import concurrent.futures as cf
import hashlib
import re
import subprocess as sp
import sys
import time

WD = Path(__file__).resolve().parent
ROOT = WD.parents[2]
SCENE_R263 = ROOT / "versions" / "KCL_Riverfront_dotR263_Somerset_Plan.blend"
SCRIPT_R263 = WD / "render_mac.py"
OUT_R263 = ROOT / "renders" / "somerset_r263" / "sequence"
OUT_R262 = ROOT / "renders" / "after_rain_r262" / "sequence"
RC = "D:/AI/scratch/rc-win-preview/remote-control.exe"

# Active assignments across all 7 Macs:
#   Mac1, Mac2, Mac7 -> R263 (1-300, 301-450, 1071-1350)
#   Mac3, Mac4, Mac5, Mac6 -> R262 confirmed-clean segments (601-712, 901-1070, 451-600, 751-900)
# After Mac3-6 finish their clean R262 segments, they will roll onto R263 (713-750, 1351-1800).
JOBS = {
    "Mac1": ("KCL_R263", "R263", 1, 270),
    "Mac2": ("KCL_R263", "R263", 271, 277),
    "Mac3": ("KCL_R263", "R263", 1321, 1350),
    "Mac4": ("KCL_R263", "R263", 1272, 1295),
    "Mac5": ("KCL_R263", "R263", 278, 300),
    "Mac6": ("KCL_R263", "R263", 1296, 1320),
    "Mac7": ("KCL_R263", "R263", 1071, 1271),
}

ALL_NODES = ["Mac1", "Mac2", "Mac3", "Mac4", "Mac5", "Mac6", "Mac7"]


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


def upload_verified(node: str, remote_dir: str, local_path: Path, remote_name: str, expected_hash: str):
    sh(node, f'mkdir -p "$HOME/{remote_dir}/frames"')
    check = sh(
        node,
        f'if [ -f "$HOME/{remote_dir}/{remote_name}" ]; then shasum -a 256 "$HOME/{remote_dir}/{remote_name}"; fi',
        timeout=60,
    ).strip()
    if check.startswith(expected_hash):
        log(node, f"already verified {remote_dir}/{remote_name}")
        return
    log(node, f"uploading {remote_dir}/{remote_name} ({local_path.stat().st_size / 1048576:.1f} MB)...")
    run_rc("cp", str(local_path.resolve()), f"{node}:{remote_dir}/{remote_name}.part", timeout=1800)
    got = sh(node, f'shasum -a 256 "$HOME/{remote_dir}/{remote_name}.part"', timeout=90).strip()
    if not got.startswith(expected_hash):
        raise RuntimeError(f"{node} hash mismatch for {remote_name}: {got[:64]} != {expected_hash}")
    sh(node, f'mv "$HOME/{remote_dir}/{remote_name}.part" "$HOME/{remote_dir}/{remote_name}"')
    log(node, f"verified {remote_dir}/{remote_name}")


def find_blender_cmd() -> str:
    return (
        'B=""\n'
        'for p in "$HOME/KCL_R263/mnt/Blender.app/Contents/MacOS/Blender" '
        '"$HOME/KCL_R262/mnt/Blender.app/Contents/MacOS/Blender" '
        '"$HOME/KCL_RenderTest_259c/mnt/Blender.app/Contents/MacOS/Blender" '
        '"/Applications/Blender.app/Contents/MacOS/Blender"; do\n'
        '  if [ -x "$p" ]; then B="$p"; break; fi\n'
        'done\n'
        'if [ -z "$B" ]; then echo "NO_BLENDER"; exit 6; fi\n'
    )


def launch_r263(nodes, custom_ranges=None):
    scene_hash = sha256_file(SCENE_R263)
    script_hash = sha256_file(SCRIPT_R263)
    log(f"R263 Scene SHA-256: {scene_hash[:16]}... ({SCENE_R263.stat().st_size / 1048576:.1f} MB)")

    def worker(node):
        if custom_ranges and node in custom_ranges:
            start_f, end_f = custom_ranges[node]
        else:
            _, _, start_f, end_f = JOBS[node]
        try:
            upload_verified(node, "KCL_R263", SCRIPT_R263, "render_mac.py", script_hash)
            upload_verified(node, "KCL_R263", SCENE_R263, "scene.blend", scene_hash)
            cmd = (
                find_blender_cmd()
                + 'cd "$HOME/KCL_R263" || exit 3\n'
                + 'if pgrep -ix Blender >/dev/null 2>&1; then echo "ALREADY_RUNNING"; exit 0; fi\n'
                + 'rm -f pause frames/*.part.png\n'
                + f'echo "=== LAUNCH R263 {start_f}-{end_f} $(date) ===" >> batch.log\n'
                + f'nohup "$B" -b --disable-autoexec "$PWD/scene.blend" --python-exit-code 1 '
                + f'-P "$PWD/render_mac.py" -- {start_f} {end_f} 1 >> batch.log 2>&1 </dev/null &\n'
                + 'PID=$!\n'
                + 'echo "$PID" > render.pid\n'
                + 'sleep 2\n'
                + 'ps -p "$PID" -o pid=,comm= || echo "EXITED_EARLY"\n'
            )
            res = sh(node, cmd, timeout=45).strip()
            log(node, f"launched R263 frames {start_f}-{end_f}: {res}")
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
        remote_dir, prefix, start_f, end_f = JOBS[node]
        try:
            cmd = (
                f'cd "$HOME/{remote_dir}" 2>/dev/null || {{ echo "NO_DIR"; exit 0; }}\n'
                'PROC=$(pgrep -ix Blender | tr "\\n" "," | sed "s/,$//")\n'
                f'DONE_CNT=$(ls frames/{prefix}_*.png 2>/dev/null | wc -l | tr -d " ")\n'
                'DISK=$(df -h ~ | awk "NR==2{print \\$4}")\n'
                'LAST=$(grep -E "^(PROFILE|START|DONE|COMPLETE|PAUSED|Error:|Traceback)" batch.log 2>/dev/null | tail -3)\n'
                'echo "PROC=${PROC:-STOPPED} DONE=$DONE_CNT DISK=$DISK"\n'
                'echo "$LAST"\n'
            )
            out = sh(node, cmd, timeout=25).strip()
            return (node, f"{prefix} {start_f}-{end_f}", out)
        except Exception as e:
            return (node, f"{prefix} {start_f}-{end_f}", f"ERR: {e}")

    with cf.ThreadPoolExecutor(max_workers=len(nodes)) as pool:
        for node, label, out in pool.map(worker, nodes):
            print(f"=== {node} ({label}) ===\n{out}\n", flush=True)


def pull(nodes):
    OUT_R263.mkdir(parents=True, exist_ok=True)
    OUT_R262.mkdir(parents=True, exist_ok=True)

    def worker(node):
        remote_dir, prefix, start_f, end_f = JOBS[node]
        out_dir = OUT_R263 if prefix == "R263" else OUT_R262
        pat = re.compile(rf"^{re.escape(prefix)}_(\d{{4}})\.png$")
        try:
            listing = sh(
                node,
                f'ls -1 "$HOME/{remote_dir}/frames"/{prefix}_*.png 2>/dev/null || true',
                timeout=30,
            ).splitlines()
            in_range = []
            for remote_path in listing:
                name = Path(remote_path).name
                m = pat.match(name)
                if not m:
                    continue
                fnum = int(m.group(1))
                if start_f <= fnum <= end_f:
                    in_range.append(name)
            pulled = 0
            failed = 0
            for name in in_range:
                dst = out_dir / name
                if dst.exists() and dst.stat().st_size > 100000:
                    continue
                tmp = out_dir / f"{name}.{node}.part"
                ok = False
                for attempt in range(2):
                    try:
                        if tmp.exists():
                            tmp.unlink()
                        run_rc("cp", f"{node}:{remote_dir}/frames/{name}", str(tmp.resolve()), timeout=90)
                        if tmp.exists() and tmp.stat().st_size > 100000:
                            tmp.replace(dst)
                            pulled += 1
                            ok = True
                            break
                    except Exception:
                        if tmp.exists():
                            tmp.unlink()
                        if attempt == 0:
                            time.sleep(2)
                if not ok:
                    failed += 1
            msg = f"pulled {pulled} new {prefix} frames (in-range remote: {len(in_range)})"
            if failed:
                msg += f", failed={failed}"
            log(node, msg)
        except Exception as e:
            log(node, f"pull ERR: {e}")

    with cf.ThreadPoolExecutor(max_workers=min(len(nodes), 2)) as pool:
        list(pool.map(worker, nodes))
    r263_cnt = len(list(OUT_R263.glob("R263_*.png")))
    r262_cnt = len(list(OUT_R262.glob("R262_*.png")))
    log(f"LOCAL TOTAL: R263={r263_cnt}, R262={r262_cnt}, combined={r263_cnt + r262_cnt}")


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else "status"
    targets = sys.argv[2:] if len(sys.argv) > 2 else ALL_NODES
    if action == "launch":
        launch_r263(targets)
    elif action == "status":
        status(targets)
    elif action == "pull":
        pull(targets)
    else:
        raise SystemExit(f"Unknown action: {action} (use launch|status|pull)")

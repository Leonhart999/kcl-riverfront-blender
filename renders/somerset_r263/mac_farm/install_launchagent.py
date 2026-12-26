"""Install and load com.kcl.farm.resume LaunchAgent on Mac1-Mac7 for auto-mount and breakpoint resume."""
from pathlib import Path
import concurrent.futures as cf
import subprocess as sp
import sys
import time

RC = "D:/AI/scratch/rc-win-preview/remote-control.exe"
LABEL = "com.kcl.farm.resume"

# node: (dmg_rel, mnt_rel, wdir_rel, prefix, start_frame, end_frame, step)
NODE_JOBS = {
    "Mac1": ("KCL_RenderTest_259c/blender.dmg", "KCL_RenderTest_259c/mnt", "KCL_R263", "R263", 1, 270, 1),
    "Mac2": ("KCL_RenderTest_259c/blender.dmg", "KCL_RenderTest_259c/mnt", "KCL_R263", "R263", 271, 277, 1),
    "Mac3": ("KCL_RenderTest_259c/blender.dmg", "KCL_RenderTest_259c/mnt", "KCL_R263", "R263", 1321, 1350, 1),
    "Mac4": ("KCL_R262/blender.dmg", "KCL_R262/mnt", "KCL_R263", "R263", 1272, 1295, 1),
    "Mac5": ("KCL_R262/blender.dmg", "KCL_R262/mnt", "KCL_R263", "R263", 278, 300, 1),
    "Mac6": ("KCL_R262/blender.dmg", "KCL_R262/mnt", "KCL_R263", "R263", 1296, 1320, 1),
    "Mac7": ("KCL_R263/blender.dmg", "KCL_R263/mnt", "KCL_R263", "R263", 1071, 1271, 1),
}

RESUME_SCRIPT = r'''#!/bin/sh
set -u
export PATH="/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin"

log() {
  printf '%s %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*"
}

if [ -f "$HOME/KCL_farm_disabled" ]; then
  exit 0
fi

ENV_FILE="$HOME/KCL_farm_job.env"
if [ ! -f "$ENV_FILE" ]; then
  log "SKIP: missing $ENV_FILE"
  exit 0
fi

# shellcheck disable=SC1090
. "$ENV_FILE"

if [ -f "$WDIR/pause" ]; then
  exit 0
fi

if pgrep -ix Blender >/dev/null 2>&1; then
  exit 0
fi

# Check if all target frames are already rendered (>100KB)
MISSING=$(python3 - "$WDIR/frames" "$PREFIX" "$START_FRAME" "$END_FRAME" "$STEP" << 'PY'
import sys
from pathlib import Path
frames_dir, prefix, s, e, step = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
missing = 0
for f in range(s, e + 1, step):
    p = frames_dir / f"{prefix}_{f:04d}.png"
    if not (p.is_file() and p.stat().st_size > 100000):
        missing += 1
print(missing)
PY
)

if [ "${MISSING:-1}" = "0" ]; then
  exit 0
fi

mkdir -p "$MNT" "$WDIR/frames"
B="$MNT/Blender.app/Contents/MacOS/Blender"
if [ ! -x "$B" ]; then
  if [ ! -f "$DMG" ]; then
    log "ERROR: DMG not found: $DMG"
    exit 1
  fi
  log "Mounting $DMG -> $MNT"
  hdiutil attach -nobrowse -readonly -mountpoint "$MNT" "$DMG" >/dev/null 2>&1
  sleep 2
fi

if [ ! -x "$B" ]; then
  log "ERROR: Blender executable not found after mount: $B"
  exit 1
fi

cd "$WDIR" || exit 3
rm -f frames/*.part.png
log "Resuming $PREFIX $START_FRAME-$END_FRAME (missing=$MISSING)"
echo "=== AUTO_RESUME $PREFIX $START_FRAME-$END_FRAME $(date) ===" >> batch.log
nohup "$B" -b --disable-autoexec "$WDIR/scene.blend" --python-exit-code 1 \
  -P "$WDIR/render_mac.py" -- "$START_FRAME" "$END_FRAME" "$STEP" >> batch.log 2>&1 </dev/null &
PID=$!
echo "$PID" > render.pid
sleep 2
if ps -p "$PID" >/dev/null 2>&1; then
  log "Launched Blender PID=$PID"
else
  log "WARNING: Blender PID=$PID exited early"
fi
'''


def install_node(node: str):
    dmg_rel, mnt_rel, wdir_rel, prefix, start_f, end_f, step = NODE_JOBS[node]
    shell_payload = f'''set -e
mkdir -p "$HOME/Library/LaunchAgents"

cat > "$HOME/KCL_farm_job.env" << 'EOF_ENV'
DMG="$HOME/{dmg_rel}"
MNT="$HOME/{mnt_rel}"
WDIR="$HOME/{wdir_rel}"
PREFIX="{prefix}"
START_FRAME={start_f}
END_FRAME={end_f}
STEP={step}
EOF_ENV

cat > "$HOME/KCL_farm_resume.sh" << 'EOF_SH'
{RESUME_SCRIPT}EOF_SH
chmod +x "$HOME/KCL_farm_resume.sh"

PLIST="$HOME/Library/LaunchAgents/{LABEL}.plist"
cat > "$PLIST" << EOF_PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>{LABEL}</string>
  <key>ProgramArguments</key>
  <array>
    <string>/bin/sh</string>
    <string>$HOME/KCL_farm_resume.sh</string>
  </array>
  <key>RunAtLoad</key>
  <true/>
  <key>StartInterval</key>
  <integer>300</integer>
  <key>AbandonProcessGroup</key>
  <true/>
  <key>StandardOutPath</key>
  <string>$HOME/KCL_farm_resume.log</string>
  <key>StandardErrorPath</key>
  <string>$HOME/KCL_farm_resume.log</string>
</dict>
</plist>
EOF_PLIST

plutil -lint "$PLIST"
UID_NUM=$(id -u)
launchctl bootout "gui/$UID_NUM/{LABEL}" 2>/dev/null || true
launchctl bootstrap "gui/$UID_NUM" "$PLIST"
echo "LOADED=$(launchctl list | grep '{LABEL}' || echo NOT_FOUND)"
echo "BLENDER_PID=$(pgrep -ix Blender | tr '\\n' ',' | sed 's/,$//')"
'''
    r = sp.run(
        [RC, "exec", node, "--shell", "sh", "--timeout", "30", "--stdin"],
        input=shell_payload.encode("utf8"),
        capture_output=True,
        timeout=50,
        creationflags=getattr(sp, "CREATE_NO_WINDOW", 0),
    )
    out = r.stdout.decode("utf8", "replace").strip()
    err = r.stderr.decode("utf8", "replace").strip()
    return node, r.returncode, out, err


if __name__ == "__main__":
    targets = sys.argv[1:] or list(NODE_JOBS.keys())
    with cf.ThreadPoolExecutor(max_workers=len(targets)) as pool:
        for node, rc, out, err in pool.map(install_node, targets):
            print(f"=== {node} (rc={rc}) ===", flush=True)
            if out:
                print(out, flush=True)
            if err:
                print("STDERR:", err, flush=True)

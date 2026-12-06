#!/usr/bin/env bash
# update.sh test: a user on an older version updates; a broken update must roll back.
# Usage: tests/update_test.sh <old-commit>     (run from the repository root)
set -u
REPO="$(cd "$(dirname "$0")/.." && pwd)"
OLD="${1:-0755f5f}"
NEW=$(git -C "$REPO" rev-parse HEAD)
FAIL=0
pass() { echo "PASS $*"; }
fail() { echo "FAIL $*"; FAIL=1; }
T=$(mktemp -d)
cp "$REPO/tests/fake_server.py" "$T/" 2>/dev/null || cat > "$T/fake_server.py" <<'EOF'
import sys, time
print("[00:00:01] [Server thread/INFO]: Done (1.0s)! For help, type \"help\"", flush=True)
for line in sys.stdin:
    if line.strip() == "stop":
        print("Stopping server", flush=True); time.sleep(0.3); sys.exit(0)
    print("echo " + line.strip(), flush=True)
EOF
git clone -q --bare "$REPO" "$T/remote.git"
git -C "$T/remote.git" symbolic-ref HEAD refs/heads/main
git -C "$T/remote.git" update-ref refs/heads/main "$OLD"
export HOME="$T/home" MCPANEL_HOME="$T/home/mcpanel"; unset PYTHONPATH; mkdir -p "$HOME"
V="$HOME/.local/share/mcpanel/venv/bin/python"
git clone -q "$T/remote.git" "$HOME/mcpanel-src" && cd "$HOME/mcpanel-src" && ./install.sh --no-service >/dev/null 2>&1 \
  && pass "old version installed: $($HOME/.local/bin/mcpanel --version)" || { fail "install old version"; exit 1; }
(cd / && "$V" - "$T" <<'EOF'
import json, sys, time, zipfile
from mcpanel import paths, instances, props, control
T = sys.argv[1]; paths.ensure_dirs()
for iid, port, vj in (("live", 25565, False), ("voicy", 25566, True)):
    i = instances.Instance(id=iid, name=iid.title(), loader="fabric", mc_version="1.21.1",
        java_path=sys.executable, launch_mode="script", launch_target="start.sh")
    for d in (i.server_dir / "mods", i.logs_dir, i.backups_dir): d.mkdir(parents=True)
    (i.server_dir / "start.sh").write_text(f"exec {sys.executable} {T}/fake_server.py\n")
    props.write_props(i.props_file, {"server-port": str(port)}); i.accept_eula(); i.save()
    if vj:
        with zipfile.ZipFile(i.server_dir / "mods" / "voicechat-fabric.jar", "w") as z:
            z.writestr("fabric.mod.json", json.dumps({"id": "voicechat"}))
control.start("live"); time.sleep(2)
EOF
)
st() { (cd / && "$V" -c "from mcpanel import control; s=control.read_status('$1'); print(s.get('$2'))"); }
[ "$(st live state)" = running ] && pass "a server is running before the update" || fail "server not running"
before=$(st live started_at)
# A) update to the new version
git -C "$T/remote.git" update-ref refs/heads/main "$NEW"
out=$(git pull -q --ff-only && ./update.sh --restart-servers 2>&1); echo "$out" | sed 's/\x1b\[[0-9;]*m//g' | sed 's/^/    /'
want=$(cd "$REPO" && python3 -c "import re;print(re.search(r'__version__ = .(.+).', open('mcpanel/__init__.py').read()).group(1))")
[ "$($HOME/.local/bin/mcpanel --version)" = "mcpanel $want" ] && pass "updated to $want" || fail "version after update: $($HOME/.local/bin/mcpanel --version)"
echo "$out" | grep -q "program files load" && pass "update ran the install check" || fail "no install check"
grep -q "^port=24454" "$MCPANEL_HOME/servers/voicy/server/config/voicechat/voicechat-server.properties" 2>/dev/null \
  && pass "existing server got a voice chat port" || fail "voice port not set up"
sleep 3
[ "$(st live state)" = running ] && [ "$(st live started_at)" != "$before" ] && pass "running server was restarted on the new version" \
  || fail "running server not restarted ($(st live state))"
# B) broken update -> automatic rollback
W="$T/work"; git clone -q "$T/remote.git" "$W" && cd "$W"
echo "this is not python (" >> mcpanel/voice.py
git -c user.name=t -c user.email=t@t commit -qam "broken" && git push -q origin HEAD:main
cd "$HOME/mcpanel-src"; ./update.sh --no-restart >"$T/b.log" 2>&1; rc=$?
[ $rc -ne 0 ] && pass "broken update is reported (exit $rc)" || fail "broken update exited 0"
grep -q "Rolling back" "$T/b.log" && [ "$($HOME/.local/bin/mcpanel --version)" = "mcpanel $want" ] \
  && pass "broken update rolled back to $want automatically" || { fail "no rollback"; cat "$T/b.log"; }
[ "$(st live state)" = running ] && pass "running server untouched by the failed update" || fail "server affected"
(cd / && "$V" -c 'from mcpanel import control; control.stop("live")'); sleep 2
[ $FAIL -eq 0 ] && echo "update test: all passed" || echo "update test: FAILED"
exit $FAIL

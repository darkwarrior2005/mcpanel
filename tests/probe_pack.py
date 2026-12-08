"""Probe: install + start one Modrinth modpack for real and report everything."""
import os, sys, time, traceback
from pathlib import Path
os.environ.setdefault("MCPANEL_HOME", str(Path.home() / "mcpanel-probe"))
OUT = Path(os.environ.get("REPORT_DIR", "probe")).resolve(); OUT.mkdir(parents=True, exist_ok=True)
from mcpanel import control, modrinth, paths, provision, voice
paths.ensure_dirs()
L = []
def log(m): print(m, flush=True); L.append(str(m))
def save(): (OUT / "probe.md").write_text("\n".join(L))
slug = os.environ.get("PROBE_SLUG", "fearnightfall")
ver = modrinth.versions(slug)[0]
log(f"## {slug} {ver['version_number']}")
import json as _j, zipfile as _z
from mcpanel import net as _net
_f = modrinth.primary_file(ver); _mp = paths.CACHE_DIR / ("x-" + _f["filename"]); _net.download(_f["url"], _mp)
with _z.ZipFile(_mp) as zz:
    _names = zz.namelist(); _idx = _j.loads(zz.read("modrinth.index.json"))
log("top-level folders in .mrpack: " + str(sorted({n.split("/")[0] for n in _names})))
for kw in os.environ.get("PROBE_FIND", "horror").split(","):
    log(f"zip entries containing {kw!r}: " + str([n for n in _names if kw.lower() in n.lower()][:20]))
    log(f"index files containing {kw!r}: " + str([(x["path"], x.get("env")) for x in _idx["files"] if kw.lower() in x["path"].lower()]))
log("client-overrides mods: " + str([n for n in _names if n.startswith("client-overrides/mods/")][:60]))
t = time.time()
try:
    inst = provision.create_server("Probe Pack", "modrinth", {"project_id": slug, "version_id": ver["id"],
        "title": slug}, 8192, 25565, True, log=log, progress=lambda d, t: None)
    log(f"INSTALL OK in {time.time()-t:.0f}s: {inst.describe()} {inst.loader_version} java {inst.java_major} launch {inst.launch_mode} {inst.launch_target}")
except Exception as e:
    log(f"INSTALL FAILED: {type(e).__name__}: {e}\n{traceback.format_exc()}"); save(); sys.exit(1)
log("voice: " + str(voice.summary(inst)))
control.start(inst, wait=15)
end = time.time() + 900
while time.time() < end and control.read_status(inst).get("state") not in ("running", "crashed", "stopped"):
    time.sleep(3)
st = control.read_status(inst)
log(f"## state after start: {st.get('state')} exit={st.get('exit_code')} after {time.time()-t:.0f}s")
if st.get("state") == "running":
    time.sleep(45)
    log("voice status: " + str(control.read_status(inst).get("voice")))
    control.stop(inst)
    for _ in range(120):
        if not control.is_running(inst): break
        time.sleep(2)
    log(f"stopped: {control.read_status(inst).get('state')} exit={control.read_status(inst).get('exit_code')}")
con = (inst.logs_dir / "console.log").read_text(errors="replace")
(OUT / "console.log").write_text(con[-500000:])
cr = inst.server_dir / "crash-reports"
for p in (cr.glob("*.txt") if cr.exists() else []):
    (OUT / p.name).write_text(p.read_text(errors="replace"))
log("## error-ish lines")
for l in [l for l in con.splitlines() if any(k in l for k in ("ERROR", "Caused by", "FATAL", "[mcpanel]", "Exception"))][:60]:
    log("   " + l[:300])
save()

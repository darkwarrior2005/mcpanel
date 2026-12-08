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
kind = os.environ.get("PROBE_KIND", "modrinth")
t = time.time()
try:
    if kind == "import":
        src = os.environ["PROBE_SOURCE"]
        log(f"## Import {src}")
        inst = provision.create_server("Probe Pack", "import", {"source": src}, 8192, 25565, True,
                                       log=log, progress=lambda d, t: None)
    else:
        slug = os.environ.get("PROBE_SLUG", "fearnightfall")
        ver = modrinth.versions(slug)[0]
        log(f"## {slug} {ver['version_number']}")
        inst = provision.create_server("Probe Pack", "modrinth", {"project_id": slug, "version_id": ver["id"],
            "title": slug}, 8192, 25565, True, log=log, progress=lambda d, t: None)
    log(f"INSTALL OK in {time.time()-t:.0f}s: {inst.describe()} {inst.loader_version} java {inst.java_major} launch {inst.launch_mode} {inst.launch_target}")
    sd = inst.server_dir
    log("server folder: " + ", ".join(sorted(p.name for p in sd.iterdir())))
    log(f"mods: {len(list((sd / 'mods').glob('*.jar')))}")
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
from mcpanel.runner import summarize_crash
for p in (sorted(cr.glob("*.txt")) if cr.exists() else []):
    t = p.read_text(errors="replace")
    (OUT / p.name).write_text(t)
    log(f"## {p.name}")
    for l in summarize_crash(t, 40):
        log("   " + l)
log("## error-ish lines")
for l in [l for l in con.splitlines() if any(k in l for k in ("ERROR", "Caused by", "FATAL", "[mcpanel]", "Exception"))][:60]:
    log("   " + l[:300])
save()

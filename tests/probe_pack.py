"""Probe: install + start one modpack for real and report everything (used for debugging)."""
import json, os, sys, time, traceback, zipfile
from pathlib import Path
os.environ.setdefault("MCPANEL_HOME", str(Path.home() / "mcpanel-probe"))
OUT = Path(os.environ.get("REPORT_DIR", "probe")).resolve(); OUT.mkdir(parents=True, exist_ok=True)
from mcpanel import control, modrinth, net, paths, provision, voice, instances  # noqa
paths.ensure_dirs()
lines = []
def log(m):
    print(m, flush=True); lines.append(str(m))

query = os.environ.get("PROBE_QUERY", "fear nightfall")
log(f"## Modrinth search: {query!r}")
hits = modrinth.search(query)
for h in hits[:8]:
    log(f"- {h['title']}  slug={h.get('slug')} id={h['project_id']} loaders={[c for c in h.get('categories', []) if c in ('forge','neoforge','fabric','quilt')]} mc={h.get('versions', [])[-3:]} downloads={h.get('downloads')}")

# --- inspect the pack's mrpack
slug = os.environ.get("PROBE_SLUG", "fearnightfall")
vers = modrinth.versions(slug)
log(f"\n## Versions of {slug}: " + ", ".join(v['version_number'] for v in vers[:6]))
ver = vers[0]
f = modrinth.primary_file(ver)
mp = paths.CACHE_DIR / f["filename"]
net.download(f["url"], mp)
with zipfile.ZipFile(mp) as z:
    idx = json.loads(z.read("modrinth.index.json"))
    names = z.namelist()
log(f"\n## {f['filename']} ({mp.stat().st_size//1024//1024} MB) deps={idx.get('dependencies')}")
files = idx.get("files", [])
envs = {}
hosts = {}
for x in files:
    e = (x.get("env") or {}).get("server", "required(no env)")
    envs[e] = envs.get(e, 0) + 1
    for u in x.get("downloads", []):
        h = u.split("/")[2]; hosts[h] = hosts.get(h, 0) + 1
log(f"files: {len(files)}  server env: {envs}  hosts: {hosts}")
ov_mods = [n for n in names if n.startswith(("overrides/mods/", "server-overrides/mods/")) and n.endswith(".jar")]
log(f"jars inside overrides: {len(ov_mods)}")
for n in ov_mods[:80]:
    log(f"   {n}")
log("top-level override dirs: " + ", ".join(sorted({n.split('/')[1] for n in names if n.startswith('overrides/') and n.count('/') > 1})))

# --- install exactly like the panel does
log("\n## Install via MCPanel")
t = time.time()
try:
    inst = provision.create_server("Probe Pack", "modrinth",
        {"project_id": slug, "version_id": ver["id"], "title": slug}, 8192, 25565, True, log=log,
        progress=lambda d, t: None)
    log(f"INSTALL OK in {time.time()-t:.0f}s: {inst.describe()} {inst.loader_version} java {inst.java_major} launch {inst.launch_mode} {inst.launch_target}")
except Exception as e:
    log(f"INSTALL FAILED after {time.time()-t:.0f}s: {type(e).__name__}: {e}")
    log(traceback.format_exc())
    (OUT / "probe.md").write_text("\n".join(lines)); sys.exit(1)

log("voice: " + str(voice.summary(inst)))
log("\n## Start")
control.start(inst, wait=15)
end = time.time() + 900
while time.time() < end and control.read_status(inst).get("state") not in ("running", "crashed", "stopped"):
    time.sleep(3)
st = control.read_status(inst)
log(f"state after start: {st.get('state')} exit={st.get('exit_code')}")
if st.get("state") == "running":
    time.sleep(40)
    log("voice status: " + str(control.read_status(inst).get("voice")))
    control.stop(inst)
    for _ in range(120):
        if not control.is_running(inst): break
        time.sleep(2)
    log(f"stopped: {control.read_status(inst)}")
con = (inst.logs_dir / "console.log").read_text(errors="replace")
(OUT / "console.log").write_text(con[-400000:])
for p in (inst.server_dir / "crash-reports").glob("*.txt") if (inst.server_dir / "crash-reports").exists() else []:
    (OUT / p.name).write_text(p.read_text(errors="replace"))
errs = [l for l in con.splitlines() if any(k in l for k in ("ERROR", "Exception", "Caused by", "FATAL", "mcpanel]"))]
log("\n## Error-ish lines (first 80)")
for l in errs[:80]:
    log("   " + l[:300])
(OUT / "probe.md").write_text("\n".join(lines))

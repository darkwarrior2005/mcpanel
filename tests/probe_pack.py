"""Probe: why do some Modrinth CDN files fail their checksum?"""
import hashlib, json, os, sys, zipfile
from pathlib import Path
import requests, urllib3
os.environ.setdefault("MCPANEL_HOME", str(Path.home() / "mcpanel-probe"))
OUT = Path(os.environ.get("REPORT_DIR", "probe")).resolve(); OUT.mkdir(parents=True, exist_ok=True)
from mcpanel import modrinth, net, paths
paths.ensure_dirs()
L = []
def log(m): print(m, flush=True); L.append(str(m))
log(f"python {sys.version.split()[0]} requests {requests.__version__} urllib3 {urllib3.__version__}")
log(f"default Accept-Encoding sent by requests: {requests.utils.default_headers().get('Accept-Encoding')}")
ver = modrinth.versions("fearnightfall")[0]
f = modrinth.primary_file(ver); mp = paths.CACHE_DIR / f["filename"]; net.download(f["url"], mp)
idx = json.loads(zipfile.ZipFile(mp).read("modrinth.index.json"))
want = ["caelus", "ash_api", "TerraBlender", "JustEnoughProfessions", "Lunar", "Quark"]
for x in idx["files"]:
    if not any(w in x["path"] for w in want):
        continue
    url = x["downloads"][0]; exp = x["hashes"]
    log(f"\n### {x['path']}  size(index)={x.get('fileSize')}")
    for label, hdr in (("default", {}), ("identity", {"Accept-Encoding": "identity"})):
        r = requests.get(url, headers={"User-Agent": net.UA, **hdr}, timeout=60)
        body = r.content
        raw = requests.get(url, headers={"User-Agent": net.UA, **hdr}, timeout=60, stream=True)
        rawbytes = raw.raw.read(decode_content=False)
        log(f"  [{label}] status={r.status_code} type={r.headers.get('Content-Type')} enc={r.headers.get('Content-Encoding')} "
            f"len={len(body)} rawlen={len(rawbytes)} sha1_ok={hashlib.sha1(body).hexdigest()==exp.get('sha1')} "
            f"sha512_ok={hashlib.sha512(body).hexdigest()==exp.get('sha512')} raw_sha1_ok={hashlib.sha1(rawbytes).hexdigest()==exp.get('sha1')}")
    # what does Modrinth's API say about this file?
    try:
        vf = net.get_json(f"https://api.modrinth.com/v2/version_file/{exp['sha1']}?algorithm=sha1")
        log(f"  API knows index sha1 -> version {vf.get('version_number')} files: " + str([(ff['filename'], ff['size']) for ff in vf.get('files', [])]))
    except Exception as e:
        log(f"  API lookup of index sha1: {e}")
(OUT / "probe.md").write_text("\n".join(L))

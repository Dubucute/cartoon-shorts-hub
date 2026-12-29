#!/usr/bin/env python3
"""GitHub Actions Blender render job for paputok explainer (full render chunks).
Triggered via qa_render.py hook when paputok_blender/JOB.json exists.
JOB modes:
  {"mode":"range","start":1,"end":140,"res":"540x960","samples":6,"workers":4}
  {"frames":[2,12.5,...],"res":"540x960","samples":6}   (test stills, legacy)
Frames land in qa_out/ as captioned JPGs for artifact retrieval.
"""
import json, os, shutil, subprocess, sys, time, urllib.request

ROOT = os.getcwd()
JOB = json.load(open("paputok_blender/JOB.json"))
OUT = "qa_out"; os.makedirs(OUT, exist_ok=True)
log = []

def run(cmd, **kw):
    print("+", " ".join(cmd), flush=True)
    r = subprocess.run(cmd, text=True, capture_output=True, **kw)
    print(r.stdout[-3000:]); print(r.stderr[-1500:], file=sys.stderr)
    return r

t_all = time.time()
blender = shutil.which("blender")
if not blender:
    url = JOB.get("blender_url",
        "https://mirrors.ocf.berkeley.edu/blender/release/Blender4.5/blender-4.5.18-linux-x64.tar.xz")
    print("downloading", url, flush=True)
    urllib.request.urlretrieve(url, "/tmp/blender.tar.xz")
    run(["tar", "-xf", "/tmp/blender.tar.xz", "-C", "/tmp"])
    blender = "/tmp/blender-4.5.18-linux-x64/blender"
run(["sudo", "apt-get", "install", "-y", "-qq", "libegl1", "libegl-mesa0"])
ver = run([blender, "--version"]).stdout.splitlines()[0]
log.append(f"Blender: {ver}")
res = JOB.get("res", "540x960"); samples = str(JOB.get("samples", 6))
sys.path.insert(0, "paputok_blender")
import overlay as ov

if JOB.get("mode") == "framelist":
    flist=[int(x) for x in JOB["framelist"]]
    t0=time.time()
    r=run([blender,"-b","--python","paputok_blender/scene.py","--","--framelist",",".join(str(x) for x in flist),"--out",OUT,"--res",res,"--samples",samples])
    jpgs=[]
    for fr in flist:
        p=os.path.join(OUT,f"f_{fr:05d}.png")
        if os.path.exists(p):
            jpgs.append(ov.overlay(p,(fr-1)/30.0)); os.remove(p)
    ok=len(jpgs)==len(flist)
    log.append(f"Framelist {len(jpgs)}/{len(flist)} wall {time.time()-t0:.1f}s")
elif JOB.get("mode") == "range":
    a, b = int(JOB["start"]), int(JOB["end"])
    workers = int(JOB.get("workers", 4))
    total = b - a + 1
    per = (total + workers - 1) // workers
    chunks = [(a + i * per, min(b, a + (i + 1) * per - 1)) for i in range(workers)
              if a + i * per <= b]
    log.append(f"Range {a}-{b} ({total} frames) workers={workers} chunks={chunks}")
    t0 = time.time()
    procs = []
    for i, (ca, cb) in enumerate(chunks):
        cmd = [blender, "-b", "--python", "paputok_blender/scene.py", "--",
               "--range", str(ca), str(cb), "--out", OUT,
               "--res", res, "--samples", samples]
        print("+", " ".join(cmd), flush=True)
        procs.append(subprocess.Popen(cmd, stdout=subprocess.PIPE,
                                      stderr=subprocess.STDOUT, text=True))
    for i, p in enumerate(procs):
        out, _ = p.communicate()
        print(f"--- worker {i} exit={p.returncode}\n", out[-2000:], flush=True)
        log.append(f"worker {i} chunk={chunks[i]} exit={p.returncode}")
    render_secs = time.time() - t0
    jpgs = []
    for fr in range(a, b + 1):
        p = os.path.join(OUT, f"f_{fr:05d}.png")
        if os.path.exists(p):
            jpgs.append(ov.overlay(p, (fr - 1) / 30.0))
            os.remove(p)
    ok = len(jpgs) == total
    log.append(f"Render wall: {render_secs:.1f}s, captioned {len(jpgs)}/{total} frames "
               f"at {res} samples={samples} ({render_secs/max(len(jpgs),1):.2f}s/frame effective)")
else:
    frames = JOB["frames"]
    t0 = time.time()
    r = run([blender, "-b", "--python", "paputok_blender/scene.py", "--",
             "--frames", ",".join(str(f) for f in frames),
             "--out", OUT, "--res", res, "--samples", samples])
    log.append(f"Render wall: {time.time()-t0:.1f}s for {len(frames)} stills")
    jpgs = []
    for t in frames:
        p = os.path.join(OUT, f"frame_{t:05.1f}.png")
        if os.path.exists(p): jpgs.append(ov.overlay(p, float(t)))
    if jpgs: ov.contact_sheet(jpgs, os.path.join(OUT, "contact_sheet.jpg"))
    ok = len(jpgs) == len(frames)
    log.append(f"Frames with captions: {len(jpgs)}/{len(frames)}")

log.append(f"Total job wall (excl. workflow setup): {time.time()-t_all:.1f}s")
audit = "# Paputok Blender render\n\n" + "\n".join(log) + f"\n\nResult: {'PASS' if ok else 'FAIL'}\n"
open(os.path.join(OUT, "AUDIT.md"), "w").write(audit)
json.dump({"ok": ok, "job": JOB, "captioned": len(jpgs)},
          open(os.path.join(OUT, "audit.json"), "w"), indent=1)
print(audit)
sys.exit(0 if ok else 1)

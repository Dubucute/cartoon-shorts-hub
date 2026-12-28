#!/usr/bin/env python3
"""GitHub Actions Blender test-frame job for paputok explainer.
Triggered via qa_render.py when paputok_blender/JOB.json exists (existing
qa-render workflow; no new workflow file needed). Renders test frames,
overlays captions, builds contact sheet + audit into qa_out/, and tries to
commit results back to branch paputok-frames for retrieval."""
import json, os, re, shutil, subprocess, sys, time, urllib.request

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
# 1. Blender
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

# 2. Render frames
frames = JOB["frames"]; res = JOB.get("res", "540x960"); samples = str(JOB.get("samples", 12))
t0 = time.time()
r = run([blender, "-b", "--python", "paputok_blender/scene.py", "--",
         "--frames", ",".join(str(f) for f in frames),
         "--out", OUT, "--res", res, "--samples", samples])
render_secs = time.time() - t0
per = re.findall(r"RENDERED t=([\d.]+) frame=(\d+) secs=([\d.]+)", r.stdout)
log.append(f"Render wall: {render_secs:.1f}s for {len(per)}/{len(frames)} frames at {res} samples={samples}")
for t, fr, s in per: log.append(f"- t={t}s frame={fr}: {s}s")
if per:
    avg = sum(float(s) for _, _, s in per) / len(per)
    log.append(f"Avg {avg:.1f} s/frame -> 45s/1350f single runner ~{avg*1350/60:.0f} min; "
               f"16-way matrix ~{avg*1350/16/60:.1f} min + setup")

# 3. Captions + contact sheet
sys.path.insert(0, "paputok_blender")
import overlay as ov
jpgs = []
for t in frames:
    p = os.path.join(OUT, f"frame_{t:05.1f}.png")
    if os.path.exists(p): jpgs.append(ov.overlay(p, float(t)))
if jpgs: ov.contact_sheet(jpgs, os.path.join(OUT, "contact_sheet.jpg"))
ok = len(jpgs) == len(frames)
log.append(f"Frames with captions: {len(jpgs)}/{len(frames)}")
log.append(f"Total job wall (excl. workflow setup): {time.time()-t_all:.1f}s")
audit = "# Paputok Blender test frames\n\n" + "\n".join(log) + f"\n\nResult: {'PASS' if ok else 'FAIL'}\n"
open(os.path.join(OUT, "AUDIT.md"), "w").write(audit)
json.dump({"ok": ok, "frames": frames, "per_frame": per, "render_secs": render_secs},
          open(os.path.join(OUT, "audit.json"), "w"), indent=1)
print(audit)

# 4. Commit results back for retrieval (best effort; artifact is fallback)
dest = "paputok_blender/qa_out_blender"
if os.path.isdir(dest): shutil.rmtree(dest)
shutil.copytree(OUT, dest)
run(["git", "config", "user.name", "paputok-render-bot"])
run(["git", "config", "user.email", "bot@users.noreply.github.com"])
run(["git", "add", dest])
run(["git", "commit", "-m", "Paputok Blender test frames (Actions render)"])
push = run(["git", "push", "origin", "HEAD:paputok-frames", "--force"])
open(os.path.join(OUT, "PUSH.txt"), "w").write(
    f"push exit={push.returncode}\n{push.stdout}\n{push.stderr}")
print("commit-back push exit:", push.returncode)
sys.exit(0 if ok else 1)

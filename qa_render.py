#!/usr/bin/env python3
"""FLR-like QA renderer for Dubu kit films (frames + contact sheet + audit).

Same idea as the FLR cloud renderer (headless Chromium -> seek(t) -> frame),
but for QA only: renders a handful of still frames instead of the full MP4,
so a fix round can be checked in ~1 minute instead of a full render.

Usage:
  python3 qa_render.py film.html --times 1,3,5,7,26,66,106,266 --out qa_out
  python3 qa_render.py film.html --duration 275.3 --count 12 --out qa_out

Outputs in --out:
  frame_<t>.jpg        one frame per requested time (540x960 default)
  contact_sheet.jpg    labeled grid of all frames
  audit.json           machine-readable audit (auditActions, page errors, ...)
  AUDIT.md             human-readable pass/fail summary

Exit code 0 = PASS, 1 = FAIL (auditActions non-empty, page errors,
seek missing, or a frame failed). Deterministic: no Math.random anywhere;
same film + same times = same frames on any runner.
"""
import os as _os, sys as _sys
if _os.path.exists("paputok_blender/JOB.json"):
    # Blender test-frame job (paputok explainer) via existing QA workflow.
    # Remove paputok_blender/JOB.json to return to normal HTML QA behavior. (v3 slow-mo, HD fanout chunk01 + branch fanout)
    _sys.path.insert(0, "paputok_blender")
    import blender_job  # noqa: F401  (runs job, exits with its status)

import argparse
import json
import os
import sys
from pathlib import Path


def parse_times(args):
    if args.times:
        return [float(x) for x in args.times.split(",") if x.strip()]
    if args.duration and args.count > 1:
        step = args.duration / args.count
        return [round(step * i + step / 2, 2) for i in range(args.count)]
    return [0.5, 1.5, 2.5, 3.5, 4.5]


def make_contact_sheet(frames, out_path, cols=4, thumb_w=270):
    """frames: list of (t, path). Labeled grid via Pillow, ffmpeg fallback."""
    cols = min(cols, len(frames))
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        import subprocess
        rows = (len(frames) + cols - 1) // cols
        inputs, filters = [], []
        for i, (t, p) in enumerate(frames):
            inputs += ["-i", str(p)]
            filters.append(
                f"[{i}:v]scale={thumb_w}:-1,drawtext=text='t={t:g}s':x=8:y=6:"
                f"fontsize=20:fontcolor=yellow:box=1:boxcolor=black@0.6[v{i}]")
        stack = "".join(f"[v{i}]" for i in range(len(frames)))
        filters.append(f"{stack}xstack=inputs={len(frames)}:"
                       f"grid={cols}x{rows}[out]")
        subprocess.check_call(["ffmpeg", "-y", *inputs,
                               "-filter_complex", ";".join(filters),
                               "-map", "[out]", "-frames:v", "1", str(out_path)],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return out_path

    thumbs = []
    for t, p in frames:
        im = Image.open(p).convert("RGB")
        h = int(im.height * thumb_w / im.width)
        im = im.resize((thumb_w, h))
        label_h = 28
        cell = Image.new("RGB", (thumb_w, h + label_h), (18, 18, 18))
        cell.paste(im, (0, label_h))
        d = ImageDraw.Draw(cell)
        d.text((8, 6), f"t={t:g}s", fill=(255, 220, 80))
        thumbs.append(cell)
    rows = (len(thumbs) + cols - 1) // cols
    cw, ch = thumbs[0].width, thumbs[0].height
    sheet = Image.new("RGB", (cols * cw, rows * ch), (18, 18, 18))
    for i, th in enumerate(thumbs):
        sheet.paste(th, ((i % cols) * cw, (i // cols) * ch))
    sheet.save(out_path, quality=88)
    return out_path


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("html", help="Film HTML based on the Dubu kit")
    ap.add_argument("--times", help="Comma-separated seconds, e.g. 1,3,5,7,26")
    ap.add_argument("--duration", type=float, help="Film duration; with --count, spreads frames evenly")
    ap.add_argument("--count", type=int, default=12, help="Frame count when using --duration")
    ap.add_argument("--out", default="qa_out", help="Output directory")
    ap.add_argument("--width", type=int, default=540)
    ap.add_argument("--height", type=int, default=960)
    ap.add_argument("--vendor", help="Dir with three.module.js to route locally (offline/CDN-proof)")
    ap.add_argument("--cols", type=int, default=4, help="Contact sheet columns")
    args = ap.parse_args()

    html_path = Path(args.html).resolve()
    if not html_path.exists():
        print(f"FAIL: {html_path} not found")
        return 1
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    times = parse_times(args)

    audit = {
        "film": html_path.name,
        "size": [args.width, args.height],
        "times": times,
        "auditActions": None,
        "page_errors": [],
        "console_errors": [],
        "seek": False,
        "duration": None,
        "frames": [],
        "pass": False,
    }

    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                  "--ignore-gpu-blocklist", "--no-sandbox"],
        )
        page = browser.new_page(viewport={"width": args.width, "height": args.height},
                                device_scale_factor=1)
        # Route three.js to a local vendor copy when available (same as FLR/CI),
        # so a slow/blocked CDN cannot break QA.
        vendor_dirs = [args.vendor] if args.vendor else []
        vendor_dirs += [str(html_path.parent / "vendor"),
                        str(Path(__file__).resolve().parent / "vendor")]
        for vd in vendor_dirs:
            if vd and (Path(vd) / "three.module.js").exists():
                for name in ("three.module.js", "three.core.js"):
                    f = Path(vd) / name
                    if f.exists():
                        page.route("**/" + name,
                                   (lambda fp: lambda r: r.fulfill(path=fp, content_type="text/javascript"))(str(f)))
                audit["vendor"] = vd
                break
        page.on("pageerror", lambda e: audit["page_errors"].append(str(e)))
        page.on("console", lambda m: audit["console_errors"].append(m.text) if m.type == "error" else None)
        page.goto(html_path.as_uri(), wait_until="domcontentloaded", timeout=120000)
        try:
            page.wait_for_function("typeof window.seek === 'function'", timeout=60000)
            audit["seek"] = True
        except Exception:
            audit["page_errors"].append("window.seek never appeared")
        if audit["seek"]:
            page.evaluate("""() => Promise.race([document.fonts.ready,
              new Promise(r => setTimeout(r, 3000))])""")
            page.evaluate("""() => {
              const h = document.getElementById('hud'); if (h) h.style.display = 'none';
              const ap = document.getElementById('audio-panel'); if (ap) ap.style.display = 'none';
              document.querySelectorAll('select').forEach(s => {
                const w = s.closest('label,div'); (w || s).style.display = 'none'; });
              const sw = document.getElementById('stage-wrap');
              if (sw) { sw.style.width='100vw'; sw.style.height='100vh';
                        sw.style.borderRadius='0'; sw.style.boxShadow='none'; }
              window.dispatchEvent(new Event('resize'));
            }""")
            page.wait_for_timeout(400)
            audit["auditActions"] = page.evaluate(
                "() => window.auditActions ? window.auditActions() : null")
            audit["duration"] = page.evaluate(
                "() => (typeof DURATION === 'number') ? DURATION : null")
            for t in times:
                page.evaluate("(sec) => window.seek(sec)", t)
                page.wait_for_timeout(120)
                name = f"frame_{t:g}.jpg"
                page.screenshot(path=str(out / name), type="jpeg", quality=90, timeout=120000)
                audit["frames"].append({"t": t, "file": name,
                                         "bytes": (out / name).stat().st_size})
                print(f"  frame t={t:g}s -> {name}", flush=True)
        browser.close()

    frames = [(f["t"], out / f["file"]) for f in audit["frames"]]
    if frames:
        make_contact_sheet(frames, out / "contact_sheet.jpg", cols=args.cols)
        audit["contact_sheet"] = "contact_sheet.jpg"

    audit["pass"] = bool(
        audit["seek"]
        and audit["auditActions"] == []
        and not audit["page_errors"]
        and len(audit["frames"]) == len(times)
    )
    (out / "audit.json").write_text(json.dumps(audit, indent=2))
    lines = [
        f"# QA audit — {audit['film']}",
        "",
        f"- Result: **{'PASS' if audit['pass'] else 'FAIL'}**",
        f"- Size: {args.width}x{args.height}, frames: {len(audit['frames'])}/{len(times)}",
        f"- window.seek: {'ok' if audit['seek'] else 'MISSING'}",
        f"- auditActions(): `{audit['auditActions']}` (must be `[]`)",
        f"- DURATION: {audit['duration']}",
        f"- Page errors: {audit['page_errors'] or 'none'}",
        f"- Console errors: {audit['console_errors'][:5] or 'none'}",
        "",
        "Check the contact sheet by eye: identity separation, expressions,",
        "wheelchair seating, prop grips, shadows, hamog edges, captions,",
        "duplicate NPCs, blank flower, final reaction.",
    ]
    (out / "AUDIT.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0 if audit["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())

# First GitHub Actions QA run trigger (2026-12-27).

# HD chunk 16 frames 1261-1344

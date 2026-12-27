# QA Renderer — FLR-style, frames lang (hindi full MP4)

## Bakit
Ang FLR (`https://flr-render.notdubu.workers.dev`) ay Cloudflare endpoint →
GitHub Actions backend na nagre-render ng buong MP4. Mabagal iyon para sa
bawat fix round. Ang QA renderer ay parehong idea — headless Chromium,
`window.seek(t)`, screenshot — pero **ilang frames lang + contact sheet +
audit**, kaya ~1 minuto lang ang check bago ang totoong FLR render.

## Gamit (local)
```sh
pip install playwright pillow
python -m playwright install chromium

# Tukoy na oras (hal. Ep1 key beats):
python3 qa_render.py film_ep1_full_v2.html \
  --times 1,3,5,7,14,26,66,106,146,186,231,266 --out qa_out

# O pantay na kalat sa buong duration:
python3 qa_render.py film.html --duration 275.3 --count 12 --out qa_out
```

## Output (`qa_out/`)
- `frame_<t>.jpg` — bawat frame, 540×960 default (`--width/--height`)
- `contact_sheet.jpg` — labeled grid, ito ang ipapasa kay boss/Boo/Jeng
- `audit.json` — machine-readable: `auditActions`, page/console errors,
  `DURATION`, frame list
- `AUDIT.md` — PASS/FAIL summary

**PASS** lang kung: may `window.seek`, `auditActions() == []`, walang page
errors, at kumpleto ang frames. Exit code 1 kapag FAIL (pang-CI gate).

## GitHub Actions
`.github/workflows/qa-render.yml` — i-copy sa repo na may `qa_render.py` at
film HTML. `workflow_dispatch` (piliin ang film + times) o auto sa push ng
HTML. Artifact na `qa-render` ang contact sheet + frames + audit; nagfe-fail
ang job kapag FAIL ang audit. Ito ang parehong GitHub Actions na ginagamit
ng FLR sa likod — QA frames lang ang trabaho dito, hindi full render.

## Rules (pareho sa FLR/kit)
- Deterministic: walang `Math.random()` sa set/camera/`renderAt` — parehong
  frame sa bawat runner.
- I-route ang three.js sa local `vendor/` kung meron (CDN-proof), gaya ng
  `render_mp4.py`.
- Huwag ilagay ang commercial Drive BGM sa kahit anong public repo/ZIP.
  QA frames ay walang audio, kaya safe.
- Ang contact sheet ay **hindi** patunay na napanood ang video — frames
  lang ang na-check. Sabihin nang tapat kung ano ang nakita.
- Pag PASS na ang QA at aprub ang frames, saka pa lang ang full render sa
  FLR endpoint (huwag direct GitHub push para sa final MP4, ayon sa kit).

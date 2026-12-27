# Dubu QA Renderer

FLR-like QA for Dubu animated shorts: headless Chromium `window.seek(t)`
frames + labeled contact sheet + `auditActions()` audit, via GitHub Actions.
Frames lang ito, hindi full MP4 — pang-check ng fix round bago ang totoong
FLR render.

- Workflow: `.github/workflows/qa-render.yml` (workflow_dispatch o push ng HTML)
- Script: `qa_render.py`
- Test film: `film.html` (Ep1 v4, walang audio/BGM)
- Artifact: `qa-render` (contact_sheet.jpg + frames + AUDIT.md/audit.json)

Walang copyrighted/Drive BGM dito — QA frames ay silent. Final MP4 ay sa
FLR endpoint pa rin, Drive BGM local remux lang.

First QA run: 2026-12-27, run #1 success in 2m5s, audit PASS.

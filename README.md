# Lab 11: Interactive virtual gallery (Three.js)

Samuel Collins · Computer Vision · Clark Atlanta University. Repo: https://github.com/srcollins785/cv-lab11-vr-gallery · Demo video: [demo/Lab11_Demo.mp4](https://github.com/srcollins785/cv-lab11-vr-gallery/blob/main/demo/Lab11_Demo.mp4) (4:21, synthetic narration) · Report: `report/Report.pdf` (source `report/Report.md`, generated from saved results).

Desktop prototype: a room with three exhibits, scale references (1 m ruler, labeled 1 m cube), perspective/orthographic camera, simulated head movement (mouse/keyboard, **not** a tracked headset), click-to-select interaction, depth-cue props, and a scripted frame-time benchmark.

## Requirements
macOS (tested), Node 25 (only for `tests/pose.test.mjs`), Python 3.12, Google Chrome (Playwright drives the installed Chrome via `channel="chrome"`), ffmpeg (demo only). Three.js r170 is vendored in `app/vendor/` (MIT, `THREE_LICENSE`). No npm install needed.

    python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt

## Run the app
    .venv/bin/python scripts/serve.py            # http://127.0.0.1:8011/index.html

Controls: **drag** = turn (simulated head, yaw/pitch) · **A / D** = lateral translation, clamped to ±1 m · **arrow keys** = turn · **click** an exhibit = select (gold + label panel) · **Esc** = deselect · **R** = reset to the exact start pose · **O** = orthographic/perspective toggle · **H** = hide annotations.
URL options: `?scale=` (render scale, default 1), `?shadow=` (shadow-map size, default 2048), `?seg=` (mesh segments, default 128), `?bench=1` (scripted path, no input).

Units meters; +X right, +Y up, camera looks along −Z. Start pose (0, 1.6, 0), yaw 0, pitch −0.12 rad.

## Reproduce results (server must be running)
    .venv/bin/python scripts/capture_evidence.py                                    # screenshots + numeric check, parallax, ortho, reset, click -> results/evidence.json, results/shots/
    .venv/bin/python scripts/run_bench.py baseline_scale3 "scale=3&shadow=2048&seg=128" 3 3 30    # 3 runs x 30 s, 3 s warm-up excluded
    .venv/bin/python scripts/run_bench.py optimized_scale1 "scale=1&shadow=2048&seg=128" 3 3 30
    .venv/bin/python scripts/analyze_bench.py                                       # results/bench_summary.csv|json
    .venv/bin/python scripts/make_figures.py                                        # plots/
    .venv/bin/python scripts/generate_report.py                                     # report/Report.{md,html,pdf}
    .venv/bin/python -m pytest -q tests

Frame-time CSVs: `results/frames_<config>_run<N>.csv` with columns `t_s, interval_ms, cpu_render_ms`. `interval_ms` is the rAF-to-rAF interval of the application, with a 1-pixel `readPixels` per frame that forces the GPU to finish (so it includes GPU work). It is not display scan-out time and not motion-to-photons latency. Timer resolution ≈ 0.05-0.1 ms. Numbers depend on the machine (here: Apple M4 Max, Chrome ANGLE/Metal); rerunning gives different absolute values.

## Demo video
https://github.com/srcollins785/cv-lab11-vr-gallery/blob/main/demo/Lab11_Demo.mp4 (also in the ZIP as `demo/Lab11_Demo.mp4`)

`demo/Lab11_Demo.mp4` (recorded at 1280x808 and cropped to the 1280x720 canvas), real mouse/keyboard input recorded from the app, with captions and a **synthetic** narration (macOS `say`, voice "Samantha"; not a human recording). Rebuild: `.venv/bin/python demo/record_demo.py`.

## Layout
`app/` (index.html, `src/main.js`, `src/pose.js` shared math, `vendor/`) · `scripts/` · `tests/` · `results/` · `plots/` · `report/` · `demo/` · `PLAN.md`.

## Credits and disclosure
Three.js (MIT) is the only third-party code; no external assets. Code, tests and report were written with an AI assistant (Claude) and reviewed by me. Reading: S. M. LaValle, *Virtual Reality* (§1.1, 2.1-2.2, 3.1-3.5, 6.1, 7.4, 9.3, 10.2-10.3, 12.3).

"""Record the demo: real mouse/keyboard input driving app/, with burned-in captions (no voice-over). Output demo/Lab11_Demo.mp4.
Needs the server (scripts/serve.py) running and ffmpeg."""
import json, pathlib, subprocess, shutil
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parents[1]; D = ROOT / "demo"; tmp = D / "_rec"; shutil.rmtree(tmp, ignore_errors=True)
S = json.load(open(ROOT / "results/bench_summary.json"))["rows"]
agg = lambda c, k: sum(r[k] for r in S if r["config"] == c) / 3
E = json.load(open(ROOT / "results/evidence.json")); pa = E["parallax"]; orr = E["ortho"]

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--use-angle=metal", "--ignore-gpu-blocklist"])
    ctx = b.new_context(viewport={"width": 1280, "height": 808}, record_video_dir=str(tmp), record_video_size={"width": 1280, "height": 808})
    pg = ctx.new_page(); pg.goto("http://127.0.0.1:8011/index.html"); pg.wait_for_function("window.lab")
    pg.evaluate("""(()=>{const c=document.createElement('div');c.id='cap';c.style.cssText='position:absolute;left:50%;transform:translateX(-50%);top:120px;max-width:900px;background:#000d;color:#fff;padding:10px 16px;border-radius:8px;font:17px/1.35 system-ui;text-align:center;z-index:9';document.getElementById('stage').appendChild(c);window.cap=t=>{c.textContent=t;c.style.display=t?'block':'none'}})()""")
    cap = lambda t: pg.evaluate("t=>cap(t)", t); W = pg.wait_for_timeout
    cap("Lab 11: virtual gallery (Three.js r170). Desktop prototype: head movement is SIMULATED with mouse/keyboard. Units: meters, +X right, +Y up, camera looks along -Z."); W(9000)
    cap("Navigation: dragging the mouse turns the simulated head (yaw/pitch, orientation only)."); pg.mouse.move(640, 400); pg.mouse.down()
    for i in range(40): pg.mouse.move(640 - i * 6, 400 - i, steps=1); W(40)
    for i in range(40): pg.mouse.move(400 + i * 12, 360 + i, steps=1); W(40)
    pg.mouse.up(); W(1500)
    cap("A / D = controlled lateral translation, clamped to +/-1 m of the start (position changes in the HUD)."); pg.keyboard.down("d"); W(3500); pg.keyboard.up("d"); W(800)
    cap("Holding D longer does not exceed +1.00 m: the clamp works."); pg.keyboard.down("d"); W(2500); pg.keyboard.up("d"); W(1500)
    pg.keyboard.down("a"); W(4500); pg.keyboard.up("a"); W(800)
    cap("R = reset: restores exactly the start pose (0, 1.6, 0), yaw 0, pitch -0.12 rad."); pg.keyboard.press("r"); W(5000)
    cap("Interaction: click an exhibit -> it turns gold and a label panel appears (name, size, distance). Esc deselects."); W(3500)
    for i in (0, 1, 2):
        x, y = pg.evaluate(f"lab.px({[[1.2,1.35,-3],[-0.4,1.35,-6],[1.0,1.35,-10]][i]})"); pg.mouse.click(x, y); W(4500)
    pg.keyboard.press("Escape"); W(1500)
    cap("Scale references: 1 m ruler on the floor and a labeled 1 m cube. Annotation labels mark depth-cue features (H toggles them)."); W(7000)
    cap(f"Cue 1, perspective: equal 0.5 m cubes at z=-4 and z=-8 appear {E['size']['measured_h_ratio']:.2f}x different in height (depth ratio {E['size']['depth_B_cam']/E['size']['depth_A_cam']:.2f})."); W(9000)
    cap("Cue 2, occlusion: the purple column hides part of the far cube; the near sphere hides the wall and exhibits behind it."); W(9000)
    cap(f"Cue 3, motion parallax: translate +0.5 m with objects stationary. Near marker moved {pa['near_dx_px']:.1f} px, far marker {pa['far_dx_px']:.1f} px (pinhole prediction {pa['pred_near_dx_px']:.1f} / {pa['pred_far_dx_px']:.1f})."); W(5000)
    pg.keyboard.down("d"); W(3000); pg.keyboard.up("d"); W(3000); pg.keyboard.down("a"); W(3000); pg.keyboard.up("a"); W(2500)
    pg.keyboard.press("r"); W(800)
    cap("Controlled comparison: press O for orthographic projection with fixed framing. Relative size is gone."); pg.keyboard.press("o"); W(8000)
    cap(f"Ortho + same translation: near marker {orr['near_dx_px']:.1f} px, far marker {orr['far_dx_px']:.1f} px: parallax no longer depends on depth. Occlusion and shadows remain."); pg.keyboard.down("d"); W(3000); pg.keyboard.up("d"); W(6000)
    pg.keyboard.press("o"); pg.keyboard.press("r"); W(800)
    cap("Stereo (not implemented): two eyes would render from viewpoints ~64 mm apart, giving disparity f*IPD/Z; one image shown to both eyes gives zero disparity."); W(9000)
    cap("Measured implementation: scripted camera path (x = sin(2 pi t/10), yaw = 0.35 sin(2 pi t/15)), 3 s warm-up excluded, 30 s runs x 3."); pg.evaluate("lab.runBench(1, 14)")
    cap("Scripted benchmark path running (14 s excerpt shown; the real runs are 3 x 30 s from scripts/run_bench.py)."); W(15500)
    cap(f"Results (interval between app frames, GPU-synced): baseline 3840x2160 median {agg('baseline_scale3','median_ms'):.2f} ms, p95 {agg('baseline_scale3','p95_ms'):.2f} ms; optimized 1280x720 median {agg('optimized_scale1','median_ms'):.2f} ms, p95 {agg('optimized_scale1','p95_ms'):.2f} ms."); W(12000)
    cap(f"90 Hz budget = 1000/90 = {1000/90:.2f} ms. Both configurations are far under it on this GPU. Only the render scale changed; originals preserved in results/."); W(10000)
    cap("Frame time is not motion-to-photons latency: sensor + filtering, app update, GPU/compositor buffering and display scan-out all add delay. Prediction and timewarp (LaValle 7.4) reduce it."); W(11000)
    cap("Limits: orientation-only mouse input; no stereo, lens distortion, or real tracking; one GPU. Comfort: capped, constant-speed lateral motion; no headset used."); W(11000)
    cap("Summary of controls: drag = turn, A/D = lateral, R = reset, click = select, Esc = deselect, O = ortho, H = annotations."); W(6000)
    vid = pg.video; ctx.close(); path = vid.path(); b.close()
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-vf", "crop=1280:720:0:0", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23", str(D / "Lab11_Demo.mp4")], check=True)
shutil.rmtree(tmp, ignore_errors=True)
print(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(D / "Lab11_Demo.mp4")], capture_output=True, text=True).stdout)

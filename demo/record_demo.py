"""Record the demo: real mouse/keyboard input driving app/, with burned-in captions and a synthetic macOS "Samantha" voice (say) timed to each caption. Output demo/Lab11_Demo.mp4.
Needs the server (scripts/serve.py) running and ffmpeg."""
import json, pathlib, re, subprocess, shutil, time
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parents[1]; D = ROOT / "demo"; tmp = D / "_rec"; shutil.rmtree(tmp, ignore_errors=True)
S = json.load(open(ROOT / "results/bench_summary.json"))["rows"]
agg = lambda c, k: sum(r[k] for r in S if r["config"] == c) / 3
E = json.load(open(ROOT / "results/evidence.json")); pa = E["parallax"]; orr = E["ortho"]


CLIPS = []   # (start_s, wav path, duration_s)
def spoken(t):
    for a, b_ in [("->", " to "), ("+/-", " plus or minus "), ("+0.5 m", "plus 0.5 meters"), ("±", " plus or minus "), (" px", " pixels"), (" ms", " milliseconds"), ("1 m ", "1 meter "), (" m ", " meters "), ("0.5 m", "0.5 meters"),
                  ("z=-4", "z equals minus 4"), ("z=-8", "z equals minus 8"), ("1000/90", "1000 divided by 90"), ("f*IPD/Z", "f times IPD over Z"), ("3840x2160", "3840 by 2160"), ("1280x720", "1280 by 720"),
                  ("/", " slash "), ("=", " equals "), ("x =", "x equals"), ("(", ", "), (")", ", "), ("p95", "95th percentile"), ("rAF", "frame"), ("Three.js r170", "Three J S release 170"), ("ro", "ro"), ("A / D", "A and D"), ("mm", "millimeters")]:
        t = t.replace(a, b_)
    t = re.sub(r"(?<=\s)-(?=\d)", "minus ", t); t = re.sub(r"\bx\b(?= \d)", "times", t); t = re.sub(r"(\d)x\b", r"\1 times", t)
    return t
def speak(text, t_start):
    i = len(CLIPS); wav = D / f"_say{i}.wav"
    subprocess.run(["say", "-v", "Samantha", "-r", "170", "-o", str(wav), "--data-format=LEI16@22050", spoken(text)], check=True)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(wav)], capture_output=True, text=True).stdout)
    CLIPS.append((t_start, wav, dur)); return dur
_last_end = [0.0]

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--use-angle=metal", "--ignore-gpu-blocklist"])
    T0 = time.time()
    ctx = b.new_context(viewport={"width": 1280, "height": 808}, record_video_dir=str(tmp), record_video_size={"width": 1280, "height": 808})
    pg = ctx.new_page(); pg.goto("http://127.0.0.1:8011/index.html"); pg.wait_for_function("window.lab")
    pg.evaluate("""(()=>{const c=document.createElement('div');c.id='cap';c.style.cssText='position:absolute;left:50%;transform:translateX(-50%);top:120px;max-width:900px;background:#000d;color:#fff;padding:10px 16px;border-radius:8px;font:17px/1.35 system-ui;text-align:center;z-index:9';document.getElementById('stage').appendChild(c);window.cap=t=>{c.textContent=t;c.style.display=t?'block':'none'}})()""")
    W = pg.wait_for_timeout
    def cap(t):
        gap = _last_end[0] - (time.time() - T0)       # previous clip still speaking: wait for it
        if gap > 0: W(int(gap * 1000))
        now = time.time() - T0; dur = speak(t, now); _last_end[0] = now + dur + 0.5
        pg.evaluate("t=>cap(t)", t)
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
    W(max(0, int((_last_end[0] - (time.time() - T0)) * 1000)) + 500)
    vid = pg.video; ctx.close(); path = vid.path(); b.close()
inputs = []; fl = []
for i, (st, wav, dur) in enumerate(CLIPS):
    inputs += ["-i", str(wav)]; fl.append(f"[{i+1}:a]adelay={int(st*1000)}|{int(st*1000)}[a{i}]")
mix = "".join(f"[a{i}]" for i in range(len(CLIPS))) + f"amix=inputs={len(CLIPS)}:normalize=0[aout]"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), *inputs, "-filter_complex", ";".join(["[0:v]crop=1280:720:0:0[v]"] + fl + [mix]),
                "-map", "[v]", "-map", "[aout]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23", "-c:a", "aac", "-b:a", "128k", "-shortest", str(D / "Lab11_Demo.mp4")], check=True)
for _, w, _ in CLIPS: w.unlink()
shutil.rmtree(tmp, ignore_errors=True)
print(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(D / "Lab11_Demo.mp4")], capture_output=True, text=True).stdout)

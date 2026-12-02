"""Drive app/?bench=1 in Chrome for N runs of the scripted camera path; save per-frame CSVs.
Usage: run_bench.py <label> <query> [runs=3] [warm=3] [dur=30]   e.g. run_bench.py baseline "shadow=4096&scale=2"
Columns: t_s (time since path start), interval_ms (rAF-to-rAF), cpu_render_ms (renderer.render() call, CPU submit only)."""
import csv, json, pathlib, sys
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parents[1]; OUT = ROOT / "results"; OUT.mkdir(exist_ok=True)
label, query = sys.argv[1], sys.argv[2]
runs = int(sys.argv[3]) if len(sys.argv) > 3 else 3
warm = float(sys.argv[4]) if len(sys.argv) > 4 else 3.0
dur = float(sys.argv[5]) if len(sys.argv) > 5 else 30.0
ARGS = ["--use-angle=metal", "--ignore-gpu-blocklist", "--disable-frame-rate-limit", "--disable-gpu-vsync"]
meta = {}
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=ARGS)
    meta["chrome"] = b.version
    for r in range(1, runs + 1):
        pg = b.new_page(viewport={"width": 1280, "height": 720})   # fresh page per run (cold shader cache excluded by warm-up)
        pg.goto(f"http://127.0.0.1:8011/index.html?bench=1&{query}")
        pg.wait_for_function("window.lab")
        meta["gpu"] = pg.evaluate("lab.gpu()")
        frames = pg.evaluate(f"lab.runBench({warm}, {dur})", )
        meta["scene"] = pg.evaluate("lab.info()")
        with open(OUT / f"frames_{label}_run{r}.csv", "w", newline="") as f:
            w = csv.writer(f); w.writerow(["t_s", "interval_ms", "cpu_render_ms"]); w.writerows([[f"{a:.4f}", f"{b_:.4f}", f"{c:.4f}"] for a, b_, c in frames])
        pg.screenshot(path=str(OUT / f"bench_{label}_run{r}.png"))
        print(label, r, len(frames), "frames")
        pg.close()
    b.close()
json.dump({"label": label, "query": query, "runs": runs, "warmup_s": warm, "duration_s": dur, **meta}, open(OUT / f"meta_{label}.json", "w"), indent=1)

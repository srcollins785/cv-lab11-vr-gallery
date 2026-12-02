"""Summarize frame-time CSVs -> results/bench_summary.csv/json. FPS = frames / elapsed seconds (not 1/mean)."""
import csv, glob, json, pathlib, re, numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; R = ROOT / "results"

def summarize(path):
    rows = np.array([[float(x) for x in r] for r in list(csv.reader(open(path)))[1:]])
    t, iv, cpu = rows[:, 0], rows[:, 1], rows[:, 2]
    elapsed = t[-1] - t[0] + iv[0] if len(t) else float("nan")   # first sample's interval closes the window
    return {"n_frames": int(len(iv)), "elapsed_s": float(elapsed), "fps": float(len(iv) / elapsed),
            "median_ms": float(np.median(iv)), "p95_ms": float(np.percentile(iv, 95)), "max_ms": float(iv.max()),
            "cpu_median_ms": float(np.median(cpu)), "cpu_p95_ms": float(np.percentile(cpu, 95))}

def main():
    out = []
    for p in sorted(glob.glob(str(R / "frames_*_run*.csv"))):
        m = re.match(r"frames_(.+)_run(\d+)\.csv", pathlib.Path(p).name)
        out.append({"config": m.group(1), "run": int(m.group(2)), **summarize(p)})
    with open(R / "bench_summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    json.dump({"budget_90hz_ms": 1000 / 90, "rows": out}, open(R / "bench_summary.json", "w"), indent=1)
    for r in out: print(r["config"], r["run"], r["n_frames"], f"{r['median_ms']:.2f} {r['p95_ms']:.2f} fps={r['fps']:.0f}")

if __name__ == "__main__": main()

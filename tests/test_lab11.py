import csv, json, pathlib, subprocess, shutil, numpy as np, pytest
ROOT = pathlib.Path(__file__).resolve().parents[1]; R = ROOT / "results"
import sys; sys.path.insert(0, str(ROOT / "scripts"))
from analyze_bench import summarize

@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_pose_js_math():
    r = subprocess.run(["node", "--test", str(ROOT / "tests/pose.test.mjs")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr

def test_frame_budget_90hz():
    assert abs(1000 / 90 - 11.1111) < 1e-3

def test_stats_on_fixture(tmp_path):
    p = tmp_path / "f.csv"; iv = [10.0] * 90 + [30.0] * 10 
    with open(p, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["t_s", "interval_ms", "cpu_render_ms"]); t = 0
        for x in iv: w.writerow([t, x, 1.0]); t += x / 1000
    s = summarize(p)
    assert s["n_frames"] == 100 and s["median_ms"] == 10.0 and s["p95_ms"] == 30.0
    assert abs(s["fps"] - 100 / s["elapsed_s"]) < 1e-9

def _load(name): return json.load(open(R / name))

@pytest.mark.skipif(not (R / "evidence.json").exists(), reason="run capture_evidence.py first")
def test_evidence_consistent():
    e = _load("evidence.json")
    for c in e["numeric_check"]:                       # engine == hand calc after conversion
        assert np.allclose(c["plane_engine"], c["plane_hand"], atol=1e-6)
    assert e["reset"]["after_reset"] == e["reset"]["start"]
    assert e["interaction"]["selected"] == "Exhibit A: Sphere" and e["interaction"]["after_escape"] is None
    assert abs(e["parallax"]["near_dx_px"] - e["parallax"]["pred_near_dx_px"]) < 2 and abs(e["parallax"]["far_dx_px"] - e["parallax"]["pred_far_dx_px"]) < 2
    assert abs(e["ortho"]["near_dx_px"] - e["ortho"]["far_dx_px"]) < 1   # ortho: parallax independent of depth

@pytest.mark.skipif(not (R / "bench_summary.json").exists(), reason="run analyze_bench.py first")
def test_bench_summary_matches_csv():
    for row in _load("bench_summary.json")["rows"]:
        s = summarize(R / f"frames_{row['config']}_run{row['run']}.csv")
        assert s["n_frames"] == row["n_frames"] and abs(s["median_ms"] - row["median_ms"]) < 1e-9
        assert abs(row["fps"] - row["n_frames"] / row["elapsed_s"]) < 1e-9

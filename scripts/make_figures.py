"""plots/frametime.png (CDF of frame intervals), plots/parallax.png and plots/ortho.png (before/after pairs with measured marker positions)."""
import csv, glob, json, pathlib, numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.image as mpimg
ROOT = pathlib.Path(__file__).resolve().parents[1]; R = ROOT / "results"; P = ROOT / "plots"; P.mkdir(exist_ok=True)
fig, ax = plt.subplots(figsize=(6.5, 3.2))
for cfg, col in (("baseline_scale3", "tab:red"), ("optimized_scale1", "tab:blue")):
    for i, f in enumerate(sorted(glob.glob(str(R / f"frames_{cfg}_run*.csv")))):
        iv = np.sort(np.array([float(r[1]) for r in list(csv.reader(open(f)))[1:]]))
        ax.plot(iv, np.arange(1, len(iv) + 1) / len(iv), color=col, alpha=.8, label=cfg if i == 0 else None)
ax.axvline(1000 / 90, color="k", ls="--", label="90 Hz budget 11.11 ms"); ax.set_xscale("log")
ax.set_xlabel("frame interval (ms, log)"); ax.set_ylabel("cumulative fraction"); ax.legend(fontsize=7); fig.tight_layout(); fig.savefig(P / "frametime.png", dpi=150)
E = json.load(open(R / "evidence.json"))
def pair(a, b, name, title, key):
    fig, axs = plt.subplots(1, 2, figsize=(9, 2.6))
    for ax, f, tag in zip(axs, (a, b), ("before (x = 0)", "after (x = +0.5 m)")):
        ax.imshow(mpimg.imread(R / "shots" / f)); ax.set_title(tag, fontsize=8); ax.axis("off")
    fig.suptitle(title, fontsize=8); fig.tight_layout(); fig.savefig(P / name, dpi=130)
pair("05_parallax_before_annotated.png", "06_parallax_after_annotated.png", "parallax.png", "Perspective camera, pure +0.5 m lateral translation", "parallax")
pair("07_ortho_before_annotated.png", "08_ortho_after.png", "ortho.png", "Orthographic camera, same framing and translation", "ortho")
print("figures done")

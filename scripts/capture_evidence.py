"""Capture screenshots + numbers for the report: numeric check, matrices, size ratio, occlusion, parallax, ortho, interaction, reset.
Writes results/evidence.json and results/shots/*.png. Pixel measurements are done on the screenshots (colour masks), predictions from the pinhole model."""
import json, pathlib, numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parents[1]; SH = ROOT / "results/shots"; SH.mkdir(parents=True, exist_ok=True)
URL = "http://127.0.0.1:8011/index.html"
ARGS = ["--use-angle=metal", "--ignore-gpu-blocklist"]
ev = {}

def shot(pg, name, ann=True):
    pg.evaluate(f"lab.hideAnn({str(not ann).lower()})"); pg.wait_for_timeout(250)
    path = SH / f"{name}.png"; pg.screenshot(path=str(path)); return np.array(Image.open(path).convert("RGB")).astype(int)

def centroid(img, rgb_pred):
    m = rgb_pred(img)
    ys, xs = np.nonzero(m)
    return None if len(xs) == 0 else (float(xs.mean() + 0.5), float(ys.mean() + 0.5), int(len(xs)))

red = lambda im: (im[..., 0] > 230) & (im[..., 1] < 25) & (im[..., 2] < 25)
green = lambda im: (im[..., 1] > 230) & (im[..., 0] < 25) & (im[..., 2] < 25)
blue = lambda im: (im[..., 2] > 230) & (im[..., 0] < 25) & (im[..., 1] < 25)

def orange_extent(im, x0, x1, y0=0, y1=720):
    sub = im[y0:y1, x0:x1]
    m = (sub[..., 0] > 80) & (sub[..., 0] - sub[..., 2] > 50) & (sub[..., 1] > 30) & (sub[..., 1] < sub[..., 0] * 0.8) & (sub[..., 1] > sub[..., 2] * 1.2)
    ys, xs = np.nonzero(m)
    return None if len(ys) == 0 else dict(h=int(ys.max() - ys.min() + 1), w=int(xs.max() - xs.min() + 1), ymin=int(ys.min() + y0), n=int(len(ys)))

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=ARGS)
    pg = b.new_page(viewport={"width": 1280, "height": 720}); pg.goto(URL); pg.wait_for_function("window.lab"); pg.wait_for_timeout(800)
    L = lambda js: pg.evaluate(js)
    ev["chrome"] = b.version; ev["gpu"] = L("lab.gpu()"); f = L("lab.focalPx()"); ev["focal_px"] = f
    ev["start_pose"] = L("({...lab.pose})")

    # 1 numeric check (identity camera) ------------------------------------------------------
    ev["numeric_check"] = L("lab.numericCheck([[1,0.5,-2],[1,0.5,-4]])")
    ev["matrices"] = L("lab.matrices()")
    shot(pg, "01_start_pose")

    # 2 reset ------------------------------------------------------------------------------------
    L("lab.setPose({x:0.7,yaw:0.4,pitch:0.1})"); moved = L("({...lab.pose})"); shot(pg, "02_moved")
    pg.keyboard.press("r"); pg.wait_for_timeout(100)
    ev["reset"] = {"moved": moved, "after_reset": L("({...lab.pose})"), "start": ev["start_pose"]}

    # 3 interaction: click on exhibit A (real mouse click at its projected pixel) ---------------------
    sx, sy = L("lab.px([1.2,1.35,-3])")
    pg.mouse.click(sx, sy); pg.wait_for_timeout(300)
    ev["interaction"] = {"click_px": [sx, sy], "selected": L("lab.selectedName()")}
    shot(pg, "03_selected")
    pg.keyboard.press("Escape"); ev["interaction"]["after_escape"] = L("lab.selectedName()")

    # 4 perspective size: same camera pose, two equal 0.5 m cubes at z=-4 and z=-8 --------------------
    im = shot(pg, "04_size", ann=False); im_a = shot(pg, "04_size_annotated", ann=True)
    A = L("lab.cubeCornersPx(-0.8,0.25,-4,0.5)"); B = L("lab.cubeCornersPx(-3.6,0.25,-8,0.5)")
    ma = orange_extent(im, int(A["xmin"]) - 6, int(A["xmax"]) + 6, int(A["ymin"]) - 6, int(A["ymax"]) + 6)
    mb = orange_extent(im, int(B["xmin"]) - 6, int(B["xmax"]) + 6, int(B["ymin"]) - 6, int(B["ymax"]) + 6)
    ev["size"] = {"engine_bbox_A": A, "engine_bbox_B": B, "measured_A": ma, "measured_B": mb,
                  "pred_ratio_depth": 8 / 4, "engine_h_ratio": A["h"] / B["h"], "measured_h_ratio": (ma["h"] / mb["h"]) if ma and mb else None,
                  "depth_A_cam": L("lab.camDepth([-0.8,0.25,-4])"), "depth_B_cam": L("lab.camDepth([-3.6,0.25,-8])")}

    # 5 occlusion: column in front of cube B ------------------------------------------------------
    ev["occlusion"] = {"cubeB_visible_orange_px": mb["n"] if mb else None,
                       "engine_bbox_B_area_px": A["w"] * 0 + B["w"] * B["h"]}
    # 6 motion parallax: pure +0.5 m lateral translation, stationary scene -----------------------------
    L("lab.resetPose()"); pg.wait_for_timeout(150)
    base = shot(pg, "05_parallax_before", ann=False); shot(pg, "05_parallax_before_annotated", ann=True)
    L("lab.setPose({x:0.5})"); after = shot(pg, "06_parallax_after", ann=False); shot(pg, "06_parallax_after_annotated", ann=True)
    near0, near1 = centroid(base, red), centroid(after, red); far0, far1 = centroid(base, blue), centroid(after, blue)
    zn = L("lab.camDepth([-0.8,0.55,-3.75])"); zf = L("lab.camDepth([4.5,3.5,-20])")
    # exact depths along the view axis of the START pose (pitch -0.12) were used for prediction
    L("lab.resetPose()"); zn = L("lab.camDepth([-0.8,0.55,-3.75])"); zf = L("lab.camDepth([4.5,3.5,-20])")
    ev["parallax"] = {"t_m": 0.5, "near0": near0, "near1": near1, "far0": far0, "far1": far1,
                      "near_dx_px": near1[0] - near0[0], "far_dx_px": far1[0] - far0[0],
                      "depth_near_m": zn, "depth_far_m": zf, "pred_near_dx_px": -f * 0.5 / zn, "pred_far_dx_px": -f * 0.5 / zf}
    # 7 orthographic comparison: same framing, same translation -----------------------------------------
    L("lab.setOrtho(true)"); L("lab.resetPose()"); pg.wait_for_timeout(150)
    o0 = shot(pg, "07_ortho_before", ann=False); shot(pg, "07_ortho_before_annotated", ann=True)
    L("lab.setPose({x:0.5})"); o1 = shot(pg, "08_ortho_after", ann=False)
    n0, n1, f0, f1 = centroid(o0, red), centroid(o1, red), centroid(o0, green), centroid(o1, green)
    A_o = orange_extent(o0, 0, 640); 
    ev["ortho"] = {"near0": n0, "near1": n1, "far0": f0, "far1": f1,
                   "near_dx_px": (n1[0] - n0[0]) if n0 and n1 else None, "far_dx_px": (f1[0] - f0[0]) if f0 and f1 else None}
    # size in ortho: engine corner px not valid (persp projection); measure orange blobs directly
    ev["ortho"]["orange_extent_left_half"] = A_o
    L("lab.setOrtho(false)"); L("lab.resetPose()")
    json.dump(ev, open(ROOT / "results/evidence.json", "w"), indent=1)
    b.close()
print(json.dumps({k: ev[k] for k in ("size", "parallax", "ortho", "reset", "interaction")}, indent=1)[:3500])

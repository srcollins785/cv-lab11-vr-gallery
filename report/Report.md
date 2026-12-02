# Lab 11: A small interactive virtual gallery (Three.js)
Samuel Collins · Computer Vision · Clark Atlanta University

## 1. Design and pipeline
**Task.** Explore a room with three exhibits (sphere, torus knot, box at world z = −3, −6, −10 m) and click one to reveal its label. **Closed loop:** mouse/keys change the (simulated) head pose → the camera rig updates → the scene is rendered → the user sees the changed image (and, after a click, a highlight and label) → the user chooses the next movement or click. The loop exists because the displayed view depends on the user's last action (LaValle §1.1).

**Pipeline:** input (mouse drag = yaw/pitch, A/D = lateral, R = reset) → camera pose update (`pose.js`) → `renderer.render` (model, view, projection, rasterization) → browser canvas, 1280×720. **Head movement is simulated by mouse/keyboard; a headset would replace the input stage with tracker data (§9.3) and render two eye views (§3.5).** Coordinates: right-handed, +X right, +Y up, camera looks along its local −Z, units meters; Three.js r170, Chrome 158.0.8127.91 on macOS, GPU ANGLE (Apple, ANGLE Metal Renderer: Apple M4 Max, Unspecified Version). Start pose: position (0, 1.6, 0) m (eye height), yaw 0, pitch −0.12 rad. Lateral motion is clamped to ±1 m at 1 m/s.

**Scene/controls.** Checkerboard floor (1 m squares), a 1 m ruler (10 cm ticks) and a labeled 1 m cube as scale references, three exhibits, depth-cue props (two equal 0.5 m cubes, a column, small unlit marker spheres). **Interaction mapping:** a click without drag raycasts through the pointer (`Raycaster`); the hit exhibit turns gold with an emissive glow and an HTML panel shows its name, size, and distance; Esc or clicking empty space deselects. Verified automatically with a real mouse click at the exhibit's projected pixel: selected = "Exhibit A: Sphere", after Esc = None. **Reset (R)** restores the exact start pose: moved pose {"x": 0.7, "y": 1.6, "z": 0, "yaw": 0.4, "pitch": 0.1} → after reset equal to the start pose (checked in `results/evidence.json` and by a test).

![start pose](../results/shots/01_start_pose.png)

## 2. Model, view, projection and the numerical check
A vertex goes through **p_clip = P · V · M · p_model** (§3.5). **Model M** places an object in the world: exhibit B (torus knot) has position (−0.4, 1.35, −6) m and orientation (0, 0, 0) (Euler), so M is a pure translation: [+1.000 +0.000 +0.000 -0.400; +0.000 +1.000 +0.000 +1.350; +0.000 +0.000 +1.000 -6.000; +0.000 +0.000 +0.000 +1.000]. **Camera pose T_c** (camera-to-world) for the start pose, position (0, 1.6, 0) with pitch −0.12 rad: [+1.000 -0.000 +0.000 +0.000; +0.000 +0.993 +0.120 +1.600; -0.000 -0.120 +0.993 +0.000; +0.000 +0.000 +0.000 +1.000]. **View V = T_c⁻¹** (world-to-camera): [+1.000 +0.000 +0.000 +0.000; +0.000 +0.993 -0.120 -1.588; +0.000 +0.120 +0.993 -0.192; +0.000 +0.000 +0.000 +1.000]. The view is the inverse because T_c maps camera coordinates into the world; rendering needs the opposite, world coordinates expressed in the camera frame, i.e. moving the camera by +x is the same as moving every object by −x (the "eye transform" of §3.4). Check: V·T_c = I (tested), and the camera center maps to the origin. **Projection P** (FOV 60°, aspect 16/9, near 0.1, far 100) has P₁₁ = 0.9743 = 1/(aspect·tan30°) and P₂₂ = 1.7321 = 1/tan30°, and ends with the perspective divide by w = −z. After the divide the engine returns **normalized device coordinates** in [−1, 1], not coordinates on the plane z = −1.

**Numerical check (identity camera at the origin, looking along −z, plane z = −1).** x′ = −x/z, y′ = −y/z. I computed this by hand first, then compared to the engine (`Vector3.project` with an identity camera). **Engine conversion:** plane coordinates = NDC × (tan(FOV/2)·aspect, tan(FOV/2)).

| point (x, y, z) | hand x′, y′ | engine NDC | engine → plane | engine pixel |
|---|---|---|---|---|
| (1, 0.5, -2) | (0.5000, 0.2500) | (0.4871, 0.4330) | (0.5000, 0.2500) | (951.8, 204.1) |
| (1, 0.5, -4) | (0.2500, 0.1250) | (0.2436, 0.2165) | (0.2500, 0.1250) | (795.9, 282.1) |

Doubling the depth halves the projected coordinates (0.5 → 0.25), as 1/z predicts. The engine agrees with the hand calculation to 1e-6 (test `test_evidence_consistent`; JS math tested in `tests/pose.test.mjs`). Pixel = (NDC·½+½)·W, (−NDC·½+½)·H, so the viewport mapping flips y.

## 3. Depth cues
Annotated views are produced by the app itself (`H` toggles labels); pixel numbers below were measured on screenshots by color masks (`scripts/capture_evidence.py`).

**(a) Perspective / relative size.** Two equal 0.5 m cubes: A at z = −4, B at z = −8, viewed from the same pose. Their depths along the view axis are 4.13 m and 8.10 m (depth ratio 1.96); projected size ∝ 1/depth (s = f·S/Z, f = 623.5 px). Measured on-screen heights: A = 98 px, B = 44 px, ratio 2.23. The ratio is a little above the depth ratio because the height includes the visible top face, which is foreshortened differently from 1.6 m eye height at 4 m than at 8 m; this is a modelling effect, not a measurement error.

**(b) Occlusion.** The purple column (z = −5.5) hides the left part of cube B: only 1226 orange pixels of B are visible versus a projected bounding box of 2556 px² (the box includes empty corners, so this is a qualitative indicator). The near sphere also occludes the far wall and exhibits behind it. Occlusion gives order, not distance.

**(c) Motion parallax (pure translation, stationary scene, no rotation).** Camera x: 0 → +0.5 m. A near marker (red, depth 3.85 m) moved -81.1 px; a far marker (blue, depth 19.63 m) moved -15.8 px. The pinhole prediction dx = −f·t/Z gives -81.0 px and -15.9 px (centroid detection ±0.5 px). The near feature moved 5.1× more than the far one, matching Z_far/Z_near = 5.1 (LaValle §6.1: closer objects shift more).

![parallax](../plots/parallax.png)

**(d) Controlled comparison: orthographic projection, fixed framing.** The ortho frame is sized so an object at z = −4 has the same on-screen size as in perspective. Same +0.5 m translation: near marker moved -78.0 px, far (green, z = −20) -78.0 px, i.e. **the same displacement regardless of depth**: parallax carries no depth information in this mode, and relative size is gone (equal objects look equal at any depth, see the cubes in the figure). **Remaining cues:** occlusion, shadows, and height in the visual field (objects farther away sit higher in the image on the floor). This is a rendering comparison; I make no claim about measured human depth perception.

![ortho](../plots/ortho.png)

**(e) Stereo.** The renderer draws one image for one eyepoint, so both eyes would see the same picture (zero binocular disparity, like a flat photograph). A headset renders from two eyepoints offset by the interpupillary distance, ≈ 64 mm: V_left/right = (T_c · translate(∓0.032, 0, 0))⁻¹. A point at depth Z then lands at horizontal positions differing by ≈ f·IPD/Z pixels between the eyes (the same triangulation used in Lab 10), large for near objects and vanishing beyond a few tens of meters. That disparity, plus vergence, is the stereo cue (§6.1). Not implemented here (optional).

## 4. Performance
**Method.** Scripted path `benchPose(t)` (`pose.js`): x = 1·sin(2πt/10) m, yaw = 0.35·sin(2πt/15) rad, pitch −0.05, a function of elapsed time only. Per run: new page, 3 s warm-up (shader compile/first frames) excluded, then **30 s** recorded; three runs per configuration; same Mac, same 1280×720 canvas, same scene. Headless-style launch of Chrome with `--disable-frame-rate-limit --disable-gpu-vsync` so the 60 Hz vsync cap does not hide the cost. **What is measured:** `interval_ms` = time between consecutive `requestAnimationFrame` callbacks of the application, which, because each frame ends with a 1-pixel `readPixels` that forces the GPU to finish, includes CPU submission **and** GPU execution; it is *not* display scan-out time and not motion-to-photons latency. `cpu_render_ms` = duration of `render()` plus that sync. `performance.now()` is quantized to ≈ 0.05-0.1 ms by Chrome, so differences below ~0.1 ms are not meaningful. FPS = frames / elapsed seconds.

**Baseline: render resolution 3840×2160 (scale 3) · optimized: 1280×720 (scale 1). Only the render scale changed** (shadow map 2048, mesh segments 128 identical). The change was chosen before the final runs after short pilot runs (not reported) showed that on this GPU most settings cost <1 ms.

| config | run | frames (n) | elapsed (s) | FPS = n/elapsed | median (ms) | p95 (ms) | max (ms) | CPU submit+sync median (ms) |
|---|---|---|---|---|---|---|---|---|
| baseline_scale3 | 1 | 31283 | 31.00 | 1009 | 0.90 | 1.20 | 7.10 | 0.70 |
| baseline_scale3 | 2 | 32675 | 31.10 | 1051 | 0.90 | 1.10 | 6.70 | 0.70 |
| baseline_scale3 | 3 | 32109 | 30.80 | 1043 | 0.90 | 1.10 | 6.80 | 0.80 |
| optimized_scale1 | 1 | 43117 | 30.80 | 1400 | 0.60 | 1.00 | 6.70 | 0.50 |
| optimized_scale1 | 2 | 46625 | 30.80 | 1514 | 0.60 | 0.90 | 6.10 | 0.50 |
| optimized_scale1 | 3 | 46940 | 30.80 | 1524 | 0.60 | 0.90 | 9.10 | 0.40 |

Mean over three runs: baseline median 0.90 ms, p95 1.13 ms, 1034 FPS; optimized median 0.60 ms, p95 0.93 ms, 1479 FPS. CSVs: `results/frames_*_run*.csv`. Visual quality: at scale 3 edges are smoother (supersampled when the canvas is shown at 1280×720); at scale 1 the aliasing on edges is visible, with identical geometry and shading (`results/bench_*_run1.png`).

![frametime](../plots/frametime.png)

**Against a 90 Hz budget (1000/90 = 11.11 ms).** All runs, including the p95 and the slowest frames (9.10 ms max), are far below the budget on this GPU, so the prototype is not frame-time limited here; the budget says nothing about a headset GPU, two eye views (≈ 2× the pixels) or a heavier scene. Lowering resolution gave a smaller frame time, as expected (about 33.3 % lower median), but the practical gain is zero because both are already under budget; I would keep scale 3 on this machine.

**Frame time ≠ motion-to-photons latency (§7.4).** Latency also contains: (1) sensor sampling and tracker filtering/fusion delay, (2) USB/OS input handling and the application's own update (VWG) step, (3) GPU/compositor buffering (double/triple buffering), (4) display scan-out and pixel switching/persistence. Example from §7.4: with d = 40 px/deg, ω = 50 °/s and ℓ = 20 ms the image is displaced d·ω·ℓ = 40 px. A technique from §7.4 that would reduce it: **predict the head pose to the display time** and/or **warp the last rendered image to the newest pose just before scan-out (timewarp)**; avoiding extra buffering also helps.

## 5. Limits and comfort
This prototype shows geometry (M/V/P), several monocular depth cues and a measured render loop. It **cannot** show: stereo or lens distortion, real tracking latency, or presence. **Orientation-only vs position+orientation tracking:** mouse yaw/pitch is orientation only (3 DoF); the A/D keys add controlled translation, but a headset needs 6-DoF tracking (§9.3), otherwise leaning produces no parallax and the world seems to swim. **Stable world during motion:** the scene is static and the view is computed from the pose alone, so world-fixed objects stay put; with real latency they would visibly slide (§7.4). **Comfort choice:** lateral motion is limited to ±1 m at a constant 1 m/s and starts/stops instantly via keys; large continuous artificial translation or rotation causes vection and discomfort (§10.2, §12.3), and teleport/snap steps are common alternatives. No headset was used.

## 6. Reproducibility, credits, AI disclosure
`README.md` lists exact commands. Three.js r170 (MIT) is vendored in `app/vendor/`. Reading: S. M. LaValle, *Virtual Reality*, Cambridge Univ. Press, 2019, printed sections §1.1, §2.1-2.2, §3.1-3.5, §6.1, §7.4, §9.3, §10.2-10.3, §12.3. The scene, code and measurements are my own; the code, tests and this report were produced with the help of an AI assistant (Claude) and reviewed by me; all numbers above are generated from the saved results. **Limitations of evidence:** one machine and GPU, one scene, Chrome's timer resolution, a pilot-informed choice of the optimization, no human-subject depth-perception evidence.

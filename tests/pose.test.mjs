import test from 'node:test';
import assert from 'node:assert/strict';
import { START_POSE, cameraPoseMatrix, viewMatrix, matMul, invertRigid, planeProjection, projectNDC, perspectiveMatrix, ndcToPlane, clampLateral, benchPose, transformPoint } from '../app/src/pose.js';
const I = [1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1];
const close = (a, b, e = 1e-9) => assert.ok(Math.abs(a - b) < e, `${a} vs ${b}`);

test('hand calc: x\' = -x/z, y\' = -y/z (written before running the engine)', () => {
  const a = planeProjection([1, 0.5, -2]); close(a[0], 0.5); close(a[1], 0.25);
  const b = planeProjection([1, 0.5, -4]); close(b[0], 0.25); close(b[1], 0.125);
});
test('engine chain with identity camera matches the hand calc after the NDC->plane conversion', () => {
  const fov = 60, asp = 16 / 9, P = perspectiveMatrix(fov, asp, 0.1, 100);
  for (const p of [[1, 0.5, -2], [1, 0.5, -4]]) {
    const plane = ndcToPlane(projectNDC(P, I, I, p), fov, asp), hand = planeProjection(p);
    close(plane[0], hand[0]); close(plane[1], hand[1]);
  }
});
test('view matrix is the inverse of the camera pose', () => {
  const pose = { x: 0.7, y: 1.6, z: -0.3, yaw: 0.4, pitch: -0.2 };
  const prod = matMul(viewMatrix(pose), cameraPoseMatrix(pose));
  prod.forEach((v, i) => close(v, I[i]));
  const c = transformPoint(viewMatrix(pose), [pose.x, pose.y, pose.z]); c.forEach((v) => close(v, 0)); // camera centre maps to the origin
});
test('invertRigid round trip', () => { const m = cameraPoseMatrix({ x: 1, y: 2, z: 3, yaw: 1, pitch: 0.5 }); matMul(m, invertRigid(m)).forEach((v, i) => close(v, I[i])); });
test('lateral translation is clamped to +-1 m of the start x', () => { close(clampLateral(5), 1); close(clampLateral(-5), -1); close(clampLateral(0.3), 0.3); });
test('benchmark path is a pure function of time and starts at the start x', () => { close(benchPose(0).x, START_POSE.x); assert.deepEqual(benchPose(7.25), benchPose(7.25)); });

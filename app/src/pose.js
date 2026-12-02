// Pure math (no engine, no DOM) shared by the app and the node tests.
// Convention: right-handed, +X right, +Y up, camera looks along its local -Z, meters.
// 4x4 matrices are column-major flat arrays of 16 numbers (same layout as three.js Matrix4.elements).

export const START_POSE = Object.freeze({ x: 0, y: 1.6, z: 0, yaw: 0, pitch: -0.12 });
export const LATERAL_LIMIT = 1.0; // meters, +/- from start x

const mul = (a, b) => { // a*b, column-major
  const o = new Array(16).fill(0);
  for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++)
    for (let k = 0; k < 4; k++) o[c * 4 + r] += a[k * 4 + r] * b[c * 4 + k];
  return o;
};
export const matMul = mul;

export function rotationYawPitch(yaw, pitch) { // R = Ry(yaw) * Rx(pitch); yaw>0 turns left (CCW seen from +Y)
  const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
  const Ry = [cy, 0, -sy, 0, 0, 1, 0, 0, sy, 0, cy, 0, 0, 0, 0, 1];
  const Rx = [1, 0, 0, 0, 0, cp, sp, 0, 0, -sp, cp, 0, 0, 0, 0, 1];
  return mul(Ry, Rx);
}

// Camera pose (camera-to-world) matrix: this is the "camera pose" T_c.
export function cameraPoseMatrix(p) {
  const m = rotationYawPitch(p.yaw, p.pitch);
  m[12] = p.x; m[13] = p.y; m[14] = p.z;
  return m;
}

// Rigid-body inverse: [R t; 0 1]^-1 = [R^T  -R^T t; 0 1]. The VIEW matrix is the inverse of the camera pose.
export function invertRigid(m) {
  const o = new Array(16).fill(0);
  for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) o[c * 4 + r] = m[r * 4 + c];
  for (let r = 0; r < 3; r++) o[12 + r] = -(o[r] * m[12] + o[4 + r] * m[13] + o[8 + r] * m[14]);
  o[15] = 1;
  return o;
}

export const viewMatrix = (p) => invertRigid(cameraPoseMatrix(p));

export function transformPoint(m, v) { // affine, w=1
  return [0, 1, 2].map((r) => m[r] * v[0] + m[4 + r] * v[1] + m[8 + r] * v[2] + m[12 + r]);
}

// Perspective projection matrix (OpenGL / three.js clip space, NDC in [-1,1]).
export function perspectiveMatrix(fovYDeg, aspect, near, far) {
  const t = Math.tan((fovYDeg * Math.PI) / 360), f = 1 / t;
  return [f / aspect, 0, 0, 0, 0, f, 0, 0, 0, 0, (far + near) / (near - far), -1, 0, 0, (2 * far * near) / (near - far), 0];
}

// Full chain: clip = P * V * M * p ; returns NDC (x,y,z) after the divide by w.
export function projectNDC(P, V, M, p) {
  const PVM = mul(P, mul(V, M));
  const x = p[0], y = p[1], z = p[2];
  const c = [0, 1, 2, 3].map((r) => PVM[r] * x + PVM[4 + r] * y + PVM[8 + r] * z + PVM[12 + r]);
  return [c[0] / c[3], c[1] / c[3], c[2] / c[3]];
}

// The assignment's numerical check: identity camera at origin looking along -z, image plane z = -1.
export function planeProjection(p) { return [-p[0] / p[2], -p[1] / p[2]]; }

// Engine conversion: NDC -> coordinates on the plane z=-1 (x' = ndc_x * tan(fovY/2) * aspect, y' = ndc_y * tan(fovY/2)).
export function ndcToPlane(ndc, fovYDeg, aspect) {
  const t = Math.tan((fovYDeg * Math.PI) / 360);
  return [ndc[0] * t * aspect, ndc[1] * t];
}

export const clampLateral = (x) => Math.min(START_POSE.x + LATERAL_LIMIT, Math.max(START_POSE.x - LATERAL_LIMIT, x));

// Scripted, frame-rate-independent benchmark path: a function of elapsed seconds only.
export function benchPose(tSec) {
  return { x: 1.0 * Math.sin((2 * Math.PI * tSec) / 10), y: START_POSE.y, z: 0,
           yaw: 0.35 * Math.sin((2 * Math.PI * tSec) / 15), pitch: -0.05 };
}

// Pinhole focal length in pixels for a vertical FOV and image height.
export const focalPx = (fovYDeg, heightPx) => heightPx / 2 / Math.tan((fovYDeg * Math.PI) / 360);

import test from "node:test";
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {gunzipSync} from "node:zlib";
import {cameraPlan, parts} from "./web/hardware.mjs";

const mesh = gunzipSync(await readFile(new URL("./web/robot.mesh.gz", import.meta.url)));
const count = mesh.readUInt32LE(4);
const groups = new Set();
for (let i=0; i<count; i++) groups.add(mesh[23 + i*12] >> 3);

test("Camera plans cover every component and preserve the complete original views", () => {
  assert.equal(groups.size,27);
  assert.equal(new Set(parts.map(p=>p.id)).size,18);
  for(const id of ["front","default","lens", ...parts.map(p=>p.id)]) {
    const camera = cameraPlan(id);
    assert.equal(camera.length,9+groups.size*4);
    assert.ok(camera.every(Number.isFinite));
    assert.ok(camera[5]>0 && camera[6]>0);
    for(const group of groups) {
      const alpha = camera[12 + 4 * group];
      assert.ok(alpha>=0 && alpha<=1);
      if(["front","default","lens"].includes(id)) assert.equal(alpha,1);
    }
  }
});

test("Close-ups isolate the selected parts and all four servo pivots are distinct", () => {
  for (const p of parts) {
    assert.ok(p.en && p.ar && p.title && p.where);
    if (!p.groups.length) continue;
    const camera = cameraPlan(p.id);
    for(const group of p.groups) assert.ok(groups.has(group));
    for(const group of groups) assert.equal(camera[12+group*4],p.groups.includes(group) ? 1 : 0);
  }
  assert.deepEqual(parts.filter(p=>p.where.includes("MG90S")).map(p=>p.groups[0]),[5,6,7,8]);
  const devkit = cameraPlan("main"), inside = cameraPlan("inside"), exploded = cameraPlan("explode");
  assert.equal(devkit[12+4],1);
  assert.ok(inside[12+4*19]<.1);
  assert.ok(inside[12+4*18]<.1);
  assert.ok(exploded[9+4*2]!==0);
});

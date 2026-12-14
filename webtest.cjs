const fs = require('fs')
const e = new WebAssembly.Instance(new WebAssembly.Module(fs.readFileSync('build/view.wasm')), {
  env: { powf: Math.pow },
}).exports
const c = new Float32Array(e.memory.buffer, e.controls(), 160)
const load = (name, dst) =>
  new Uint8Array(e.memory.buffer, dst).set(fs.readFileSync('build/' + name + '.bin'))
const info = JSON.parse(fs.readFileSync('build/test.json'))
load('light', e.buffer())
console.time('bind')
e.init_hand(...info.shape)
console.timeEnd('bind')
c.set([0, 0, 0, ...info.right, ...info.up, 4, 0, ...info.right, ...info.up])
for (const [key, n, r] of info.runs) {
  load(key, e.tape())
  c.set(r, 20)
  console.time(key)
  e.run(n)
  console.timeEnd(key)
  const out = new Float32Array(e.memory.buffer, e.traj(), n * 56)
  let data = fs.readFileSync('build/' + key + '.ref')
  const ref = new Float32Array(data.buffer, data.byteOffset, data.length / 4)
  let err = 0,
    fe = 0
  for (let i = 0; i < n; i++) {
    for (let j = 0; j < 3; j++) err = Math.max(err, Math.abs(ref[i * 4 + j] - out[i * 56 + 29 + j]))
    fe = Math.max(fe, Math.abs(ref[i * 4 + 3] - out[i * 56 + 35]))
  }
  console.log('max deviation', err, fe)
  if (!(err < 0.001 && fe < 0.001)) throw new Error('does not match GPU')
}
console.time('render')
for (let i = 0; i < 16; i++) e.draw(6988 + 14 * i, 896, 614, 0)
console.timeEnd('render')
fs.writeFileSync('build/browser.rgb', new Uint8Array(e.memory.buffer, e.buffer(), 896 * 614 * 3))

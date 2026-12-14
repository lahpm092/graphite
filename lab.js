'use strict'
const $ = id => document.getElementById(id)
const set = (id, s) => ($(id).textContent = s)
const rad = Math.PI / 180,
  cos = Math.cos,
  sin = Math.sin
const { right: X, up: Y } = data.info,
  Z = [0, 0, 1]
const plus = (a, b) => a.map((x, i) => x + b[i]),
  times = (a, k) => a.map(x => x * k)
const xy = (u, v) => plus(times(X, u), times(Y, v))
const bound = (x, a, b) => Math.min(b, Math.max(a, x))
const visible = (id, b) => ($(id).hidden = !b)
const uncompress = async b64 => {
  const src = Uint8Array.from(atob(b64), x => x.charCodeAt(0))
  const ds = new Blob([src]).stream().pipeThrough(new DecompressionStream('gzip'))
  return new Uint8Array(await new Response(ds).arrayBuffer())
}
const ctx = $('art').getContext('2d', { alpha: false })
const palette = ['#ff784e', '#aff0c2', '#ffeece']
let e,
  ctrl,
  buf,
  frames,
  n = 0,
  k = 0,
  playing = false,
  frameBuffer,
  pitch = -9,
  yaw = 0,
  zoom = 1,
  follow = false,
  mode = 0,
  tab = 'replay',
  drag = null
let last = 0,
  restartToken = 0,
  userKeys = null,
  tripod,
  planName = '',
  locked = false
const frame = () => frames.subarray(Math.round(k) * 56, Math.round(k) * 56 + 56)
const clock = t => Math.floor(t / 60) + ':' + String(Math.floor(t % 60)).padStart(2, '0')
function resetCamera() {
  follow = false
  zoom = 1
  pitch = tab === 'pose' ? 11 : mode === 3 ? 0 : -9
  yaw = tab === 'pose' ? -46 : 0
  $('zoom').classList.remove('active')
  render()
}
function size() {
  const box = $('field').getBoundingClientRect(),
    r = Math.min(1.5, devicePixelRatio, Math.sqrt(1060000 / (box.width * box.height)))
  const w = Math.max(1, Math.floor(box.width * r)),
    h = Math.max(1, Math.floor(box.height * r))
  if (!frameBuffer || w !== frameBuffer.width || h !== frameBuffer.height) {
    $('art').width = w
    $('art').height = h
    frameBuffer = ctx.createImageData(w, h)
  }
}
function render() {
  if (!n || tab === 'custom') return
  size()
  const { width: w, height: h, data: rgba } = frameBuffer
  const f = frame()
  const a = yaw * rad,
    b = pitch * rad
  const right = xy(cos(a), sin(a)),
    up = plus(times(xy(-sin(a), cos(a)), cos(b)), times(Z, sin(b)))
  let span = Math.max(222, (w / h) * 204),
    center = xy(29, 0)
  if (mode === 3) {
    span = Math.max(156, (w / h) * 182)
    center = [0, 0, 0]
  }
  if (follow) {
    span = Math.max(112, (w / h) * 101)
    center = plus([f[29], f[30], f[31] + 20], xy(9, -1))
  }
  if (tab === 'pose') {
    span = Math.max(485, (w / h) * 257)
    center = [0, -31, 0]
  }
  ctrl.set([...center, ...right, ...up, (w * zoom) / span, mode === 1 ? 1 : 0, ...X, ...Y])
  e.draw(Math.round(k), w, h, tab === 'pose' ? 5 : mode)
  for (let a = 0, i = 0; i < w * h * 4; i += 4, a += 3) {
    rgba[i] = buf[a]
    rgba[i + 1] = buf[a + 1]
    rgba[i + 2] = buf[a + 2]
    rgba[i + 3] = 255
  }
  ctx.putImageData(frameBuffer, 0, 0)
  if (tab === 'pose') {
    for (let i = 0; i < 26; i++) {
      const v = $('value' + i)
      if (v) v.textContent = ctrl[70 + i].toFixed(1) + '°'
    }
    const q = ctrl.subarray(70, 96)
    const group = $('joint').selectedIndex,
      pos = group >= 2 && group < 6 ? 9 + 4 * (group - 2) : 9
    const excursion = i => data.drives[i].reduce((a, b, j) => a + b * q[j], 0).toFixed(2)
    const text =
      group === 1
        ? 'Thumb FPL  ' + excursion(6) + ' mm'
        : group >= 2 && group < 6
          ? 'FDS  ' + excursion(pos) + ' mm   ·   FDP  ' + excursion(pos + 1) + ' mm'
          : 'Thumb FPL  ' + excursion(6) + ' mm'
    $('excursion').innerHTML =
      '<small>Digital tendon travel</small><p>' +
      text +
      '</p><p>From straight digits, excluding wrist travel.</p>'
    return
  }
  $('seek').value = Math.round(k)
  set('clock', clock(k / 240) + ' / ' + clock(n / 240))
  set('status', f[35] > 0.02 ? 'CONTACT' : 'LIFTED')
  set('force', f[35].toFixed(2) + ' N')
  for (let i = 0; i < 3; i++) {
    $('m' + i).style.width = bound(f[36 + i] * 48, 0, 100) + '%'
    set('read' + i, f[36 + i].toFixed(2) + ' mm')
  }
  const g = $('spark').getContext('2d'),
    L = Math.round(k)
  g.clearRect(0, 0, 568, 84)
  g.lineWidth = 3.7
  g.strokeStyle = palette[0]
  g.beginPath()
  for (let i = 0; i < 284; i++) {
    const a = L - 283 + i
    g.lineTo(i * 2, 79 - 75 * (a < 0 ? 0 : Math.min(1, frames[a * 56 + 35])))
  }
  g.stroke()
}
function pause() {
  playing = false
  set('play', k >= n - 1 ? 'Replay' : 'Play')
  restartToken++
}
function start() {
  if (tab !== 'replay' || locked) return
  if (k >= n - 1) k = 0
  playing = true
  last = performance.now()
  set('play', 'Pause')
  const token = ++restartToken
  function tick(t) {
    if (!playing || token !== restartToken) return
    if (t - last >= 31) {
      k = Math.min(n - 1, k + Math.min(t - last, 150) * 0.24 * +$('speed').value)
      last = t
      render()
    }
    if (k >= n - 1) pause()
    else requestAnimationFrame(tick)
  }
  requestAnimationFrame(tick)
}
function simulate(progress) {
  const rule = $('rule').value
  ctrl.set(data.rules[rule], 20)
  ctrl.set(X, 11)
  ctrl.set(Y, 14)
  e.run(n)
  frames = new Float32Array(e.memory.buffer, e.traj(), n * 56)
  k = bound(Math.round((n - 1) * progress), 0, n - 1)
  $('seek').max = n - 1
  let err = 0,
    count = 0,
    force = 0,
    peak = 0
  const keys = new Float32Array(e.memory.buffer, e.tape(), n * 4)
  for (let i = 0; i < n; i++) {
    peak = Math.max(peak, frames[56 * i + 54])
    if (keys[i * 4 + 2] <= 0.055) continue
    count++
    err += (keys[i * 4] - frames[56 * i + 29]) ** 2 + (keys[i * 4 + 1] - frames[56 * i + 30]) ** 2
    force += (keys[i * 4 + 2] - frames[56 * i + 35]) ** 2
  }
  set(
    'metrics',
    count
      ? 'Tip ' +
          Math.sqrt(err / count).toFixed(3) +
          ' mm RMS · Load ' +
          Math.sqrt(force / count).toFixed(3) +
          ' N RMS'
      : 'No contact commands'
  )
  const official = data.stats[planName]?.rule === rule
  visible('critique', official)
  if (official) {
    const [score, caption] = data.scores[planName]
    set('feedback', caption)
    set('rating', score + ' / 10')
  }
  set(
    'note',
    peak > 0.85
      ? 'Outside the fitted sticking range. Treat these strokes as exploratory.'
      : official
        ? ''
        : 'Experiment · unscored'
  )
  pause()
  render()
}
async function load(name, progress) {
  pause()
  locked = true
  const rule = data.stats[name]?.rule || 'inverse'
  const bytes = name === 'custom' ? new Uint8Array(userKeys.buffer) : await uncompress(data.tapes[name])
  if ($('page').value !== name) return
  new Uint8Array(e.memory.buffer, e.tape(), bytes.length).set(bytes)
  n = bytes.length / 16
  planName = name
  $('rule').value = rule
  simulate(progress)
  locked = false
}
function changeMode(m) {
  mode = m
  for (const v of $('views').children) v.classList.toggle('active', +v.dataset.mode === m)
  if (m === 3 || m === 2 || follow) resetCamera()
  else if (m === 1) {
    follow = true
    $('zoom').classList.add('active')
    pitch = 50
    yaw = -117
    zoom = 1
  } else resetCamera()
  set(
    'hint',
    m === 1
      ? 'Coral marks loaded contact regions · Drag to orbit'
      : m === 3
        ? 'Paper only · Scroll to zoom'
        : 'Drag to orbit · Scroll to zoom'
  )
  render()
}
function switchTab(t) {
  pause()
  tab = t
  for (const b of $('tabs').children) b.classList.toggle('active', b.dataset.tab === tab)
  for (const id of ['views', 'drawpanel', 'transport', 'zoom']) visible(id, t === 'replay')
  for (const id of ['labbar', 'presets', 'posepanel']) visible(id, t === 'pose')
  for (const id of ['draft', 'draftbar', 'userpanel']) visible(id, t === 'custom')
  visible('camera', t !== 'custom')
  visible('art', t !== 'custom')
  if (t === 'custom') {
    redraw()
    set('hint', 'Draft · use your mouse, stylus or touch')
    return
  }
  if (t === 'pose') {
    set('hint', 'Joint limits in degrees · independent pose')
    joints()
    resetCamera()
  } else {
    changeMode(mode)
    render()
  }
}
function controls() {
  $('meters').innerHTML = ['Thumb', 'Index', 'Middle']
    .map(
      (s, i) =>
        '<div><span>' +
        s +
        '</span><div class="track"><i id="m' +
        i +
        '"></i></div><output id="read' +
        i +
        '"></output></div>'
    )
    .join('')
  $('tabs').onclick = e => {
    if (e.target.dataset.tab) switchTab(e.target.dataset.tab)
  }
  $('views').onclick = e => {
    if (e.target.dataset.mode) changeMode(+e.target.dataset.mode)
  }
  $('page').onchange = async () => {
    changeMode(0)
    await load($('page').value, 0)
    start()
  }
  $('rule').onchange = () => {
    if (!locked) simulate(k / (n - 1))
  }
  $('play').onclick = () => (playing ? pause() : start())
  $('restart').onclick = () => {
    k = 0
    pause()
    render()
  }
  $('seek').oninput = () => {
    k = +$('seek').value
    pause()
    render()
  }
  $('reset').onclick = resetCamera
  $('zoom').onclick = () => {
    if (follow) {
      resetCamera()
      return
    }
    if (mode === 3) changeMode(0)
    follow = true
    $('zoom').classList.add('active')
    pitch = 45
    yaw = -75
    zoom = 1
    render()
  }
  const c = $('art')
  c.onpointerdown = ev => {
    drag = [ev.clientX, ev.clientY, yaw, pitch]
    c.setPointerCapture(ev.pointerId)
  }
  c.onpointermove = ev => {
    if (!drag) return
    yaw = drag[2] + (ev.clientX - drag[0]) * 0.41
    pitch = bound(drag[3] + (ev.clientY - drag[1]) * 0.3, -74, 74)
    render()
  }
  c.onpointerup = c.onpointercancel = () => (drag = null)
  c.onwheel = ev => {
    ev.preventDefault()
    zoom = bound(zoom * Math.exp(-ev.deltaY * 0.001), 0.45, 3.5)
    render()
  }
  $('trace').onclick = () => {
    const rows = [
      'seconds,' +
        Array.from({ length: 26 }, (_, i) => 'q' + i + '_deg').join(',') +
        ',base_x,base_y,base_z,tip_x,tip_y,tip_z,axis_x,axis_y,axis_z,paper_N,thumb_mm,index_mm,middle_mm',
    ]
    for (let j = 0; j < n; j++)
      rows.push(
        (j / 240).toFixed(5) +
          ',' +
          Array.from(frames.subarray(j * 56, j * 56 + 39), x => x.toFixed(5)).join(',')
      )
    const link = document.createElement('a')
    link.href = URL.createObjectURL(new Blob([rows.join('\n')], { type: 'text/csv' }))
    link.download = planName + '-' + $('rule').value + '.csv'
    link.click()
    setTimeout(() => URL.revokeObjectURL(link.href), 1000)
  }
  window.addEventListener('resize', () => (tab === 'custom' ? redraw() : render()))
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) pause()
  })
}
const groups = [
  [
    [0, 'Pronation', -90, 85],
    [1, 'Wrist flexion', -70, 80],
    [2, 'Radial deviation', -35, 20],
  ],
  [
    [3, 'Radial opening', -20, 63],
    [4, 'Palmar opening', -15, 61],
    [5, 'Opposition roll', 0, 115],
    [6, 'MCP flexion', -8.1, 60],
    [7, 'IP flexion', -12, 88],
  ],
  ...[
    [-22, 25, -25.7, 86, -13.7, 97.2, -6, 81.6],
    [-15, 15, -24.7, 86.6, -15.6, 96.2, -8.4, 84.5],
    [-17, 17, -22.3, 84.2, -16.2, 96, -8.1, 82.1],
    [-30, 20, -26.3, 85, -13.2, 91.8, -6.8, 84.6],
  ].map((a, i) =>
    ['Radial spread', 'MCP flexion', 'PIP flexion', 'DIP flexion'].map((s, j) => [
      8 + i * 4 + j,
      s,
      a[2 * j],
      a[2 * j + 1],
    ])
  ),
  [
    [24, 'Ring CMC flexion', -3, 12],
    [25, 'Little CMC flexion', -5, 25],
  ],
]
function joints() {
  const group = $('joint').selectedIndex
  $('angles').replaceChildren()
  for (const [i, name, lo, hi] of groups[group]) {
    const div = document.createElement('div')
    div.className = 'angle'
    div.innerHTML =
      '<label class="label" for="a' +
      i +
      '">' +
      name +
      '<output id="value' +
      i +
      '"></output></label><input type="range" min="' +
      lo +
      '" max="' +
      hi +
      '" step="0.1" id="a' +
      i +
      '"><div class="label"><small>' +
      lo +
      '°</small><small>' +
      hi +
      '°</small></div>'
    $('angles').appendChild(div)
    $('a' + i).value = ctrl[40 + i]
    $('a' + i).oninput = ev => {
      ctrl[40 + i] = +ev.target.value
      render()
    }
  }
  set(
    'muscle',
    group === 0
      ? 'Pronator teres and pronator quadratus rotate the radius. Supinator and biceps act in the reverse direction. Opposing wrist flexors and extensors steer the palm.'
      : group === 1
        ? 'The thumb saddle joint combines palmward opening and rotation. The long thumb flexor bends the end joint.'
        : group === 6
          ? 'The fourth and fifth metacarpals cup the palm. Their movement helps the two free fingers tuck under the grasp.'
          : 'Superficialis bends the middle joint. Profundus also bends the fingertip. The extensor hood transmits force across both joints. The displayed spread is the permitted angle after flexion.'
  )
  render()
}
function poseControls() {
  $('joint').onchange = joints
  $('presets').onclick = ev => {
    const what = ev.target.dataset.pose
    if (!what) return
    const q = ctrl.subarray(40, 66)
    q.fill(0)
    q.set([78, 0, 0, 39, 12, 30, 6, 8])
    if (what === 'turn') q[0] = -90
    if (what === 'tripod') q.set(tripod)
    if (what === 'fist') {
      q.set([72, -13, -3, 17, 39, 87, 39, 33])
      for (let i = 0; i < 4; i++) q.set([0, 72, 86, 86 * [0.77, 0.75, 0.75, 0.57][i]], 8 + 4 * i)
      q[24] = 6
      q[25] = 13
    } else if (what !== 'tripod') {
      q[8] = 11
      q[16] = -7
      q[20] = -14
    }
    joints()
  }
}
const strokes = []
let paperScale = 1,
  origin = [0, 0],
  drawing = false
function redraw() {
  const c = $('draft'),
    g = c.getContext('2d'),
    b = c.getBoundingClientRect()
  c.width = Math.floor(b.width * 1.5)
  c.height = Math.floor(b.height * 1.5)
  const w = c.width,
    h = c.height
  paperScale = Math.min((w - 50) / 140, (h - 55) / 164)
  origin = [w / 2, h / 2]
  g.fillStyle = '#bfc8bc'
  g.fillRect(0, 0, w, h)
  g.translate(w / 2, h / 2)
  g.scale(paperScale, paperScale)
  g.fillStyle = '#f8f2e5'
  g.fillRect(-70, -82, 140, 164)
  g.strokeStyle = '#273d3b'
  g.lineWidth = 0.44
  g.lineCap = 'round'
  g.lineJoin = 'round'
  for (const path of strokes) {
    g.beginPath()
    for (const p of path) g.lineTo(...p)
    g.stroke()
  }
  $('try').disabled = !strokes.length
  set('customstats', strokes.length + ' strokes')
}
function draftControls() {
  let c = $('draft')
  function point(ev) {
    let b = c.getBoundingClientRect()
    let x = (((ev.clientX - b.left) * c.width) / b.width - origin[0]) / paperScale,
      y = (((ev.clientY - b.top) * c.height) / b.height - origin[1]) / paperScale
    return [bound(x, -69.5, 69.5), bound(y, -81.5, 81.5)]
  }
  c.onpointerdown = ev => {
    c.setPointerCapture(ev.pointerId)
    drawing = true
    strokes.push([point(ev)])
    redraw()
  }
  c.onpointermove = ev => {
    if (!drawing) return
    const a = strokes.at(-1),
      p = point(ev),
      q = a.at(-1)
    if (Math.hypot(p[0] - q[0], p[1] - q[1]) > 0.25) {
      a.push(p)
      redraw()
    }
  }
  c.onpointerup = c.onpointercancel = () => {
    drawing = false
    let a = strokes.at(-1)
    if (a?.length === 1) a.push([a[0][0] + 0.18, a[0][1]])
    redraw()
  }
  $('undo').onclick = () => {
    strokes.pop()
    redraw()
  }
  $('clear').onclick = () => {
    strokes.length = 0
    redraw()
  }
  $('try').onclick = async () => {
    const tape = []
    let prev = strokes[0][0]
    for (const path of strokes) {
      const begin = path[0],
        end = path.at(-1)
      const ds = (p, q) => Math.hypot(p[0] - q[0], p[1] - q[1])
      const move = (p, q, t) => xy(p[0] + (q[0] - p[0]) * t, -p[1] - (q[1] - p[1]) * t)
      const m = Math.ceil(34 + ds(begin, prev) * 1.4)
      for (let j = 0; j < m; j++) {
        let u = j / m,
          t = u * u * u * (10 + u * (-15 + 6 * u)),
          p = move(prev, begin, t)
        tape.push(p[0], p[1], 0, 2.2 * sin(Math.PI * u) ** 2)
      }
      let arc = [0]
      for (let j = 1; j < path.length; j++) arc.push(arc.at(-1) + ds(path[j], path[j - 1]))
      let n = Math.round(22 + 2.85 * arc.at(-1)),
        idx = 1
      for (let j = 0; j <= n; j++) {
        let t = j / n,
          s = arc.at(-1) * (t - (0.65 * sin(2 * Math.PI * t)) / (2 * Math.PI))
        while (idx < path.length - 1 && arc[idx] < s) idx++
        let p = move(path[idx - 1], path[idx], (s - arc[idx - 1]) / (arc[idx] - arc[idx - 1] || 1))
        tape.push(p[0], p[1], 0.5 * Math.min(1, Math.min(j, n - j) / 7), 0)
      }
      prev = end
      if (tape.length > 199800) {
        set('customstats', 'This plan exceeds 208 seconds. Undo a stroke or clear the page.')
        return
      }
    }
    for (let i = 0; i < 40; i++) tape.push(tape.at(-4), tape.at(-3), 0, 2 * Math.min(i / 26, 1))
    userKeys = new Float32Array(tape)
    if (!$('page').querySelector('option[value="custom"]'))
      $('page').add(new Option('Your drawing', 'custom'))
    $('page').value = 'custom'
    switchTab('replay')
    changeMode(0)
    await load('custom', 0)
    $('speed').value = '1'
    start()
  }
}
async function init() {
  const wasm = await WebAssembly.instantiate(await uncompress(data.wasm), { env: { powf: Math.pow } })
  e = wasm.instance.exports
  const memory = e.memory.buffer
  ctrl = new Float32Array(memory, e.controls(), 160)
  buf = new Uint8Array(memory, e.buffer(), 1450000 * 3)
  buf.set(await uncompress(data.mesh))
  e.init_hand(...data.info.shape)
  controls()
  poseControls()
  draftControls()
  await load('nova', 0.676)
  tripod = Array.from(frames.slice(0, 26))
  ctrl.set(tripod, 40)
  $('speed').value = '12'
  changeMode(0)
}
init().catch(err => {
  set('hint', 'Unable to load the model. Use a current browser with WebAssembly and gzip support.')
  console.error(err)
})

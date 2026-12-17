import { parts, cameraPlan } from "./hardware.mjs";
// The same mm coordinates and joint identifiers as tools/model/export_robot.py.
// This renderer has no hardware transport and only receives presentation state.
const vertexShader = `#version 300 es
layout(location=0) in vec3 position;
layout(location=1) in vec3 normal;
layout(location=2) in vec3 finish;
uniform vec2 viewScale;
uniform vec2 orbit;
uniform vec4 pose;
uniform vec3 target;
uniform vec3 shift;
uniform float otherArm;
uniform float pulse;
out vec3 N;
out vec3 model;
out float ao;
flat out int material;
flat out int joint;

mat2 spin(float a) {
  float c = cos(a), s = sin(a);
  return mat2(c, s, -s, c);
}

vec3 camera(vec3 p) {
  p.xy = spin(-orbit.x) * p.xy;
  p.yz = spin(orbit.y) * p.yz;
  return vec3(p.x, p.z, -p.y);
}

void main() {
  vec3 p = position / 64.0;
  model = p;
  vec3 n = normal;
  ao = finish.x / 255.0;
  material = int(finish.y);
  joint = int(finish.z) & 7;
  int part = int(finish.z) >> 3;
  if (part == 9 && p.y < -48. && length(p.xz-vec2(0.,148.)) < 18.) {
    p.y -= pulse * .48;
  }
  if (joint == 1 || joint == 6 || joint == 7) {
    p -= vec3(0., -3., 229.);
    if (joint != 7) {
      p.yz = spin(pose.y) * p.yz;
      n.yz = spin(pose.y) * n.yz;
    }
    p.xy = spin(pose.x) * p.xy;
    n.xy = spin(pose.x) * n.xy;
    p += vec3(0., -3., 229.);
  } else if (joint == 2) {
    p.yz = spin(-otherArm) * (p.yz - vec2(-3.,183.)) + vec2(-3.,183.);
    n.yz = spin(-otherArm) * n.yz;
  } else if (joint == 3) {
    // Left horn rotates about its actual shoulder shaft.
    p.yz = spin(-pose.z) * (p.yz - vec2(-3., 183.)) + vec2(-3., 183.);
    n.yz = spin(-pose.z) * n.yz;
  } else if (joint == 4 || joint == 5) {
    vec2 axle = vec2(joint == 4 ? -61. : 61., 32.5);
    p.yz = spin(pose.w) * (p.yz - axle) + axle;
    n.yz = spin(pose.w) * n.yz;
  }
  vec3 eye = camera(p + shift - target);
  N = camera(n);
  gl_Position = vec4(eye.xy * viewScale, -eye.z / 500., 1.);
}`;

const fragmentShader = `#version 300 es
precision highp float;
in vec3 N;
in vec3 model;
in float ao;
flat in int material;
flat in int joint;
out vec4 color;
uniform vec4 displayPose;  // eyelid height, expression, speech, gaze
// sRGB material slots from the Blender assembly, in FINISHES order.
uniform float opacity;
const vec3 palette[35] = vec3[35](
  vec3(246,246,244), vec3(255,96,14), vec3(22,24,28),
  vec3(32,35,41), vec3(23,24,27), vec3(188,192,198),
  vec3(255,101,14), vec3(8,11,14), vec3(57,62,70),
  vec3(36,38,43), vec3(17,18,21),
  vec3(19,89,167),
  vec3(7,121,100),
  vec3(206,138,48),
  vec3(190,39,48),
  vec3(41,47,57),
  vec3(231,231,213),
  vec3(65,99,116),
  vec3(186,101,45),
  vec3(255,206,69),
  vec3(53,231,148),
  vec3(150,157,169),
  vec3(97,61,139),
  vec3(36,61,104),
  vec3(20,105,126),
  vec3(129,83,56),
  vec3(72,140,237),
  vec3(49,96,65),
  vec3(9,13,27),
  vec3(182,215,232),
  vec3(229,94,31),
  vec3(250,70,66),
  vec3(52,61,80),
  vec3(230,179,96),
  vec3(37,92,168)
);
float spec(vec3 n, vec3 light, float gloss) {
  return pow(max(0.,dot(n,normalize(normalize(light)+vec3(0.,0.,1.)))), gloss);
}

vec3 screen() {
  vec2 uv = model.xz-vec2(0.,260.);
  vec2 p = vec2(abs(uv.x - displayPose.w)-11.5, uv.y-2.8);
  float eye = length(vec2(p.x, max(0.,abs(p.y)-1.65))) - 3.3;
  float happy = max(abs(length(p+vec2(0.,1.))-4.2)-1.35, -p.y-1.);
  int face = int(displayPose.y);
  if (face == 1) eye = happy;
  if (face == 2) eye = length(vec2(p.x, (p.y-1.)*1.35)) - 3.45;
  if (face == 3) eye = length(p-vec2(0.,sign(uv.x)*1.2)) - (uv.x > 0. ? 4.5 : 2.6);
  if (face == 4) eye = abs(length(p)-4.1)-1.2;
  if (face == 5) eye = max(abs(p.y + .55*p.x) - 1.4, abs(p.x) - 4.0);
  float blink = max(abs(p.x)-3.7,abs(p.y)-.7);
  eye = mix(blink,eye,displayPose.x);
  float mouth = max(abs(uv.y + 6.65 - .07*uv.x*uv.x)-1.0-displayPose.z, abs(uv.x)-6.);
  if (face == 2) mouth = max(abs(uv.y+6.0)-.8-displayPose.z,abs(uv.x-2.5)-4.);
  if (face == 3) mouth = max(abs(uv.y+6.0+sin(uv.x))-.9-displayPose.z,abs(uv.x)-5.);
  if (face == 4) mouth = length(vec2(uv.x,uv.y+6.0))-2.5-displayPose.z;
  if (face == 5) mouth = max(abs(uv.y+5.0+.08*uv.x*uv.x)-1.-displayPose.z,abs(uv.x)-6.);
  float d = min(eye,mouth);
  float glow = exp(-.68*max(d,0.));
  vec3 glass = vec3(.01,.018,.028) + .025*(uv.y+14.)/28.;
  return glass + vec3(.10,.61,.34)*glow + vec3(.60,.42,.47)*(1.-smoothstep(-.35,.45,d));
}
void main() {
  if (joint == 6) {
    color = vec4(screen(),opacity);
    return;
  }
  vec3 n = normalize(N);
  if (n.z < 0.) n = -n;
  vec3 key = normalize(vec3(-.54,.82,.69));
  vec3 fill = normalize(vec3(.95,.55,.2));
  float light = .63 + .34*max(0.,dot(n,key)) + .19*max(0.,dot(n,fill)) + .10*n.y;
  float shade = .45 + .55 * smoothstep(.01,.78,ao);
  float rim = pow(max(0.,1.-n.z), 3.);
  vec3 tint = mix(vec3(.84,.87,.94),vec3(1.,.99,.97),clamp(.5+.55*n.y,0.,1.));
  vec3 base = palette[material] / 255.;
  if (material == 0) light = min(light, .96);
  // Keep the orange grille and hubs saturated when turned away from the key.
  if (material == 1 || material == 6) light = mix(light, 1., .68);
  float shine = material == 4 ? .22 : material == 5 ? 1.25 : material == 0 ? .27 : .52;
  float gleam = .20*spec(n,vec3(.5,.35,1.),22.) + .28*spec(n,key,46.) + .44*spec(n,vec3(1.,.85,-.5),26.)
                + .24*spec(n,vec3(-1.,.05,-.32),65.);
  vec3 lit = base * tint * light + shine * (gleam + .32*rim) * vec3(1.,.97,.94);
  if (material == 5) lit += (.14 + .14*sin(12.*n.y))*vec3(.85,.9,1.);
  if (material == 8) lit += .72*spec(n,vec3(-.1,.2,1.),12.);
  if (material == 13 || material == 18 || material == 33) lit += vec3(.44,.28,.12) * (gleam+rim);
  if (material == 31 || material == 20) lit = base * 1.16;
  if (material == 28) lit += .22*spec(n,key,28.);
  if (material == 16) lit = mix(lit,base,.41);
  color = vec4(lit * shade + .018,opacity);
}`;

function programFor(gl, mesh) {
  const header = new Uint32Array(mesh, 0, 3);
  const offset = 12 + header[1] * 12;
  if (header[0] !== 0x31554345 || offset + header[2] * 4 !== mesh.byteLength) {
    throw new Error("Incomplete ECU mesh");
  }
  const program = gl.createProgram();
  for (const [type, source] of [[gl.VERTEX_SHADER, vertexShader], [gl.FRAGMENT_SHADER, fragmentShader]]) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(shader));
    gl.attachShader(program, shader);
    gl.deleteShader(shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  gl.enable(gl.DEPTH_TEST);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Uint8Array(mesh, 12, offset - 12), gl.STATIC_DRAW);
  for (const [index, type, normalized, start] of [
    [0, gl.SHORT, false, 0], [1, gl.BYTE, true, 6], [2, gl.UNSIGNED_BYTE, false, 9],
  ]) {
    gl.enableVertexAttribArray(index);
    gl.vertexAttribPointer(index, 3, type, normalized, 12, start);
  }
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint32Array(mesh, offset), gl.STATIC_DRAW);
  const uniform = name => gl.getUniformLocation(program, name);
  // The exporter sorts triangles by component. A single VBO, no per-frame mesh copies.
  const indices = new Uint32Array(mesh,offset), bytes = new Uint8Array(mesh);
  const ranges = [];
  for (let i = 0; i < indices.length; i += 3) {
    const id = bytes[23 + indices[i] * 12] >> 3;
    if (id !== ranges.at(-1)?.id) ranges.push({id, start:i*4, count:0});
    ranges.at(-1).count += 3;
  }
  return { ranges, view: uniform("viewScale"), orbit: uniform("orbit"),
           pose: uniform("pose"), target: uniform("target"), shift: uniform("shift"),
           other: uniform("otherArm"), pulse: uniform("pulse"), opacity: uniform("opacity"),
           display: uniform("displayPose") };
}

const limit = (v, min, max) => Math.min(max, Math.max(min, v));
const ease = x => (1 - Math.cos(Math.PI * limit(x, 0, 1))) / 2;

export class Studio {
  constructor(root) {
    this.root = root;
    this.canvas = root.querySelector("#model");
    this.floor = root.querySelector("#floor");
    this.hint = root.querySelector("#orbit-hint");
    this.controls = root.querySelector("#view-tools");
    this.angles = root.querySelector("#angles");
    this.lens = root.querySelector("#lens-label");
    this.setCamera(cameraPlan("default"));
    this.currentPart = null;
    this.turning = false;
    this.selectedView = "default";
    this.motion = matchMedia("(prefers-reduced-motion: reduce)");
    this.state = {};
    this.yaw = -.55;
    this.pitch = .235;
    this.zoom = 1;
    this.spin = 0;
    this.waveAt = -Infinity;
    this.draw = this.draw.bind(this);
    this.canvas.addEventListener("webglcontextlost", event => {
      event.preventDefault();
      this.fallback();
    });
    this.canvas.addEventListener("webglcontextrestored", () => this.start());
    this.start();
  }

  async start() {
    try {
      const gl = this.canvas.getContext("webgl2", { alpha: true, antialias: true });
      if (!gl) return this.fallback();
      const response = await fetch("/robot.mesh");
      if (!response.ok) throw new Error("Mesh unavailable");
      this.program = programFor(gl, await response.arrayBuffer());
      this.gl = gl;
      this.root.classList.add("interactive");
      this.root.querySelector("#parts-open").hidden = false;
      this.controls.hidden = this.angles.hidden = false;
      if (!this.observer) {
        this.bind();
        this.observer = new ResizeObserver(() => this.resize());
        this.observer.observe(this.canvas);
      }
      this.resize();
      this.hint.textContent = "Drag to rotate";
    } catch (error) {
      console.warn("Showing the Blender render.", error);
      this.fallback();
    }
  }

  fallback() {
    this.gl = null;
    this.root.classList.remove("interactive");
    this.root.querySelector("#parts-open").hidden = true;
    this.root.dispatchEvent(new Event("model-unavailable"));
    this.floor.hidden = true;
    this.controls.hidden = this.angles.hidden = this.lens.hidden = true;
    this.hint.textContent = "Static preview · WebGL unavailable";
    this.canvas.tabIndex = -1;
    clearTimeout(this.idle);
  }

  resize() {
    if (!this.gl) return;
    this.floor.hidden = false;
    this.width = this.canvas.clientWidth;
    this.height = this.canvas.clientHeight;
    if (!this.width || !this.height) return;
    const dpr = Math.min(devicePixelRatio * 1.25, 2, 1920 / Math.max(this.width, this.height));
    this.canvas.width = Math.round(this.width * dpr);
    this.canvas.height = Math.round(this.height * dpr);
    this.gl.viewport(0, 0, this.canvas.width, this.canvas.height);
    this.canvas.tabIndex = 0;
    this.schedule();
  }

  setCamera(values) {
    this.camera = values;
    [this.yaw, this.pitch] = values.slice(3,5);
    this.zoom = values[7];
    this.focus = values[8];
  }

  showView(mode, locate=false) {
    if (!this.gl) return;
    const to = cameraPlan(mode), from = this.camera.slice();
    this.locating = locate;
    if (locate) {
      const back = ["main","amp","pack"].includes(mode);
      to.splice(0,7,0,-5,146,back ? 2.7 : mode === "right" ? .52 : -.52,.22,421,423);
      for (let i = 12; i < to.length; i+=4) if (!to[i]) to[i] = .078;
    }
    from[3] = to[3] + Math.atan2(Math.sin(this.yaw - to[3]), Math.cos(this.yaw - to[3]));
    from[4] = this.pitch;
    from[7] = this.zoom;
    this.transition = {start: performance.now(), from, to};
    this.currentPart = parts.find(p => p.id === mode) || null;
    this.turning = Boolean(this.currentPart);
    this.turnAt = performance.now();
    this.selectMode(mode);
    this.controls.querySelectorAll("button").forEach(button => { button.disabled = false; });
    this.schedule();
  }

  selectMode(mode) {
    if (mode === null) this.turning = false;
    this.selectedView = mode;
    this.lens.hidden = true;
    for (const b of this.angles.children) b.setAttribute("aria-pressed", String(b.dataset.camera === mode));
    this.root.classList.toggle("lens-view", mode === "lens");
  }

  finishTransition() {
    if (this.transition) this.setCamera(this.transition.to);
    this.transition = null;
  }

  bind() {
    for (const b of this.angles.children) b.addEventListener("click", () => this.showView(b.dataset.camera));
    const canvas = this.canvas;
    let drag;
    canvas.addEventListener("pointerdown", e => {
      if (e.button !== 0 || !this.gl) return;
      canvas.setPointerCapture(e.pointerId);
      this.finishTransition();
      this.selectMode(null);
      drag = { x: e.clientX, y: e.clientY, yaw: this.yaw, pitch: this.pitch, id: e.pointerId };
    });
    canvas.addEventListener("pointermove", e => {
      if (drag?.id !== e.pointerId) return;
      this.yaw = drag.yaw - (e.clientX - drag.x) * .009;
      this.pitch = limit(drag.pitch + (e.clientY - drag.y) * .006, -1.5, 1.5);
      this.schedule();
    });
    canvas.addEventListener("lostpointercapture", () => { drag = null; });
    const changeView = action => {
      if (action === "reset") return this.showView(this.currentPart?.id || "default",this.locating);
      this.finishTransition();
      this.selectMode(null);
      if (action === "plus" || action === "minus") {
        this.zoom = limit(this.zoom + (action === "plus" ? .15 : -.15), .7, 1.6);
      }
      if (action === "turn") this.yaw += Math.PI / 4;
      this.controls.querySelector('[data-view="minus"]').disabled = this.zoom <= .701;
      this.controls.querySelector('[data-view="plus"]').disabled = this.zoom >= 1.599;
      this.schedule();
    };
    for (const button of this.controls.querySelectorAll("button")) {
      button.addEventListener("click", () => changeView(button.dataset.view));
    }
    canvas.addEventListener("keydown", e => {
      if (e.key.startsWith("Arrow")) { this.finishTransition(); this.selectMode(null); }
      if (e.key === "ArrowLeft") this.yaw -= .18;
      else if (e.key === "ArrowRight") this.yaw += .18;
      else if (e.key === "ArrowUp") this.pitch = Math.min(1.5, this.pitch + .1);
      else if (e.key === "ArrowDown") this.pitch = Math.max(-1.5, this.pitch - .1);
      else if (e.key === "Home") changeView("reset");
      else if (e.key === "+") changeView("plus");
      else if (e.key === "-") changeView("minus");
      else return;
      e.preventDefault();
      this.schedule();
    });
    this.motion.addEventListener("change", () => this.schedule());
    document.addEventListener("visibilitychange", () => this.schedule());
  }

  // Polling should not redraw an idle mesh four times a second.
  update(next) {
    if (Object.keys(next).some(key => this.state[key] !== next[key])) {
      Object.assign(this.state, next);
      this.schedule();
    }
  }

  wave(active, gesture) {
    this.greeting = gesture === "greeting";
    this.waveAt = active ? performance.now() : -Infinity;
    this.schedule();
  }

  schedule() {
    if (this.frame || !this.gl || document.hidden) return;
    clearTimeout(this.idle);
    this.frame = requestAnimationFrame(this.draw);
  }

  ground(scale) {
    const ctx = this.floor.getContext("2d");
    const { width, height, yaw, pitch } = this;
    this.floor.width = this.canvas.width;
    this.floor.height = this.canvas.height;
    ctx.scale(this.floor.width / width, this.floor.height / height);
    ctx.translate(width / 2, height / 2 + scale * 143 * Math.cos(pitch));
    const tilt = Math.max(.012, Math.sin(pitch));
    ctx.scale(scale, scale * tilt);
    for (const [radius, alpha] of [[148, .32], [152, .15], [168, .10]]) {
      ctx.beginPath();
      ctx.arc(0, 0, radius, 0, Math.PI * 2);
      ctx.lineWidth = .85 / scale;
      ctx.strokeStyle = "rgba(102,86,73," + alpha + ")";
      ctx.stroke();
    }
    ctx.rotate(yaw);
    // Six orange index marks around the turntable.
    ctx.lineWidth = 1.8 / scale;
    ctx.strokeStyle = "rgba(255,96,14,.68)";
    for (let i = 0; i < 6; i++) {
      const start = i * Math.PI / 3;
      ctx.beginPath();
      ctx.arc(0, 0, 152, start, start + .24);
      ctx.stroke();
    }
    ctx.scale(1, -1);
    ctx.translate(0, 5);
    function shadow(x, y, rx, ry, opacity) {
      ctx.save();
      ctx.translate(x, y);
      ctx.scale(rx, ry);
      const grad = ctx.createRadialGradient(0, 0, 0, 0, 0, 1);
      grad.addColorStop(0, "rgba(30,26,23," + opacity + ")");
      grad.addColorStop(1, "rgba(45,39,37,0)");
      ctx.fillStyle = grad;
      ctx.fillRect(-1, -1, 2, 2);
      ctx.restore();
    }
    shadow(0, 0, 154, 166, .42);
    shadow(-4, 8, 125, 123, .48);
    for (const x of [-82, 82]) for (const y of [-61, 61]) {
      shadow(x, y, 31, 55, .8);
      shadow(x, y, 21, 21, .78);
    }
  }

  draw(now) {
    this.frame = 0;
    const gl = this.gl;
    if (!gl || !this.width || !this.height || document.hidden) return;
    if (this.transition) {
      const {start, from, to} = this.transition;
      const k = this.motion.matches ? 1 : ease((now-start)/820);
      this.setCamera(from.map((value,i) => value + (to[i]-value)*k));
      if (k >= 1) this.transition = null;
    }
    const { width, height, pitch, zoom, focus, program: p } = this;
    const part = this.currentPart?.id;
    const animate = this.turning && !this.motion.matches && !this.transition;
    const swing = animate ? Math.sin((now-this.turnAt)*.0011) : 0;
    const yaw = this.yaw + swing * (part === "inside" || part === "explode" ? .19 : .37);
    if (this.transition) this.turnAt = now;
    const frameWidth = part && width < 580 ? width * .93 : width;
    const frameHeight = part && width >= 580 ? height * .935 : height;
    const scale = Math.min(frameWidth / this.camera[5], frameHeight / this.camera[6]) * zoom;
    if (!this.transition && this.selectedView === "lens") {
      this.lens.style.left = "50%";
      this.lens.classList.remove("below");
      this.lens.querySelector("span").textContent = "ESP32-CAM";
      // Lens centre in the actual assembly is (0, -38.5, 283) mm.
      this.lens.hidden = false;
      this.lens.style.top = (height/2 - scale*(32*Math.cos(pitch) - 34.5*Math.sin(pitch))) + "px";
      this.lens.style.width = this.lens.style.height = Math.round(scale*10) + "px";
    }
    if (this.locating && this.currentPart && !this.transition) {
      const [x,y,z] = this.currentPart.view;
      const dx=x-this.camera[0], dy=y-this.camera[1];
      const px=width/2+scale*(dx*Math.cos(yaw)+dy*Math.sin(yaw));
      const py=height/2-scale*((z-this.camera[2])*Math.cos(pitch)+(dy*Math.cos(yaw)-dx*Math.sin(yaw))*Math.sin(pitch));
      this.lens.hidden = false;
      this.lens.querySelector("span").textContent = this.currentPart.title;
      this.lens.style.left = px+"px";
      this.lens.style.top = py+"px";
      this.lens.style.width = this.lens.style.height = Math.max(18,Math.min(90,scale*this.currentPart.view[5]*.68))+"px";
      this.lens.classList.toggle("below", py < 106);
    } else if (this.selectedView !== "lens") this.lens.hidden=true;
    this.floor.style.opacity = String(1-focus);
    const view = [this.canvas.width, this.canvas.height, width, height, yaw, pitch, zoom].join("/");
    if (focus < 1 && this.lastView !== view) {
      this.ground(scale);
      this.lastView = view;
    }
    const t = (now - this.waveAt) / 1000;
    const reduced = this.motion.matches;
    const waving = t >= 0 && t < 1.45;
    const lift = waving ? ease(t / .38) * ease((1.45 - t) / .4) : 0;
    const arm = !waving ? 0 : reduced ? 1.25 : lift * (this.greeting ? 1.55 : 2.15 - .38 * Math.cos(16 * t));
    const { emotion, moving, listening, speaking } = this.state;
    const thinking = this.state.thinking || emotion === "thinking";
    const face = animate && part === "oled" ? Math.floor(now/2300)%6 : waving ? 1 : thinking ? 2 : ({ happy: 1, confused: 3, alert: 4, sad: 5 }[emotion] || 0);
    const blink = now % 4500;
    const eyes = reduced ? 1 : 1 - ease(blink / 90) * ease((200 - blink) / 90);
    const speech = speaking && !reduced ? 1.2 + Math.sin(now * .021) : 0;
    const gaze = thinking ? (reduced ? 2 : Math.sin(now * .004) * 3) : 0;
    const bow = this.greeting && waving ? lift * (.16 - .15 * Math.cos(10*t)) : .055 * lift;
    const nod = (1-focus)*((listening ? .09 : 0) + (thinking ? -.09 : face === 5 ? .12 : 0) + (reduced ? 0 : bow));
    if (moving && !reduced) this.spin -= Math.min(now - (this.lastFrame || now), 65) * .004;
    this.lastFrame = now;
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    const panAngle = part === "pan" ? swing * .75 : (-.11 - .17*lift)*(part ? 0 : 1);
    const tiltAngle = part === "tilt" ? swing * .4 : nod;
    gl.uniform3f(p.target, this.camera[0],this.camera[1],this.camera[2]);
    gl.uniform1f(p.other, part === "right" ? .62*swing : 0);
    gl.uniform1f(p.pulse, animate && part === "speaker" ? Math.sin(.032*now) : 0);
    gl.uniform2f(p.view, scale * 2 / width, scale * 2 / height);
    gl.uniform2f(p.orbit, yaw, pitch);
    gl.uniform4f(p.pose, panAngle, tiltAngle, part === "left" ? swing*.62 : arm, this.spin);
    gl.uniform4f(p.display, eyes, face, speech, gaze);
    // Opaque solids first. Faded covers use depth testing without obscuring the interior.
    const drawLayer = range => {
      const k = 9 + 4*range.id, c = this.camera;
      gl.uniform3f(p.shift, c[k], c[k+1], c[k+2]);
      gl.uniform1f(p.opacity, c[k+3]);
      gl.drawElements(gl.TRIANGLES, range.count, gl.UNSIGNED_INT, range.start);
    };
    let translucent = false;
    for (const range of p.ranges) {
      const a = this.camera[12 + 4*range.id];
      if (a >= .999) drawLayer(range);
      else if (a > .001) translucent = true;
    }
    if (translucent) {
      gl.enable(gl.BLEND);
      gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      gl.depthMask(false);
      for (const range of p.ranges) {
        const a = this.camera[12 + 4*range.id];
        if (a > .001 && a < .999) drawLayer(range);
      }
      gl.depthMask(true);
      gl.disable(gl.BLEND);
    }

    if (this.transition || animate || (!reduced && (waving || moving || thinking || speaking || blink < 210))) {
      this.schedule();
    } else if (!reduced) {
      this.idle = setTimeout(() => this.schedule(), 4500 - blink);
    }
  }
}

// The same mm coordinates and joint identifiers as tools/model/export_robot.py.
// This renderer has no hardware transport and only receives presentation state.
const vertexShader = `#version 300 es
layout(location=0) in vec3 position;
layout(location=1) in vec3 normal;
layout(location=2) in vec3 finish;
uniform vec2 viewScale;
uniform vec2 orbit;
uniform vec4 pose;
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
  joint = int(finish.z);
  if (joint == 1 || joint == 6 || joint == 7) {
    p -= vec3(0., -3., 229.);
    if (joint != 7) {
      p.yz = spin(pose.y) * p.yz;
      n.yz = spin(pose.y) * n.yz;
    }
    p.xy = spin(pose.x) * p.xy;
    n.xy = spin(pose.x) * n.xy;
    p += vec3(0., -3., 229.);
  } else if (joint == 3) {
    // Left horn rotates about its actual shoulder shaft.
    p.yz = spin(-pose.z) * (p.yz - vec2(-3., 183.)) + vec2(-3., 183.);
    n.yz = spin(-pose.z) * n.yz;
  } else if (joint == 4 || joint == 5) {
    vec2 axle = vec2(joint == 4 ? -61. : 61., 32.5);
    p.yz = spin(pose.w) * (p.yz - axle) + axle;
    n.yz = spin(pose.w) * n.yz;
  }
  vec3 eye = camera(p - vec3(0., -5., 143.));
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
uniform vec4 displayPose;  // eyelid height, smile, speech, gaze
// sRGB material slots from the Blender assembly, in FINISHES order.
const vec3 palette[11] = vec3[11](
  vec3(246,246,244), vec3(255,96,14), vec3(22,24,28),
  vec3(32,35,41), vec3(23,24,27), vec3(188,192,198),
  vec3(255,101,14), vec3(8,11,14), vec3(57,62,70),
  vec3(36,38,43), vec3(17,18,21)
);
float spec(vec3 n, vec3 light, float gloss) {
  return pow(max(0.,dot(n,normalize(normalize(light)+vec3(0.,0.,1.)))), gloss);
}

vec3 screen() {
  vec2 uv = model.xz-vec2(0.,260.);
  vec2 p = vec2(abs(uv.x - displayPose.w)-11.5, uv.y-2.8);
  float eye = length(vec2(p.x, max(0.,abs(p.y)-1.65))) - 3.3;
  float happy = max(abs(length(p+vec2(0.,1.))-4.2)-1.35, -p.y-1.);
  eye = mix(eye, happy, displayPose.y);
  float blink = max(abs(p.x)-3.7,abs(p.y)-.7);
  eye = mix(blink,eye,displayPose.x);
  float mouth = max(abs(uv.y + 6.65 - .07*uv.x*uv.x)-1.0-displayPose.z, abs(uv.x)-6.);
  float d = min(eye,mouth);
  float glow = exp(-.68*max(d,0.));
  vec3 glass = vec3(.01,.018,.028) + .025*(uv.y+14.)/28.;
  return glass + vec3(.10,.61,.34)*glow + vec3(.60,.42,.47)*(1.-smoothstep(-.35,.45,d));
}
void main() {
  if (joint == 6) {
    color = vec4(screen(),1.);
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
  color = vec4(lit * shade + .018,1.);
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
  return { count: header[2], view: uniform("viewScale"), orbit: uniform("orbit"),
           pose: uniform("pose"), display: uniform("displayPose") };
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
      this.controls.hidden = false;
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
    this.floor.hidden = true;
    this.controls.hidden = true;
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

  bind() {
    const canvas = this.canvas;
    let drag;
    canvas.addEventListener("pointerdown", e => {
      if (e.button !== 0 || !this.gl) return;
      canvas.setPointerCapture(e.pointerId);
      drag = { x: e.clientX, y: e.clientY, yaw: this.yaw, pitch: this.pitch, id: e.pointerId };
    });
    canvas.addEventListener("pointermove", e => {
      if (drag?.id !== e.pointerId) return;
      this.yaw = drag.yaw - (e.clientX - drag.x) * .009;
      this.pitch = limit(drag.pitch + (e.clientY - drag.y) * .006, .055, 1.05);
      this.schedule();
    });
    canvas.addEventListener("lostpointercapture", () => { drag = null; });
    const changeView = action => {
      if (action === "reset") {
        this.yaw = -.55;
        this.pitch = .235;
        this.zoom = 1;
      }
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
      if (e.key === "ArrowLeft") this.yaw -= .18;
      else if (e.key === "ArrowRight") this.yaw += .18;
      else if (e.key === "ArrowUp") this.pitch = Math.min(1.05, this.pitch + .1);
      else if (e.key === "ArrowDown") this.pitch = Math.max(.055, this.pitch - .1);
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

  // Polling status should not redraw an idle 126k-triangle mesh four times a second.
  update(next) {
    if (Object.keys(next).some(key => this.state[key] !== next[key])) {
      Object.assign(this.state, next);
      this.schedule();
    }
  }

  wave(active) {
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
    const tilt = Math.sin(pitch);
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
    const { width, height, yaw, pitch, zoom, program: p } = this;
    const scale = Math.min(width / 374, height / (382 + 34 * Math.sin(pitch))) * zoom;
    const view = [this.canvas.width, this.canvas.height, width, height, yaw, pitch, zoom].join("/");
    if (this.lastView !== view) {
      this.ground(scale);
      this.lastView = view;
    }
    const t = (now - this.waveAt) / 1000;
    const reduced = this.motion.matches;
    const waving = t >= 0 && t < 1.45;
    const lift = waving ? ease(t / .38) * ease((1.45 - t) / .4) : 0;
    const arm = !waving ? 0 : reduced ? 1.25 : lift * (2.15 - .38 * Math.cos(16 * t));
    const { happy, moving, listening, speaking, thinking } = this.state;
    const blink = now % 4500;
    const eyes = reduced ? 1 : 1 - ease(blink / 90) * ease((200 - blink) / 90);
    const speech = speaking && !reduced ? 1.2 + Math.sin(now * .021) : 0;
    const gaze = thinking && !reduced ? Math.sin(now * .006) * 3 : 0;
    const nod = (listening ? .09 : 0) + (thinking ? -.09 : 0) + (reduced ? 0 : .055 * lift);
    if (moving && !reduced) this.spin -= Math.min(now - (this.lastFrame || now), 65) * .004;
    this.lastFrame = now;
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.uniform2f(p.view, scale * 2 / width, scale * 2 / height);
    gl.uniform2f(p.orbit, yaw, pitch);
    gl.uniform4f(p.pose, -.11 - .17 * lift, nod, arm, this.spin);
    gl.uniform4f(p.display, eyes, happy || waving ? 1 : 0, speech, gaze);
    gl.drawElements(gl.TRIANGLES, p.count, gl.UNSIGNED_INT, 0);

    if (!reduced && (waving || moving || thinking || speaking || blink < 210)) {
      this.schedule();
    } else if (!reduced) {
      this.idle = setTimeout(() => this.schedule(), 4500 - blink);
    }
  }
}

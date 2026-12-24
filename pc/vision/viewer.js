'use strict';
const $ = id => document.getElementById(id);
const video = $('video'), boxes = $('boxes'), pen = boxes.getContext('2d');
const sample = document.createElement('canvas');
const people = new Map(), saved = new Set();
// Store three float vectors per profile. Never serialize frames or canvas pixels.
let db, loadingProfiles = true;
function storageLabel() {
  $('storage').textContent = db
    ? saved.size + ' saved here · ' + (people.size - saved.size) + ' temporary'
    : 'Storage unavailable. New profiles last for this tab only.';
}
function changeProfiles(action) {
  return new Promise((resolve,reject) => {
    const tx = db.transaction('profiles','readwrite');
    tx.oncomplete = resolve;
    tx.onabort = () => reject(tx.error);
    action(tx.objectStore('profiles'));
  });
}
function openProfiles() {
  return new Promise((resolve,reject) => {
    const request = indexedDB.open('ECU.RobotVision.v1.' + location.pathname,1);
    request.onupgradeneeded = () => request.result.createObjectStore('profiles',{keyPath:'name'});
    request.onerror = () => reject(request.error);
    request.onsuccess = () => {
      db = request.result;
      const read = db.transaction('profiles').objectStore('profiles').getAll();
      read.onerror = () => reject(read.error);
      read.onsuccess = () => {
        for (const {name,samples} of read.result) {
          if (typeof name !== 'string' || !Array.isArray(samples) || samples.length !== 3 ||
              !samples.every(x => x instanceof Float32Array && x.length===128 && x.every(Number.isFinite))) continue;
          saved.add(name);
          people.set(name,samples);
        }
        resolve();
      };
    };
  });
}
async function restoreProfiles() {
  try {
    await openProfiles();
    if (saved.size && !$('recognize').disabled) $('recognize').checked = $('detect').checked = true;
  } catch {
    db = null;
    $('remember').checked = false;
    $('remember').disabled = true;
  }
  loadingProfiles = false;
  controls();
}
async function forget(name) {
  if (name === undefined && !confirm('Delete all saved and temporary profiles for this viewer?')) return;
  try {
    if (name === undefined) {
      if (db) await changeProfiles(store => store.clear());
      people.clear();
      saved.clear();
    } else {
      if (saved.has(name)) await changeProfiles(store => store.delete(name));
      people.delete(name);
      saved.delete(name);
    }
    controls();
    note('Removed. Reload any other open viewer tabs.');
  } catch { note('Deletion failed. Check browser storage permissions.'); }
}
$('erase').onclick = () => forget();
let active, ready = false, busy = false, revision = 0, taking = null;
let lastInference = 0, lastResult = 0;
const camera = 'http://192.168.4.1';
const note = msg => $('message').textContent = msg;

const worker = new Worker(URL.createObjectURL(new Blob([$('worker').textContent],{type:'text/javascript'})));
let pending;
function failed(err) {
  console.error(err);
  ready = false;
  if (pending) pending.reject(err);
  $('engine').textContent = 'AI UNAVAILABLE';
  $('detect').checked = $('recognize').checked = false;
  $('detect').disabled = $('recognize').disabled = true;
  controls();
}
worker.onerror = failed;
worker.onmessage = ({data}) => {
  if (data.error) return failed(data.error);
  if (data.backend) {
    ready = true;
    $('engine').textContent = 'AI READY · ' + data.backend.toUpperCase();
  } else {
    pending.resolve(data.results);
    pending = null;
  }
};
function distance(a,b) {
  return Math.sqrt(a.reduce((sum,n,i) => sum+(n-b[i])**2,0));
}
function clearOverlay() {
  pen.clearRect(0, 0, boxes.width, boxes.height);
  $('faces').textContent = '';
}
function controls() {
  revision++;
  taking = null;
  clearOverlay();
  $('enrollment').hidden = !$('recognize').checked;
  $('tip').hidden = $('recognize').checked;
  $('enroll').disabled = !active || loadingProfiles || !$('empty').hidden;
  $('erase').hidden = people.size===0;
  if (!loadingProfiles) storageLabel();
  $('enroll').textContent = 'Enroll';
  const container = $('people');
  container.replaceChildren();
  for (const name of people.keys()) {
    const row = document.createElement('div'), remove = document.createElement('button');
    row.className = 'row';
    remove.textContent = 'Forget';
    remove.onclick = () => forget(name);
    row.append(name + (saved.has(name) ? ' · saved' : ' · temporary'), remove);
    container.append(row);
  }
}
$('detect').onchange = () => {
  if (!$('detect').checked) $('recognize').checked = false;
  controls(); note('');
};
$('recognize').onchange = () => {
  if ($('recognize').checked) $('detect').checked = true;
  controls(); note('');
};
$('enroll').onclick = () => {
  if (taking) { controls(); note('Enrollment canceled.'); return; }
  const name = $('name').value.trim();
  if (!name || people.has(name)) return note('Choose a new display name first.');
  if (!ready || !active) return note('Wait for the camera and AI to be ready.');
  revision++;
  taking = { name, samples: [], persist: $('remember').checked };
  $('enroll').textContent = 'Cancel';
  note('Look at the camera alone. Hold still for three samples.');
};
function match(descriptor) {
  const candidates = [];
  for (const [name, samples] of people) {
    const total = samples.reduce((n, x) => n + distance(x, descriptor), 0);
    candidates.push({name, d: total / samples.length});
  }
  candidates.sort((a,b) => a.d - b.d);
  const [first, second] = candidates;
  return first && first.d < 0.48 && (!second || second.d - first.d > 0.06)
    ? first.name : 'Unknown';
}
async function collect(results) {
  if (results.length !== 1) {
    taking.samples.length = 0;
    return note('Keep exactly one face in view to enroll.');
  }
  const {descriptor, detection} = results[0];
  if (detection.score < .55 || detection.box.width < 65) {
    return note('Move closer and face a light source.');
  }
  const {samples, name} = taking;
  if (samples.some(x => distance(x, descriptor) > .48)) {
    samples.length = 0;
    return note('Face changed. Restarting the three samples.');
  }
  samples.push(descriptor);
  note('Hold still · ' + samples.length + ' / 3');
  if (samples.length === 3) {
    const persist = taking.persist;
    taking = null;
    people.set(name, samples);
    $('name').value = '';
    controls();
    if (!persist) return note(name + ' enrolled for this tab only.');
    try {
      await changeProfiles(store => store.put({name,samples}));
      saved.add(name);
      controls();
      note(name + ' saved. Reopen this file in the same browser profile.');
    } catch {
      note('Save failed. This profile is temporary. Check browser storage permissions.');
    }
  }
}
async function analyze(now) {
  if (now - lastResult > 1600 && $('faces').textContent) clearOverlay();
  if (!ready || busy || !$('detect').checked || now - lastInference < 300 || document.hidden) return;
  busy = true;
  lastInference = now;
  const version = revision;
  try {
    const width = Math.min(480, video.width);
    const height = Math.round(width * video.height / video.width);
    if (sample.width !== width || sample.height !== height) {
      sample.width = width;
      sample.height = height;
    }
    const ctx = sample.getContext('2d', {willReadFrequently:true});
    ctx.filter = $('lift').checked ? 'brightness(125%)' : 'none';
    ctx.drawImage(video, 0, 0, sample.width, sample.height);
    const recognize = $('recognize').checked;
    const pixels = ctx.getImageData(0,0,sample.width,sample.height);
    const results = await new Promise((resolve,reject) => {
      pending = {resolve,reject};
      worker.postMessage({pixels,recognize},[pixels.data.buffer]);
    });
    if (version !== revision || performance.now() - now > 1800) return;
    if (taking) await collect(results);
    clearOverlay();
    const names = [];
    const scale = video.width / sample.width;
    const size = Math.max(13, Math.round(video.width / 38));
    pen.font = 'bold ' + size + 'px Segoe UI, sans-serif';
    pen.lineWidth = Math.max(2, size/7);
    for (const result of results) {
      const label = recognize ? match(result.descriptor) : 'Face';
      names.push(label);
      const b = result.detection.box;
      const x = Math.max(0, b.x * scale), y = Math.max(0, b.y * scale);
      pen.strokeStyle = pen.fillStyle = '#ff792e';
      pen.strokeRect(x, y, b.width*scale, b.height*scale);
      const top = Math.max(0, y-size-9);
      const w = Math.min(video.width, pen.measureText(label).width+14);
      const left = Math.min(x, video.width-w);
      pen.fillRect(left, top, w, size+9);
      pen.fillStyle = '#101112';
      pen.fillText(label, left+7, top+size+2, w-12);
    }
    lastResult = performance.now();
    let summary = names.length ? names.length + ' in view · ' + names.join(' / ') : 'No face detected. Try closer, with light in front.';
    if (recognize && !people.size && !taking) summary += ' · No profiles here. Check the browser and file location.';
    else if (recognize && !taking && names.includes('Unknown')) summary += ' · No confident match among ' + people.size + ' profiles.';
    $('faces').textContent = summary;
    $('engine').textContent = 'AI · ' + Math.round(lastResult-now) + ' MS';
  } catch (err) {
    console.error(err);
    $('detect').checked = $('recognize').checked = false;
    controls(); note('Analysis stopped. Try reloading in Edge or Chrome.');
  } finally { busy = false; }
}
function preview() {
  video.style.filter = 'grayscale(' + Number($('gray').checked) + ') brightness(' +
    ($('lift').checked ? 1.25 : 1) + ')';
}
$('gray').onchange = $('lift').onchange = preview;
preview();

// RobotCamera sends Content-Length on each part. Keep only the newest complete JPEG.
async function stream(run) {
  const response = await fetch(camera + ':81/stream', {signal:run.abort.signal});
  if (!response.ok) throw Error('Stream unavailable');
  const reader = response.body.getReader();
  const buffer = new Uint8Array(1024*1024);
  const decoder = new TextDecoder();
  let used = 0, start = 0, length = 0;
  while (active === run) {
    const {done, value} = await reader.read();
    if (done) throw Error('Stream ended');
    for (let offset=0; offset<value.length; offset+=65536) {
      const chunk = value.subarray(offset,offset+65536);
      if (used + chunk.length > buffer.length) throw Error('Unexpected camera frame size');
      buffer.set(chunk,used);
      used += chunk.length;
      while (used) {
        if (!length) {
          const header = decoder.decode(buffer.subarray(0,Math.min(used,2048)));
          const end = header.indexOf('\r\n\r\n');
          if (end < 0 && used < 2048) break;
          const m = header.slice(0,end).match(/Content-Length:\s*(\d+)/i);
          if (end < 0 || !m || !Number(m[1])) throw Error('Unexpected stream format');
          start = end + 4;
          length = Number(m[1]);
        }
        if (used < start + length) break;
        run.next = new Blob([buffer.subarray(start,start+length)], {type:'image/jpeg'});
        buffer.copyWithin(0,start+length,used);
        used -= start + length;
        length = 0;
      }
    }
    if (run.next && !run.painting) paint(run).catch(err => fail(run,err));
  }
}
async function paint(run) {
  run.painting = true;
  while (run.next && active === run) {
    const data = run.next;
    run.next = null;
    let frame;
    try { frame = await createImageBitmap(data); }
    catch { run.bad++; continue; }
    if (run !== active) { frame.close(); return; }
    if (video.width !== frame.width || video.height !== frame.height) {
      revision++;
      video.width = boxes.width = frame.width;
      video.height = boxes.height = frame.height;
      $('stage').style.aspectRatio = frame.width + '/' + frame.height;
      clearOverlay();
    }
    video.getContext('2d').drawImage(frame,0,0);
    frame.close();
    const now = performance.now();
    if (run.live) run.maxGap = Math.max(run.maxGap, now - run.last);
    run.last = now;
    run.live = true;
    $('stage').classList.remove('stalled');
    if (!$('empty').hidden) {
      $('empty').hidden = true;
      $('enroll').disabled = loadingProfiles;
      $('rate').textContent = 'LIVE';
      run.since = now;
      run.count = 0;
      note('');
    }
    run.count++;
    run.frames++;
    run.bytes += data.size;
    if (!run.windowStart) run.windowStart = now;
    if (now-run.since >= 1000) {
      $('rate').textContent = video.width+' × '+video.height+' · '+(1000*run.count/(now-run.since)).toFixed(1)+' FPS';
      run.count = 0;
      run.since = now;
    }
    if (now - run.windowStart >= 4100) adjust(run,now);
    analyze(now);
  }
  run.painting = false;
}
// Lower OV2640 JPEG values keep more detail but require more Wi-Fi bandwidth.
// Change the camera on its separate control port without reopening a healthy stream.
const levels = [[5,13],[5,11],[6,12],[6,10],[8,12],[8,10],[8,8]];
const manual = {5:[5,12],6:[6,11],8:[8,10],9:[9,10]};
let retryTimer, retries=0, level=3, reconnects=0;
const wired = () => $('source').value === 'usb';
const automatic = () => !wired() && $('preset').value === 'auto';
const target = () => automatic() ? levels[level] : manual[$('preset').value];
function describe(run) {
  if (wired()) {
    $('link').textContent = 'Wired · 1 Mbaud' + (run.stats || '') + ' · skipped ' + run.bad;
    return;
  }
  const mode = automatic() ? 'Auto' : 'Fixed';
  const [size,q] = target();
  const width = {5:320,6:400,8:640,9:800}[size];
  $('link').textContent = mode + ' · ' + width + ' px · JPEG ' + q +
    (run.stats || '') + ' · ' + reconnects + ' reconnects';
}
async function configure(run) {
  if (active !== run || run.setting || run.usb) return;
  run.setting = true;
  try {
    const [framesize,quality] = target();
    const low = $('lift').checked;
    const settings = {framesize, quality};
    if (run.status.face_detect) settings.face_detect = 0;
    // Sensor auto exposure and gain are helpful in a dim classroom.
    for (const [k,v] of Object.entries({aec:1,agc:1,awb:1,ae_level:low?1:0,gainceiling:low?2:0})) {
      if (k in run.status) settings[k] = v;
    }
    for (const [k,v] of Object.entries(settings)) {
      if (active !== run) return;
      if (run.status[k] === v) continue;
      await run.request('/control?var='+k+'&val='+v);
      run.status[k] = v;
    }
    describe(run);
  } finally { run.setting = false; }
}
function adjust(run,now) {
  const elapsed = now-run.windowStart;
  const fps = run.frames*1000/elapsed;
  const gap = run.maxGap;
  run.stats = ' · '+Math.round(run.bytes/elapsed)+' kB/s · longest gap '+Math.round(gap)+' ms';
  run.frames = run.bytes = run.maxGap = 0;
  run.windowStart = now;
  retries = 0;
  if (automatic() && !run.setting) {
    const previous = level;
    // Back off quickly on congestion. Require sustained headroom to increase detail.
    if (fps < 8 || gap > 1100) {
      level = Math.max(0, level-(fps < 4 ? 2 : 1));
      run.good = 0;
      run.hold = now + 18000;
    } else if (fps > 14 && gap < 300 && now > run.hold) {
      if (++run.good >= 3) {
        level = Math.min(levels.length-1,level+1);
        run.good = 0;
      }
    } else run.good = 0;
    if (previous !== level) configure(run).catch(err=>fail(run,err));
  }
  describe(run);
}
function stop() {
  clearTimeout(retryTimer);
  retryTimer = null;
  active?.abort.abort();
  active = null;
  controls();
  $('stage').classList.remove('stalled');
  video.getContext('2d').clearRect(0,0,video.width,video.height);
  $('connect').textContent = 'Connect camera';
  $('state').textContent = 'Waiting for camera';
  $('empty').hidden = false;
  $('rate').textContent = 'NO SIGNAL';
  $('link').textContent = wired() ? 'Resolution and compression are set by the USB sketch.' : automatic() ? 'Auto adjusts resolution and JPEG compression to match your connection.' : 'Fixed resolution. Choose Auto if the video stalls.';
  note('');
}
function fail(run,err) {
  if (active !== run) return;
  stop();
  if (run.usb) {
    note(err.message + '. Use RobotCameraUSB at 1 Mbaud. Close other serial apps and reconnect.');
    return;
  }
  if (automatic() && run.live) level = Math.max(0,level-1);
  if (retries >= 5) {
    note('Camera still unavailable. Check ECU-RobotCam Wi-Fi, close other streams and allow local network access. Click Connect camera to retry.');
    return;
  }
  const seconds = Math.min(6,2**retries++);
  $('connect').textContent = 'Disconnect';
  $('state').textContent = 'Retrying in '+seconds+' s';
  note(err.message + '. Retry ' + retries + ' of 5.');
  retryTimer = setTimeout(()=>{reconnects++;connect(true);},seconds*1000);
}
async function connect(retry=false) {
  stop();
  if (!retry) { level=3; retries=0; reconnects=0; }
  const run = active = {abort:new AbortController(), count:0, last:performance.now(),
    frames:0, bytes:0, maxGap:0, good:0, bad:0, hold:0, usb:wired()};
  $('connect').textContent = 'Disconnect';
  $('state').textContent = retry ? 'Reconnecting…' : 'Connecting…';
  const signal = run.abort.signal;
  try {
    if (run.usb) {
      await usbStream(run);
      return;
    }
    run.request = async path => {
      const res = await fetch(camera + path, {signal:AbortSignal.any([signal,AbortSignal.timeout(4000)]),cache:'no-store'});
      if (!res.ok) throw Error('Camera rejected ' + path);
      return res;
    };
    run.status = await (await run.request('/status')).json();
    if (active !== run) return;
    await configure(run);
    run.last = performance.now();
    await stream(run);
  } catch(err) { fail(run,err); }
}
setInterval(() => {
  if (!active || active.choosing) return;
  const age = performance.now()-active.last;
  if (active.live && age > 1600 && $('empty').hidden) {
    $('state').textContent = 'Paused · waiting for a frame';
    $('stage').classList.add('stalled');
    $('empty').hidden = false;
    $('rate').textContent = 'STALE FRAME';
    controls();
    if (automatic() && level > 0 && !active.setting) {
      const run = active;
      level--;
      configure(run).catch(err => fail(run,err));
    }
  }
  if (age > (active.live ? 5200 : 12000)) fail(active,Error('No frames received'));
},400);
$('connect').onclick = () => active || retryTimer ? stop() : connect();
$('preset').onchange = () => { if (active || retryTimer) connect(); else stop(); };
$('lift').onchange = () => {
  preview();
  const run = active;
  if (run?.live) configure(run).catch(err=>fail(run,err));
};
$('source').onchange = () => {
  stop();
  $('wired').hidden = !wired();
  $('preset').hidden = $('wirelessHint').hidden = wired();
  $('transport').textContent = wired() ? 'LOCAL CAMERA · USB' : 'LOCAL CAMERA · 192.168.4.1';
  $('instructions').textContent = wired()
    ? 'Upload RobotCameraUSB first, then select the FTDI serial port.'
    : 'Join ECU-RobotCam-… and close the original stream.';
};
window.addEventListener('pagehide', () => { people.clear(); saved.clear(); db?.close(); stop(); });
window.addEventListener('pageshow', event => { if (event.persisted) location.reload(); });
controls();
restoreProfiles();

// Start anywhere in a continuous UART stream. Keep partial headers between reads.
function usbParser(run) {
  const buf = new Uint8Array(600000);
  const view = new DataView(buf.buffer);
  let used = 0;
  return chunk => {
    if (used+chunk.length > buf.length) { used = 0; run.bad++; }
    if (chunk.length > buf.length) return;
    buf.set(chunk,used);
    used += chunk.length;
    let offset = 0;
    while (offset+8 <= used) {
      if (view.getUint32(offset) !== 0x45435556) { offset++; continue; }
      const size = view.getUint32(offset+4,true);
      if (size < 4 || size > 524288) { offset++; continue; }
      const end = offset+8+size;
      // Damage to the size field used to block several seconds of good frames.
      // A new ECUV header followed by a JPEG start takes precedence.
      if (end > used) {
        let next = offset+8;
        for (; next+10 <= used; next++) {
          if (buf[next]===69 && view.getUint32(next)===0x45435556 &&
              buf[next+8]===255 && buf[next+9]===216) break;
        }
        if (next+10 > used) break;
        run.bad++;
        offset = next;
        continue;
      }
      if (buf[offset+8] !== 255 || buf[offset+9] !== 216 || buf[end-2] !== 255 || buf[end-1] !== 217) {
        run.bad++;
        offset++;
        continue;
      }
      run.next = new Blob([buf.subarray(offset+8,end)],{type:'image/jpeg'});
      offset = end;
    }
    if (offset) {
      buf.copyWithin(0,offset,used);
      used -= offset;
    }
  };
}
async function usbStream(run) {
  if (!navigator.serial) throw Error('Open in desktop Edge or Chrome');
  run.choosing = true;
  const port = await navigator.serial.requestPort();
  if (active !== run) return;
  run.choosing = false;
  run.last = performance.now();
  await port.open({baudRate:1000000,bufferSize:65536});
  let reader;
  const cancel = () => reader?.cancel().catch(()=>{});
  try {
    if (active !== run) return;
    reader = port.readable.getReader();
    run.abort.signal.addEventListener('abort',cancel);
    const push = usbParser(run);
    while (active === run) {
      const {value,done} = await reader.read();
      if (done) throw Error('Serial feed closed');
      push(value);
      if (run.next && !run.painting) paint(run).catch(err=>fail(run,err));
    }
  } finally {
    run.abort.signal.removeEventListener('abort',cancel);
    reader?.releaseLock();
    await port.close().catch(()=>{});
  }
}

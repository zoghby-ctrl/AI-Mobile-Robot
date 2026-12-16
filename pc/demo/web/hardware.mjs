// Positions use the CAD frame in millimetres. Extra modules are proposed mount locations.
export const parts = [
  ["inside","Inside the robot","Full assembly","The covers fade to show how the electronics fit inside the original body.","دي محاكاة للروبوت بتاعنا في الجامعة المصرية الصينية. تعالوا نشوفه من جوّه.",[0,-6,146,-.54,.22,360,389],[]],
  ["oled","OLED face","Head · SSD1309","The 2.42-inch display shows six expressions on a 128 × 64 pixel screen.","الشاشة دي بتعرض ست تعبيرات مختلفة. بصّوا على العينين وهما بيرمشوا.",[0,-29,260,-.38,.23,105,82],[3]],
  ["camera","ESP32-CAM","Head · OV2640","The ribbon connects the lens above the eyes to a separate camera board inside the head.","فوق العينين فيه عدسة. الشريط البرتقالي بيوصلها ببوردة الكاميرا جوّه الراس.",[0,-16,282,.40,1.04,72,73],[2]],
  ["mic","INMP441 mic","Head · Digital audio","A clip beside the lens holds the digital microphone. The main ESP32 reads its audio.","جنب العدسة فيه ميكروفون صغير. ده اللي بيلقط صوتك وإنت بتتكلم.",[26.5,-32,282,-.52,.32,18,18],[4]],
  ["main","ESP32 DevKit","Torso · 38 pins","The main board reads the sensors and controls the OLED and four servo signals. USB connects it to the laptop.","دي بوردة التحكّم الرئيسية. بتقرا الحسّاسات وبتتحكّم في الشاشة وحركة الروبوت.",[0,22,139,2.56,.20,74,80],[1]],
  ["pan","Neck pan","Neck base · MG90S","This servo turns the head left and right around the vertical shaft.","الموتور ده بيلفّ الراس يمين وشمال.",[0,4,188,-.83,.48,54,55],[5]],
  ["tilt","Neck tilt","Neck yoke · MG90S","The second neck servo tilts the head around a horizontal shaft.","والتاني بيخلّي الراس تتحرّك لفوق ولتحت.",[5,4,229,1.03,.52,60,60],[6]],
  ["left","Left shoulder","Left arm · MG90S","The horn rotates the arm around its shoulder. The wave in the simulator uses this joint.","السيرفو ده بيحرّك الدراع الشمال عشان الروبوت يسلّم عليكم.",[-44,4,183,-1.04,.51,60,60],[7]],
  ["right","Right shoulder","Right arm · MG90S","A fourth servo gives the other arm its own pivot and control signal.","وده السيرفو الرابع. بيحرّك الدراع اليمين لوحده.",[44,4,183,.98,.5,60,60],[8]],
  ["amp","PAM8403 amp","Rear carrier · Audio","The proposed amplifier takes analog audio from the laptop and drives one speaker.","مكبّر الصوت بياخد الإشارة من اللابتوب وبيبعتها للسمّاعة.",[-34,23,140,2.62,.39,37,37],[10]],
  ["speaker","Square speaker","Chest · 4 Ω, 3 W","A 53 mm square frame holds the speaker behind the orange grille.","السمّاعة ورا الشبكة البرتقالي اللي في صدر الروبوت.",[0,-37,148,-.51,.24,88,87],[9]],
  ["sonar","HC-SR04","Front bracket · Range","One transducer sends an ultrasonic pulse. The other receives the echo to measure distance.","الحسّاس اللي قدّام بيبعت موجة صوتية. من وقت رجوعها بنعرف المسافة.",[0,-126,118,-.40,.20,65,52],[11]],
  ["pack","3S battery","Lower deck · Rear sled","The proposed pack sits low between the decks. The straps hold it on the rear tray.","البطارية تحت، بين الدورين. وفيه حزامين بيثبّتوها في مكانها.",[0,44,70,-.48,.78,142,137],[14]],
  ["big","Servo buck","Lower deck · Front","The larger converter supplies all four servos. Its current rating still needs a load test.","المحوّل الكبير مخصّص للأربع موتورات بتوع الراس والدراعين.",[0,-57,62,-.38,.96,99,90],[12]],
  ["small","LM2596 buck","Lower deck · Centre","A second converter supplies the range sensor and amplifier on a separate 5 V rail.","المحوّل الصغير بيغذّي حسّاس المسافة ومكبّر الصوت.",[8,-19,62,.33,1.06,66,64],[13]],
  ["cables","Wiring loom","Head to base · Routing study","The coloured bundles show proposed cable routes. The servo and accessory supplies share a ground but use separate positive rails.","دي مسارات الأسلاك المقترحة. هنجربها عملي عشان نتأكد إن الحركة تفضل سهلة.",[0,-32,168,-.85,.24,316,302],[15,26,1,4,10,11,12,13,14,16]],
  ["drive","Chassis & wheels","Base · Four wheels","The wheels move only in the simulator. The physical bench build keeps the wheel motors disconnected.","العجل بيتحرّك في المحاكاة بس. في التجربة العملية هنسيب مواتير العجل مفصولة.",[0,-1,32,-.61,.33,355,247],[17,0,23]],
  ["explode","Exploded view","Assembly · Proposed layout","The covers and modules separate to reveal the mounting order. Physical fit and travel still need a bench test.","ودلوقتي شايفين كل جزء في مكانه. الخطوة الجاية نركّب القطع ونجرّبها على الطبيعة.",[0,-8,182,-.47,.25,650,655],[]]
].map(([id,title,where,en,ar,view,groups]) => ({id,title,where,en,ar,view,groups}));

// Independent displacement vectors keep each PCB and its contacts together.
const spread = [[0,0,-24],[0,103,32],[-87,-55,92],[0,-88,74],[98,-48,88],
  [0,0,31],[0,0,59],[-57,0,22],[57,0,22],[0,-85,26],[71,78,40],
  [0,-74,15],[-109,-31,4],[115,-10,-3],[0,117,-12],[0,0,0],[0,12,0],
  [0,0,-52],[0,50,128],[0,47,26],[0,-145,26],[0,0,21],[0,108,21],
  [0,-35,-23],[0,0,51],[0,77,26],[0,0,0]];

export function cameraPlan(mode) {
  const selected = parts.find(p => p.id === mode);
  const cut = mode === "inside", exploded = mode === "explode";
  const view = selected?.view || (mode === "lens" ? [0,-4,251,-.11,.08,157,146]
    : [0,-5,143,mode === "front" ? 0 : -.55,mode === "front" ? .08 : .235,374,390]);
  const layers = spread.map(([x,y,z],i) => {
    let opacity = 1;
    if (cut) opacity = [18,19,20,22,25].includes(i) ? .076 : [0,21,24].includes(i) ? .29 : 1;
    else if (exploded) opacity = [15,26].includes(i) ? 0 : [18,19,22].includes(i) ? .34 : 1;
    else if (selected) opacity = selected.groups.includes(i) ? 1 : 0;
    return [exploded ? x : 0,exploded ? y : 0,exploded ? z : 0,opacity];
  });
  return [...view,1,selected || mode === "lens" ? 1 : 0,...layers.flat()];
}


export function hardwareTour(studio, openPanel, closePanel, stopSpeech) {
  const $ = id => document.getElementById(id);
  const panel = $("parts"), list = $("part-list"), play = $("part-play");
  const stage = studio.root, index = $("part-index"), readout = $("part-title");
  let step = 0, timer, locating = false, playing = false, track, lang = "ar", ticket = 0;
  const recordings = window.ECU_TOUR;
  const fmt = n => String(n).padStart(2,"0");
  const options = parts.map((p,i) => {
    const b = document.createElement("button"), num = document.createElement("span");
    b.type = "button";
    b.dataset.part = p.id;
    b.title = p.where;
    num.textContent = fmt(i+1);
    b.append(num, p.title);
    b.addEventListener("click", () => { pause(); select(i); });
    list.append(b);
    return b;
  });
  function updateText() {
    const p = parts[step];
    readout.textContent = p.title;
    $("part-place").textContent = p.where;
    $("part-caption").textContent = p[lang];
    $("part-caption").dir = lang === "ar" ? "rtl" : "ltr";
    $("part-caption").lang = lang === "ar" ? "ar-EG" : "en";
    index.textContent = fmt(step+1) + " / " + fmt(parts.length);
    for (const b of panel.querySelectorAll("[data-tour-lang]")) {
      b.setAttribute("aria-pressed",String(b.dataset.tourLang === lang));
    }
    $("component-name").textContent = p.title;
    $("component-number").textContent = fmt(step+1) + "  /  " + fmt(parts.length);
    $("component-name").title = p.where;
  }
  function select(i) {
    step = (i + parts.length) % parts.length;
    updateText();
    for (const [k,b] of options.entries()) b.setAttribute("aria-pressed", String(k === step));
    const b = options[step];
    if (b.offsetTop < list.scrollTop || b.offsetTop+b.offsetHeight > list.scrollTop+list.clientHeight)
      list.scrollTop = Math.max(0,b.offsetTop-list.clientHeight/2);
    locating = false;
    $("locate-part").hidden = ["inside","explode"].includes(parts[step].id);
    $("locate-part").textContent = "Locate";
    studio.showView(parts[step].id);
    stage.classList.add("inspecting");
    studio.canvas.setAttribute("aria-label",parts[step].title + ". Drag to rotate. Page Up and Page Down switch parts.");
    $("part-modes").hidden = false;
    syncSpin();
  }
  $("locate-part").onclick = () => {
    pause();
    locating = !locating;
    $("locate-part").textContent = locating ? "Close-up" : "Locate";
    studio.showView(parts[step].id,locating);
    syncSpin();
  };
  function syncSpin() {
    $("part-spin").setAttribute("aria-pressed",String(studio.turning && !studio.motion.matches));
    $("part-spin").disabled = studio.motion.matches;
    $("part-spin").title = studio.turning ? "Pause rotation" : "Rotate component";
  }
  function pause() {
    ticket++;
    clearTimeout(timer);
    track?.pause();
    track = null;
    playing = false;
    play.textContent = "Play tour";
    play.setAttribute("aria-pressed","false");
    $("tour-play").textContent = "Play tour";
  }
  function run(i) {
    pause();
    if (i === parts.length) { closePanel(); studio.wave(true,"greeting"); return; }
    const key = ticket;
    playing = true;
    select(i);
    play.textContent = $("tour-play").textContent = "Pause";
    play.setAttribute("aria-pressed","true");
    const advance = delay => {
      if (key !== ticket) return;
      clearTimeout(timer);
      timer = setTimeout(() => run(i+1),delay);
    };
    const clip = lang+"-tour-"+parts[i].id;
    const yasmin = clip === "ar-tour-mic" && document.documentElement.hasAttribute("data-audition")
      && $("demo-voice").value === "yasmin";
    const url = yasmin ? (window.ECU_SAMPLES?.["mic-a"] || "/speech/ar-yasmin_mic.wav")
      : recordings?.[clip] || (document.documentElement.hasAttribute("data-narrated") ? "/speech/"+clip+".wav" : null);
    if (url && $("read-aloud").checked) {
      track = new Audio(url);
      track.onended = () => advance(700);
      track.onerror = () => advance(5100);
      track.play().catch(() => advance(5100));
      advance(25000);
    } else advance(5450);
  }
  function toggle() {
    stopSpeech();
    if (playing) pause();
    else run(step === parts.length-1 ? 0 : step);
  }
  function open() {
    stopSpeech();
    pause();
    select(0);
  }
  function close() {
    pause();
    stage.classList.remove("inspecting");
    studio.canvas.setAttribute("aria-label","Interactive robot. Drag to rotate. Home resets the view.");
    $("part-modes").hidden = true;
    if (studio.currentPart) studio.showView("default");
  }
  $("part-spin").onclick = () => {
    studio.turning = !studio.turning;
    studio.turnAt = performance.now();
    studio.schedule();
    syncSpin();
  };
  for (const b of document.querySelectorAll("[data-step]")) {
    b.onclick = () => { pause(); select(step + Number(b.dataset.step)); };
  }
  for (const b of panel.querySelectorAll("[data-tour-lang]")) b.onclick = () => {
    lang = b.dataset.tourLang;
    if (playing) run(step);
    else updateText();
  };
  for (const b of stage.querySelectorAll("[data-camera]")) b.addEventListener("click", () => {
    if (!panel.hidden) closePanel();
  },true);
  for (const b of [$("tour-play"),play]) b.onclick=toggle;
  $("stop").addEventListener("click", () => {
    if (!panel.hidden) { pause(); studio.turning=false; studio.finishTransition(); studio.schedule(); syncSpin(); }
  });
  $("model").addEventListener("pointerdown", () => { if (!panel.hidden) { pause(); studio.turning=false; syncSpin(); } });
  $("model").addEventListener("keydown", e => {
    if (e.key === "Home" && !panel.hidden) closePanel();
    if (!panel.hidden) requestAnimationFrame(syncSpin);
  });
  $("view-tools").addEventListener("click", () => requestAnimationFrame(syncSpin));
  studio.motion.addEventListener("change", syncSpin);
  stage.addEventListener("model-unavailable", () => { if (!panel.hidden) closePanel(); });
  document.addEventListener("visibilitychange", () => { if (document.hidden) pause(); });
  document.addEventListener("keydown", e => {
    if (panel.hidden || e.ctrlKey || e.altKey || e.metaKey) return;
    if (e.key === "PageDown" || e.key === "PageUp") {
      e.preventDefault(); pause(); select(step + (e.key === "PageDown" ? 1 : -1));
    }
  });
  $("part-note").textContent = recordings ? "Illustrative layout. Synthetic narration follows AR or EN." : "Illustrative layout. Actual module sizes and clearances need checking.";
  if (location.hash === "#parts") {
    const begin = () => openPanel();
    if (studio.gl) begin();
    else {
      const watcher = new MutationObserver(() => {
        if (!studio.gl) return;
        watcher.disconnect();
        begin();
      });
      watcher.observe(stage,{attributes:true,attributeFilter:["class"]});
    }
  }
  return {open, close, pause};
}

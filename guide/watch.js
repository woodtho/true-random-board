/* "Follow a roll": signals moving along the board's real copper tracks.
   window.SIGNALS (routes, from signals.py) and window.PLACES (part outlines, from positions.py) are added in front by build_guide.py.
   The number, the readings and the bits sent to the screen all come from sim-core.js, so they match the board's software. */
(function () {
  "use strict";
  const T = window.TRNG, $ = s => document.querySelector(s), box = $("#follow");
  if (!box) return;
  const NS = "http://www.w3.org/2000/svg", calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const el = (tag, at, into) => { const e = document.createElementNS(NS, tag); for (const k in at) e.setAttribute(k, at[k]); if (into) into.appendChild(e); return e; };
  const RED = "#ff7a66", AMBER = "#ffc24a", GREEN = "#59e08d", BLUE = "#6cc6ff", PINK = "#ff9ee0";
  const num = n => n.toLocaleString("en"), K = { noiseA: .03, noiseB: .03, turnA: .85, turnB: .85, volts12: 12.1, broken: "" };
  let R = null;                                              // the roll being followed

  async function newRoll() {
    const kind = $("#w-kind").value, sides = T.DICE.find(d => d[0] === kind)[1];
    let xs, ys;
    const r = new T.Roller(() => ([xs, ys] = T.gather(K, 512, Math.random() * 9)), () => K.volts12);
    const [dice, why] = await r.roll(sides, 1);
    if (why) return newRoll();
    return { kind, sides, n: dice[0], word: r.last.word, a: r.last.a[0], b: r.last.b[0], xs, ys, raw: T.gather({ ...K }, 512), lines: T.screens(kind, sides, 1, 0, dice)[0] };
  }
  /* what code.py's Screen class puts on the six wires for one letter: two halves, four bits each */
  const halves = ch => { const c = ch.charCodeAt(0); return [c >> 4, c & 15].map(n => n << 3 | 1 << 1); };
  const bits = (n, w) => n.toString(2).padStart(w, "0");
  const letters = () => (R.lines[0] + " ".repeat(16)).slice(0, 16) + (R.lines[1] + " ".repeat(16)).slice(0, 16);

  const SCENES = [
    { key: "battery", name: "Battery", colors: [RED, RED], tags: { J2: "Battery", F1: "Fuse", SW3: "Switch", D3: "D3", U1: "XIAO", U3: "5 V maker" },
      text: () => "<p>With the switch on, the battery's 3.7 volts goes through a fuse, then splits. One path keeps the <b>XIAO</b> running: that's the little computer. The other waits at the module that makes 5 volts.</p><p>D3 is a one-way valve. It stops USB power from pushing back into the battery.</p>",
      cap: "A steady 3.7 V: no information, just power.", draw: (g, t) => line(g, () => 3.7, 14, RED) },
    { key: "press", name: "You press ROLL", colors: [PINK], tags: { SW1: "ROLL", U1: "XIAO" },
      text: () => "<p>The XIAO holds this wire at 3.3 volts. Pressing ROLL connects it to ground, so it drops to zero. The XIAO looks at the wire about 30 times a second and notices the drop.</p>",
      cap: "The button's wire drops from 3.3 V to 0 V while you press.", draw: (g, t) => line(g, x => x > .35 && x < .75 ? 0 : 3.3, 14, PINK) },
    { key: "five", name: "Wake up", colors: [BLUE, RED, RED, RED], tags: { U1: "XIAO", U3: "5 V maker", PS1: "12 V maker", DS1: "Screen", U4: "U4" },
      text: () => "<p>To save the battery, everything else is off while the board sleeps. The XIAO sends an \"on\" signal to U3, which boosts the battery to <b>5 volts</b> for the screen, its helper chip U4, and the 12 volt converter.</p><p>If the board is already awake, this step is skipped.</p>",
      cap: "U3's output climbs from 0 V to 5 V.", draw: (g, t) => line(g, x => x < .3 ? 0 : 5 * (1 - Math.exp(-(x - .3) * 18)), 14, RED) },
    { key: "twelve", name: "12 volts", colors: [GREEN, RED, RED], tags: { PS1: "12 V maker", D1: "Light", Q1: "Q1", Q2: "Q2" },
      text: () => "<p>PS1 turns 5 volts into <b>12 volts</b>. That lights the green light, and pushes <b>backwards</b> on two ordinary transistors, Q1 and Q2.</p><p>The resistors on the way let only a trickle through, so the transistors aren't harmed. The big round capacitors smooth out ripples.</p>",
      cap: "About 12 V, and very steady. The board waits 0.7 seconds for it to settle.", draw: (g, t) => line(g, x => x < .2 ? 0 : 12 * (1 - Math.exp(-(x - .2) * 12)), 14, RED) },
    { key: "noise", name: "The noise", colors: [GREEN, AMBER], jitter: 1, tags: { Q1: "Noise A", Q2: "Noise B", C12: "C12", C22: "C22", U2: "Amplifier" },
      text: () => "<p>This is where the luck comes from. Pushed backwards, each transistor lets current through in tiny, unpredictable <b>avalanches</b>. It makes a hiss.</p><p>C12 and C22 block the steady voltage and let only the wobble through.</p>",
      cap: "Two tiny hisses, a few hundredths of a volt. A is green, B is yellow.", draw: (g, t) => hiss(g, t, 1) },
    { key: "amplify", name: "Make it bigger", colors: [GREEN, AMBER], jitter: 1.6, tags: { U2: "Amplifier", R17: "R17", R27: "R27", RV1: "Trimmer A", RV2: "Trimmer B", U1: "XIAO" },
      text: () => "<p>The hiss is too small to measure well, so the amplifier makes it about <b>ten times bigger</b>. The two trimmers set exactly how much.</p><p>Then each hiss goes down its own wire to the XIAO.</p>",
      cap: "The same hiss at the same scale, after the amplifier.", draw: (g, t) => hiss(g, t, T.gain(.85)) },
    { key: "check", name: "Check and mix", colors: [RED], pulse: "U1", tags: { U1: "XIAO", R3: "R3", PS1: "12 V maker" },
      text: () => "<p>The XIAO measures each hiss <b>512 times</b>. It checks that the 12 volts is there (R3 brings it a scaled-down copy), and that both hisses look healthy: here A is " + R.a.toFixed(2) + " V and B is " + R.b.toFixed(2) + " V.</p>" +
        "<p>Then it scrambles all 1,024 readings into one huge number, and takes a piece: <b>" + num(R.word) + "</b>.</p><p>Divide by " + num(R.sides) + ". The remainder is " + num(R.word % R.sides) + ". Add 1, and you get <b>" + num(R.n) + "</b>" + (T.spell(R.kind, R.n) !== "" + R.n ? ", which stands for <b>" + T.spell(R.kind, R.n) + "</b>" : "") + ".</p>",
      cap: "Each dot is one reading.", draw: dots },
    { key: "send", name: "Send it", colors: [GREEN, BLUE, PINK], tags: { U1: "XIAO", U4: "U4" },
      text: () => { const c = letters().trim()[0]; return "<p>The XIAO is running out of legs, so it sends the letters to U4 in single file, one <b>bit</b> (0 or 1) at a time.</p><ul><li><b class=ca>Data</b>: the 0 or 1</li><li><b class=cb>Clock</b>: \"here's the next one\"</li><li><b class=cc>Latch</b>: \"that's all eight, use them\"</li></ul><p>The first letter, <b>" + c + "</b>, is " + bits(c.charCodeAt(0), 8) + ". It travels in two halves, with a few extra control bits.</p>"; },
      cap: "Data, clock and latch for the first half of that letter.", draw: digital },
    { key: "draw", name: "On the screen", colors: [PINK, PINK, BLUE, BLUE, BLUE, BLUE], tags: { U4: "U4", DS1: "Screen plug" },
      text: () => "<p>U4 hands the bits to the screen <b>side by side</b>: four data wires, plus two that say \"this is a letter\" and \"read it now\". A lit wire is a 1.</p><p>Two handfuls of four bits make one letter. <span id=w-bits></span></p><p>The real board writes the whole screen in a blink.</p>",
      cap: "The six wires to the screen. Each letter needs two pulses on the bottom wire.", draw: six },
  ];
  const ABOUT = { SW1: "ROLL button. It connects its wire to ground while you press.", SW2: "WHAT button, printed DICE on the board. It picks what to roll.", SW4: "HOW MANY button. It picks 1 to 20. Hold it to go back to 1.", SW5: "MODIFY button, printed ADV/DIS on the board. It changes how a choice works, such as advantage for dice.", SW3: "ON/OFF switch, in the battery's wire.",
    U1: "The XIAO, a tiny computer. It runs the software, measures the noise and charges the battery.", U2: "The op-amp (MCP6022): two amplifiers in one chip, one for each hiss.", U3: "Step-up module. It turns the battery's 3.7 V into 5 V, and the XIAO can switch it off.", U4: "Shift register (74AHCT595). It takes bits in single file and hands them on side by side.",
    PS1: "Converter. It turns 5 V into 12 V for the noise transistors.", Q1: "Transistor, wired backwards. Its avalanches make noise A.", Q2: "Transistor, wired backwards. Its avalanches make noise B.", DS1: "The screen plugs in here.", J2: "The battery plugs in here.", F1: "Fuse. It cuts the power if something is shorted, and recovers after it cools.",
    D1: "Green light. It shows that the 12 V is there.", D2: "One-way valve for USB power.", D3: "One-way valve for battery power.", D4: "Protects the board if the battery is plugged in backwards.", RV1: "Trimmer. It sets how loud noise A is.", RV2: "Trimmer. It sets how loud noise B is.", RV3: "Trimmer. It sets the screen's contrast.",
    R1: "Limits the current through the green light.", R2: "With C2, it cleans ripples out of the 12 V.", R3: "With R4, it scales 12 V down to about 2 V so the XIAO can check it.", R4: "With R3, it scales 12 V down to about 2 V so the XIAO can check it.", R5: "With C4, it cleans the amplifier's power.",
    R6: "With R7, it makes a halfway voltage, so the hiss can swing both up and down.", R7: "With R6, it makes a halfway voltage, so the hiss can swing both up and down.", R10: "Keeps the 5 V off until the XIAO asks for it.", R31: "Limits the current for the screen's back light.", R17: "With C14, it smooths noise A and protects the XIAO's input.", R27: "With C24, it smooths noise B and protects the XIAO's input.",
    C2: "Stores charge to keep the 12 V smooth.", C12: "Blocks the steady voltage from Q1 and lets the hiss through.", C22: "Blocks the steady voltage from Q2 and lets the hiss through.", C14: "Smooths noise A just before it's measured.", C24: "Smooths noise B just before it's measured.", C3: "Steadies the 12 V check." };
  for (const [refs, why] of [[["R11", "R12"], "Lets a trickle of current through to Q1."], [["R21", "R22"], "Lets a trickle of current through to Q2."], [["R13", "R14"], "Sets the amplifier's input for noise A."], [["R23", "R24"], "Sets the amplifier's input for noise B."],
    [["R15", "R16", "C13"], "Helps set how much noise A is amplified."], [["R25", "R26", "C23"], "Helps set how much noise B is amplified."], [["C11"], "Smooths the 12 V for Q1."], [["C21"], "Smooths the 12 V for Q2."], [["C1", "C4", "C5", "C6", "C8", "C31"], "Stores a little charge to keep its supply steady."],
    [["TP1"], "Test pad: 12 V."], [["TP2"], "Test pad: noise A, amplified."], [["TP3"], "Test pad: noise B, amplified."], [["TP4"], "Test pad: ground."]]) refs.forEach(r => { ABOUT[r] = why; });

  /* --- the little graph --- */
  const cv = $("#w-scope"), g = cv.getContext("2d"), W = cv.width, H = cv.height;
  const text = (s, x, y, c) => { g.fillStyle = c; g.font = "600 20px system-ui"; g.fillText(s, x, y); };
  function line(g, f, top, c) {
    const y = v => H - 24 - v / top * (H - 50);
    g.strokeStyle = "rgba(255,255,255,.2)"; g.lineWidth = 1; g.beginPath(); g.moveTo(0, y(0)); g.lineTo(W, y(0)); g.stroke(); text("0 V", 8, H - 4, "#b9c7be");
    g.strokeStyle = c; g.lineWidth = 3; g.beginPath(); let hi = 0;
    for (let i = 0; i <= 320; i++) { const v = f(i / 320); hi = Math.max(hi, v); g.lineTo(i * W / 320, y(v)); }
    g.stroke(); text(hi.toFixed(1).replace(".0", "") + " V", 8, y(hi) - 8, c);
  }
  let shaken = -1, shake = [[], []];
  function hiss(g, t, gain) {
    if (Math.floor(t * 12) !== shaken) { shaken = Math.floor(t * 12); shake = T.gather({ ...K }, 200).map(v => Array.from(v, x => (x / T.VOLT - 1.58) / T.gain(.85))); }
    shake.forEach((d, j) => { g.strokeStyle = [GREEN, AMBER][j]; g.lineWidth = 2; g.beginPath(); d.forEach((v, i) => g.lineTo(i * W / 199, H * (.27 + .48 * j) - v * gain * 62)); g.stroke(); text("AB"[j], 8, H * (.27 + .48 * j) - 26, [GREEN, AMBER][j]); });
  }
  function dots(g, t) {
    const n = calm ? 512 : Math.min(512, Math.floor(t * 170));
    [R.xs, R.ys].forEach((d, j) => { g.fillStyle = [GREEN, AMBER][j]; for (let i = 0; i < n; i++) g.fillRect(i * W / 512, H * (.27 + .48 * j) - (d[i] / T.VOLT - 1.58) * 62, 3, 3); });
    text(n + " of 512", W - 130, H - 6, "#dfe9e2");
  }
  function digital(g, t) {
    const b = halves(letters().trim()[0])[0] | 4, slot = W / 9.4, now = calm ? 9 : (t * 2.2) % 11;
    const wave = (row, c, f, name) => { const y = 34 + row * 66; g.strokeStyle = c; g.lineWidth = 3; g.beginPath(); for (let i = 0; i <= 940; i++) { const x = i / 100; if (x > now) break; g.lineTo(x * slot, y + (f(x) ? 0 : 34)); } g.stroke(); text(name, 6, y - 8, c); };
    const s = bits(b, 8);
    wave(0, GREEN, x => x < 8 && s[Math.floor(x)] === "1", "Data  " + s.slice(0, Math.min(8, Math.floor(now + .5))).split("").join(" "));
    wave(1, BLUE, x => x < 8 && x % 1 > .4 && x % 1 < .8, "Clock"); wave(2, PINK, x => x > 8.3 && x < 8.8, "Latch");
  }
  const perLetter = .3, letterAt = t => calm ? 32 : Math.floor(Math.max(0, t - 1.6) / perLetter);
  const wiresAt = t => { const k = letterAt(t), f = (Math.max(0, t - 1.6) / perLetter % 1) * 2, h = halves(letters()[Math.min(k, 31)])[Math.floor(f)] | (f % 1 > .3 && f % 1 < .75 ? 4 : 0); return k >= 32 || t < 1.6 ? 0 : h; };
  function six(g, t) {
    [6, 5, 4, 3, 1, 2].forEach((b, row) => {
      const y = 12 + row * 34, c = b > 2 ? BLUE : PINK;
      g.strokeStyle = c; g.lineWidth = 2.5; g.beginPath();
      for (let i = 0; i <= 320; i++) g.lineTo(70 + i * (W - 70) / 320, y + (wiresAt(t - (320 - i) / 320 * 1.2) >> b & 1 ? 0 : 20));
      g.stroke(); text(["", "is letter", "read", "bit 1", "bit 2", "bit 3", "bit 4"][b].replace("is letter", "letter"), 4, y + 20, c);
    });
  }

  /* --- the board --- */
  const tagSize = 2.7;
  function tag(ref, words) {
    const [a, b, c, d] = window.PLACES[ref], w = words.length * tagSize * .56 + 1.2, h = tagSize * 1.25, x = Math.min(Math.max((a + c) / 2, w / 2 + .3), 99.7 - w / 2);
    const y = ref === "DS1" ? b - h / 2 - .2 : b < 4 || ref === "SW3" || ref === "R17" ? d + h / 2 + .2 : b - h / 2 - .2, G = $("#w-tags");
    el("rect", { x: a, y: b, width: c - a, height: d - b, rx: .7, class: "ring", "data-ref": ref }, G);
    el("rect", { x: x - w / 2, y: y - h / 2, width: w, height: h, rx: .6, class: "tag" }, G);
    el("text", { x, y: y + tagSize * .35, "font-size": tagSize }, G).textContent = words;
  }
  function route(points, color, into) {
    const d = "M" + points.map(p => p.join(" ")).join("L"), p = el("path", { d, stroke: color, class: "wire" }, into);
    return { p, len: p.getTotalLength(), color };
  }
  const cells = [], lcd = $("#w-lcd g");
  for (let i = 0; i < 32; i++) cells.push(el("text", { x: 26.4 + (i % 16) * 2.68, y: i < 16 ? 77 : 82.4, "font-size": 4.4 }, lcd));
  const show = s => cells.forEach((c, i) => { if (c.textContent !== s[i]) c.textContent = s[i]; });
  const pad = (a, b) => (a + " ".repeat(16)).slice(0, 16) + (b + " ".repeat(16)).slice(0, 16);

  const SPEED = 34;                                          // mm a second on the picture; really about 150,000 km a second
  let at = 0, t0 = 0, held = 0, playing = !calm, live = [], length = 0, seen = false;
  function scene(i) {
    at = i; t0 = performance.now(); held = 0; shaken = -1;
    const s = SCENES[i], old = $("#w-old"), now = $("#w-now");
    old.textContent = now.textContent = $("#w-tags").textContent = "";
    SCENES.slice(0, i).forEach(q => window.SIGNALS[q.key].forEach((r, j) => route(r, q.colors[j], old)));
    live = window.SIGNALS[s.key].map((r, j) => ({ ...route(r, s.colors[j], now), dots: Array.from({ length: 9 }, () => el("circle", { r: .75, class: "dot" }, now)) }));
    length = Math.max(...live.map(l => l.len)) / SPEED;
    for (const r in s.tags) tag(r, s.tags[r]);
    $("#w-title").textContent = i + 1 + ". " + s.name; $("#w-text").innerHTML = s.text(); $("#w-cap").textContent = s.cap;
    [...$("#w-steps").children].forEach((li, j) => { li.firstChild.setAttribute("aria-current", j === i ? "step" : "false"); });
    box.classList.toggle("lit", i >= 2);
    show(i < 2 ? pad("", "") : pad(R.kind, "Rolling..."));
  }
  function play(on) { const t = (performance.now() - t0) / 1000; if (on !== playing) { if (on) t0 = performance.now() - held * 1000; else held = t; } playing = on; $("#w-play").textContent = on ? "Pause" : "Play"; $("#w-play").setAttribute("aria-pressed", on); }
  async function begin() { R = await newRoll(); play(true); scene(0); }

  function frame() { requestAnimationFrame(frame); if (R && seen) step(); }
  function step() {
    const s = SCENES[at], t = playing ? (performance.now() - t0) / 1000 : held, still = calm;
    const wires = s.key === "draw" ? wiresAt(t) : 0;
    live.forEach((l, j) => {
      const head = still ? l.len : Math.min(l.len, t * SPEED), on = s.key !== "draw" || head < l.len || wires >> [1, 2, 3, 4, 5, 6][j] & 1;
      l.p.setAttribute("stroke-dasharray", head + " " + (l.len + 1)); l.p.style.opacity = on ? 1 : .3;
      l.dots.forEach((c, k) => {
        const gap = Math.max(14, l.len / 9), x = still ? l.len * (k + .5) / 9 : (t * SPEED - k * gap) % (Math.max(gap * 9, l.len));
        const ok = x > 0 && x < l.len && on; c.style.display = ok ? "" : "none";
        if (!ok) return;
        const q = l.p.getPointAtLength(x), w = s.jitter && !still ? s.jitter * (Math.random() - .5) : 0;
        c.setAttribute("cx", q.x + w); c.setAttribute("cy", q.y + w);
      });
    });
    if (s.pulse) { const q = $('#w-tags [data-ref="' + s.pulse + '"]'); q.style.fillOpacity = still ? .25 : .2 + .2 * Math.sin(t * 9); }
    if (s.key === "draw") {
      const k = letterAt(t), all = letters(), before = pad(R.kind, "Rolling...");
      show(all.slice(0, k) + before.slice(k));
      const ch = all[Math.min(k, 31)], spot = $("#w-bits");
      if (spot) spot.textContent = k < 32 && t > 1.6 ? "Now: " + (ch === " " ? "a space" : ch) + " = " + bits(ch.charCodeAt(0), 8).replace(/(....)/, "$1 ") : k >= 32 ? "Done!" : "";
    }
    g.fillStyle = "#0d1712"; g.fillRect(0, 0, W, H); s.draw(g, t);
    const need = Math.max(length + 2.5, s.key === "draw" ? 1.6 + 32 * perLetter + 2 : s.key === "check" ? 11 : 8);
    if (playing && !still && t > need) { if (at < SCENES.length - 1) scene(at + 1); else play(false); }
  }

  const about = r => { $("#w-about").innerHTML = r ? "<b>" + r + "</b> " + (ABOUT[r] || "") : ""; $("#w-part").value = r; document.querySelectorAll("#w-hit rect").forEach(q => q.classList.toggle("on", q.dataset.ref === r)); };
  Object.keys(window.PLACES).filter(r => ABOUT[r]).sort((a, b) => a.localeCompare(b, "en", { numeric: true })).forEach(r => {
    const [a, b, c, d] = window.PLACES[r];
    el("rect", { x: a, y: b, width: c - a, height: d - b, rx: .7, "data-ref": r }, $("#w-hit"));
    $("#w-part").add(new Option(r));
  });
  $("#w-svg").addEventListener("click", e => {               // the smallest part under the finger wins
    const p = new DOMPoint(e.clientX, e.clientY).matrixTransform($("#w-svg").getScreenCTM().inverse());
    const hit = Object.entries(window.PLACES).filter(([r, b]) => ABOUT[r] && p.x >= b[0] && p.x <= b[2] && p.y >= b[1] && p.y <= b[3]).sort((q, r) => (q[1][2] - q[1][0]) * (q[1][3] - q[1][1]) - (r[1][2] - r[1][0]) * (r[1][3] - r[1][1]))[0];
    if (hit) about(hit[0]);
  });
  $("#w-part").addEventListener("change", e => about(e.target.value));
  SCENES.forEach((s, i) => { const li = document.createElement("li"), b = document.createElement("button"); b.type = "button"; b.textContent = s.name; b.addEventListener("click", () => scene(i)); li.append(b); $("#w-steps").append(li); });
  $("#w-roll").addEventListener("click", begin);
  $("#w-kind").addEventListener("change", begin);
  $("#w-play").addEventListener("click", () => { if (!playing && at === SCENES.length - 1 && held > 12) begin(); else play(!playing); });
  $("#w-next").addEventListener("click", () => scene((at + 1) % SCENES.length));
  $("#w-back").addEventListener("click", () => scene((at + SCENES.length - 1) % SCENES.length));
  new IntersectionObserver(es => { const v = es[0].isIntersecting; if (v && !seen && R) scene(at); seen = v; }).observe(box);
  newRoll().then(r => { R = r; if (calm) { play(false); held = 99; } scene(0); });
  requestAnimationFrame(frame);
  window.WATCH = { step, scene, play, get roll() { return R; }, SCENES };
})();

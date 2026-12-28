/* The simulation's screen, buttons and noise display. Follows main() in software/code.py. */
(function () {
  "use strict";
  const T = window.TRNG, $ = s => document.querySelector(s), box = $("#sim");
  if (!box) return;
  const S = { on: false, five: false, busy: false, k: T.FIRST, count: 1, mode: 0, setup: false, long: [], step: 0, touched: 0, t: 0, run: 0, out: {}, kind: {} };
  const K = { noiseA: 0.030, noiseB: 0.030, turnA: 0.85, turnB: 0.85, volts12: 0, broken: "", battery: 3.95 };
  const now = () => performance.now() / 1000, wait = s => new Promise(r => setTimeout(r, s * 1000));
  const say = t => { $("#sim-say").textContent = t; };
  const cells = [...box.querySelectorAll(".lcd i")];
  const roller = new T.Roller(() => { S.t += 0.13; return T.gather(K, 512, S.t); }, () => K.volts12);

  function show(one, two = "") {
    const s = (one + " ".repeat(16)).slice(0, 16) + (two + " ".repeat(16)).slice(0, 16);
    cells.forEach((c, i) => {
      const n = s.charCodeAt(i);
      c.className = n < 8 ? "bat b" + n : ""; c.textContent = n < 8 ? "" : s[i];
    });
    $("#sim .lcd").setAttribute("aria-label", "Screen: " + one.replace(/[\x00-\x07]/g, "") + (two ? ", " + two : ""));
  }
  const picture = () => String.fromCharCode(T.level(K.battery));
  const low = () => K.battery < T.LOW;
  const chosen = () => { const [d, sides] = T.DICE[S.k], label = S.kind[d] || d; return [label, T.CASES[label] ? T.CASES[label].length : sides]; };
  function ready(note) {
    const [label, sides] = chosen();
    return [T.ends(T.title(label, S.count, S.mode), picture()), low() ? "LOW BATTERY" : note || T.prompt(label, sides, S.out)];
  }
  function power(on) { S.five = on; K.volts12 = on ? (K.broken === "v12" ? 4.6 : 12.1) : 0; box.classList.toggle("lit", on); if (!on) show(""); }
  async function wake(one, two) {
    const asleep = !S.five, run = S.run;
    if (asleep) power(true);
    show(one, two);
    if (asleep) await wait(T.WARM);
    return run === S.run;
  }
  async function start(k = T.FIRST) {
    const run = ++S.run, hold = $("#sim-hold").checked;
    Object.assign(S, { on: true, k, count: 1, mode: 0, long: [], step: 0, busy: true, setup: false, kind: { CODE: "CODE", "16 DIGITS": "16 DIGITS" }, out: Object.fromEntries(T.HATS.map(h => [h, []])) });
    box.classList.add("on");
    say("Switched on. The noise circuit warms up first.");
    if (!await wake("RANDOM DICE", "Warming up...")) return;
    await wait(0.6);
    if (run !== S.run) return;
    S.busy = false; S.touched = now();
    if (hold) { S.setup = true; $("#sim-hold").checked = false; say("Setting up: move the two NOISE sliders until both lines say GOOD, then press ROLL."); return; }
    show(...ready()); say("Ready. Press ROLL.");
  }
  function stop() { S.run++; Object.assign(S, { on: false, setup: false, busy: false }); box.classList.remove("on"); power(false); say("Switched off. Use the ON/OFF switch to start."); inside(null); }

  async function press(which) {
    if (!S.on) { say("It's switched off. Use the ON/OFF switch first."); return; }
    if (S.busy) return;
    S.touched = now();
    if (S.setup) { if (which === 0) { S.setup = false; show(...ready()); say("Done. The two sliders stay where you left them."); } return; }
    const asleep = !S.five; let note = "";
    S.long = []; S.step = 0;
    if (which === 0) {
      const [label, sides] = chosen(), m = T.group(label) ? 0 : S.mode, run = S.run;
      S.busy = true;
      if (!await wake(T.title(label, S.count, m), "Rolling...")) return;
      const [dice, why] = await T.play(roller, label, sides, S.count, m, S.out), left = S.out[label] && !why ? sides - S.out[label].length : null;
      await wait(0.35);
      if (run !== S.run) return;
      S.long = why ? [[why, "SEE THE GUIDE"]] : T.screens(label, sides, left === null && !T.HATS.includes(label) ? S.count : dice.length, m, dice, left);
      const all = [...new Set(S.long.map(l => l[0].trim()))], one = T.CASES[label] ? T.title(label, S.count, 0) + ": " + dice.map(d => T.spell(label, d)).join("") : label === T.PICK ? label + ": " + S.long.map((l, i) => dice.slice(i * T.LOTTO[0], (i + 1) * T.LOTTO[0]).join(" ")).join("; ") : label === "CARD" ? dice.map(d => T.spell(label, d)).join(", ") + (left === null ? "" : ", " + left + " left") : all.length > 1 ? S.long.map(l => l.join(" ")).join("; ") : all[0], two = all.length > 1 || T.CASES[label] || label === T.PICK || label === "CARD" ? "" : S.long.map(l => l[1]).join("");
      if (!S.long[0][1] && low()) S.long = [[S.long[0][0], "LOW BATTERY"]];
      show(...S.long[0]);
      S.busy = false; S.touched = now();
      inside(why ? null : dice, sides, why, label);
      say(why ? "No number: " + why + ". The noise failed its check, so the board won't guess." : "Rolled " + one.replace(/\s+/g, " ") + (two ? " (" + two + ")" : ""));
      if (!why) tally(label, sides, dice);
      return;
    }
    if (!asleep) {
      if (which === 1) S.k = (S.k + 1) % T.DICE.length;
      else if (which === 2) S.count = S.count % T.MOST + 1;
      else if (!T.group(T.DICE[S.k][0])) S.mode = (S.mode + 1) % 3;
      else {
        const label = T.DICE[S.k][0], hat = T.HATS.includes(label);
        if (S.kind[label]) S.kind[label] = T.TURN[S.kind[label]]; else note = T.swap(label, S.out);
        say(S.kind[label] ? { CODE: "Capital letters and digits.", code: "Small letters and digits.", Code: "Capitals, small letters and digits.", "Code!": "Capitals, small letters, digits and symbols.", "16 DIGITS": "Plus numbers only, 16 digits long.", "+-15 DIGITS": "Plus or minus, 15 digits long." }[S.kind[label]] : hat ? (S.out[label] ? "One " + (label === "CARD" ? "deck" : "hat") + ": it runs down until everything has come out." : "Everything goes back in before each roll.") : note ? "Repeats are allowed again." : S.out[label] ? "No repeats: nothing comes up twice until everything has." : "That button does nothing for " + label + ".");
      }
    } else say("That press woke it up. It changes nothing else.");
    S.busy = true; await wake(...ready(note)); S.busy = false;
  }

  /* what happened inside the last roll */
  function inside(dice, sides, why, label) {
    const el = $("#sim-inside"), r = roller.last;
    if (!dice && !why) { el.innerHTML = "<li>Roll once to see the steps.</li>"; return; }
    const v = x => x.toFixed(2) + " V", hex = [...(r.mix || []).slice(0, 6)].map(b => b.toString(16).padStart(2, "0")).join(" ");
    el.innerHTML = "<li><b>Listen.</b> 512 readings from each noise source. Strength: A " + v(r.a[0]) + ", B " + v(r.b[0]) + ".</li>" +
      (why ? "<li class=bad><b>Check.</b> Failed: " + why + ". It tried three times, then stopped. No number is shown.</li>"
        : "<li><b>Check.</b> 12 V is there, both sources are loud enough, neither is stuck or humming, and they don't match each other.</li>" +
          "<li><b>Mix.</b> All the readings go through SHA-256: <code>" + hex + " …</code></li>" +
          "<li><b>Pick.</b> " + r.word.toLocaleString("en") + " ÷ " + r.sides.toLocaleString("en") + " leaves " + (r.word % r.sides).toLocaleString("en") + ", plus 1 = <b>" + (r.word % r.sides + 1).toLocaleString("en") + "</b>" + (T.LONG[label] ? (label[0] === "+" ? " (1 means plus, 2 means minus)" : ", the first digit") + ". Then there's a separate dice for each digit" : label === T.PICK ? ", the first ball. Each ball drawn leaves one fewer for the next" : S.out[label] ? ". Skipping any already out, that's <b>" + T.spell(label, dice[0]) + "</b>" : T.spell(label, dice[0]) !== "" + dice[0] ? ", which stands for <b>" + T.spell(label, dice[0]) + "</b>" : "") + ".</li>");
  }
  /* how often each side has come up */
  let kept = { label: "", n: 0, c: [] };
  function tally(label, sides, dice) {
    const long = T.LONG[label];                          // for long numbers, count the digits after the first
    if (long) { sides = 10; dice = dice.flatMap(d => [...d.replace("-", "").slice(1)].map(x => +x + 1)); }
    if (kept.label !== label) kept = { label, n: 0, c: Array(sides <= 62 ? sides : label === "TIME" ? 24 : 20).fill(0) };
    dice.forEach(d => { kept.c[Math.floor((d - 1) * kept.c.length / sides)]++; kept.n++; });
    const top = Math.max(...kept.c, 1), fair = kept.n / kept.c.length, el = $("#sim-tally");
    const n = kept.c.length, dates = label.startsWith("DATE"), few = n < sides, every = label === "TIME" ? 6 : label === "CARD" ? 13 : 5;
    const name = i => long ? i : T.plain(label) ? T.spell(label, Math.floor(i * sides / n) + 1) : label === "COIN" ? ["Heads", "Tails"][i] : dates ? String(T.YEARS[0] + Math.floor(i * (T.YEARS[1] + 1 - T.YEARS[0]) / n)) : label === "TIME" ? T.clock(i * 60 + 1).replace(":00", "")
      : label === "WORD" ? T.spell(label, Math.floor(i * sides / n) + 1)[0] : label === "CARD" ? T.spell(label, i + 1) : label === "NAME" || label === "8 BALL" ? T.spell(label, i + 1) : T.group(label) > 1 && label !== T.PICK ? T.spell(label, Math.floor(i * sides / n) + 1).slice(0, 3) : few ? Math.floor(i * sides / n) + 1 : i + 1;
    el.innerHTML = kept.c.map((c, i) => '<span title="' + name(i) + ": " + c + '"><i style="height:' + (100 * c / top) + '%"></i><em>' + ((few || n > 36) && i % every ? "" : label === "CARD" ? name(i).split(" OF ")[1][0] : label === "NAME" || label === "8 BALL" ? i + 1 : name(i).toLocaleString("en")) + "</em></span>").join("") +
      '<b style="bottom:calc(18px + (100% - 18px) * ' + (fair / top) + ')"></b>';
    $("#sim-tally-t").textContent = kept.n + (long ? " digits" : kept.n === 1 ? " result" : " results") + " with " + label + ". The line is a perfectly even spread.";
  }

  /* controls */
  let timer, held = false;
  box.querySelectorAll("[data-key]").forEach(b => {
    b.addEventListener("click", () => { if (held) { held = false; return; } press(+b.dataset.key); });
    if (b.dataset.key !== "1" && b.dataset.key !== "2") return;       // holding WHAT jumps to the next group, and HOW MANY goes back to 1
    b.addEventListener("pointerdown", () => { held = false; clearTimeout(timer); timer = setTimeout(async () => {
      held = true;
      if (!S.on || S.busy || S.setup || !S.five) return;
      const many = b.dataset.key === "2"; if (many) S.count = 1; else S.k = T.jump(S.k);
      S.long = []; S.step = 0; S.touched = now(); show(...ready());
      say(many ? "Back to 1." : "Jumped to " + ["dice", "plain numbers", "dates and times", "words and letters", "cards and games"][T.group(T.DICE[S.k][0])] + ".");
    }, T.HOLD * 1000); });
    for (const e of ["pointerup", "pointerleave", "pointercancel"]) b.addEventListener(e, () => { clearTimeout(timer); if (e !== "pointerup") held = false; });
    b.addEventListener("contextmenu", e => e.preventDefault());
  });
  $("#sim-power").addEventListener("click", () => { S.on ? stop() : start(); $("#sim-power").setAttribute("aria-checked", S.on); });
  $("#sim-a").addEventListener("input", e => { K.turnA = e.target.value / 100; });
  $("#sim-b").addEventListener("input", e => { K.turnB = e.target.value / 100; });
  $("#sim-c").addEventListener("input", e => box.style.setProperty("--ink", e.target.value / 100));
  $("#sim-broken").addEventListener("change", e => {
    K.broken = e.target.value; K.battery = K.broken === "low" ? 3.45 : 3.95;
    if (S.five) K.volts12 = K.broken === "v12" ? 4.6 : 12.1;
    if (S.on && !S.busy && !S.setup) { S.long = []; show(...ready()); }
    say(K.broken ? "Now press ROLL and see what the board does." : "All repaired.");
  });
  $("#sim-many").addEventListener("click", async () => {
    if (!S.on || S.busy || S.setup) { say(S.on ? "Finish what it's doing first." : "It's switched off. Use the ON/OFF switch first."); return; }
    const [label, sides] = chosen(); S.busy = true;
    for (let n = 0; n < 500;) { const [d, why] = await T.play(roller, label, sides, 10, 0, S.out[label] ? { [label]: [] } : {}); if (why) { S.busy = false; press(0); return; } tally(label, sides, d.slice(0, 500 - n)); n += d.length; }
    S.busy = false; S.touched = now(); say("500 more results added to the chart.");
  });
  box.querySelectorAll("[data-view]").forEach(b => b.addEventListener("click", () => {
    $("#sim .stage").dataset.show = b.dataset.view;
    box.querySelectorAll("[data-view]").forEach(q => q.setAttribute("aria-pressed", q === b));
  }));
  document.querySelectorAll("[data-try]").forEach(b => b.addEventListener("click", () => {
    const t = b.dataset.try, sel = $("#sim-broken");
    if (S.on) stop();
    sel.value = ["q1", "hum", "copy", "v12", "low"].includes(t) ? t : ""; sel.dispatchEvent(new Event("change"));
    if (t === "setup") { for (const [id, v] of [["#sim-a", 30], ["#sim-b", 55]]) { $(id).value = v; $(id).dispatchEvent(new Event("input")); } $("#sim-hold").checked = true; }
    $("#try").scrollIntoView(); start(Math.max(0, T.DICE.findIndex(d => d[0] === t)) || T.FIRST); $("#sim-power").setAttribute("aria-checked", "true");
  }));

  /* the two noise traces, and the board's own clockwork */
  const cv = $("#sim-scope"), g = cv.getContext("2d"), calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let lastDraw = 0, lastSetup = 0;
  function draw(t) {
    if (t - lastDraw > (calm ? 1000 : 70)) {
      lastDraw = t; S.t += 0.07;
      const css = getComputedStyle(box), w = cv.width, h = cv.height, [xs, ys] = T.gather(K, 180, S.t);
      g.fillStyle = css.getPropertyValue("--scope"); g.fillRect(0, 0, w, h);
      [[xs, "--trace-a", 0], [ys, "--trace-b", h / 2]].forEach(([d, c, y0], j) => {
        g.strokeStyle = "rgba(255,255,255,.14)"; g.beginPath(); g.moveTo(0, y0 + h / 4); g.lineTo(w, y0 + h / 4); g.stroke();
        g.strokeStyle = css.getPropertyValue(c); g.lineWidth = 2; g.beginPath();
        if (S.five) d.forEach((v, i) => g.lineTo(i * w / 179, y0 + h / 2 * (1 - v / T.VOLT / 3.16) * .94 + h * .015));
        g.stroke(); g.fillStyle = css.getPropertyValue(c); g.font = "600 22px system-ui"; g.fillText("AB"[j], 10, y0 + 26);
      });
    }
    const n = now();
    if (S.setup && n - lastSetup > 0.3) {
      lastSetup = n;
      const word = m => m[1] > T.CLIPPED || m[0] > T.LOUD ? "TOO LOUD" : m[0] < 2 * T.QUIET ? "TURN UP" : "GOOD";
      const l = T.gather(K, 512, S.t).map((x, i) => { const m = T.measure(x); return T.ends("AB"[i] + " " + word(m), m[0].toFixed(2) + "V"); });
      if (!(10.5 < K.volts12 && K.volts12 < 15)) l[0] = "12V IS " + K.volts12.toFixed(1) + "V";
      show(...l);
    } else if (S.on && S.five && !S.busy && !S.setup) {
      if (n - S.touched > T.SLEEP) { power(false); say("Asleep after a minute without a press. Any button wakes it."); }
      else if (S.long.length > 1 && n - S.touched > 2.5 * (S.step + 1)) { S.step++; show(...S.long[S.step % S.long.length]); }
    }
    requestAnimationFrame(draw);
  }
  show(""); inside(null); requestAnimationFrame(draw);
  window.SIM = { S, K, press, start, stop };
})();

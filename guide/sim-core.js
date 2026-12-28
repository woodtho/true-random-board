/* The board's software (software/code.py), translated for the browser. guide/test_sim.py checks that both give the same answers.
   The noise is simulated: random numbers from the browser's own generator stand in for the two transistors. */
(function (root) {
  "use strict";
  const DICE = [["D4", 4], ["D6", 6], ["D8", 8], ["D10", 10], ["D12", 12], ["D20", 20], ["D100", 100], ["COIN", 2],
    ["1 to 10", 10], ["1 to 100", 100], ["1 to 1000", 1000], ["1 to 1000000", 1000000],
    ["-10 to 10", 21], ["-100 to 100", 201], ["-999 to 999", 1999], ["16 DIGITS", 9e15]];
  const LONG = { "16 DIGITS": [9, ...Array(15).fill(10)], "+-15 DIGITS": [2, 9, ...Array(14).fill(10)] };
  const TURN = { CODE: "code", code: "Code", Code: "Code!", "Code!": "CODE", "16 DIGITS": "+-15 DIGITS", "+-15 DIGITS": "16 DIGITS" };
  const YEARS = [2000, 2099], CLOCK = 12, HOLD = 0.6;
  const DAYS = ["MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY"];
  const MONTHS = ["JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE", "JULY", "AUGUST", "SEPTEMBER", "OCTOBER", "NOVEMBER", "DECEMBER"];
  const div = (a, b) => Math.floor(a / b);
  const before = year => { const y = year - 1; return y * 365 + div(y, 4) - div(y, 100) + div(y, 400); };
  const SPAN = before(YEARS[1] + 1) - before(YEARS[0]);
  const CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", CASES = { CODE: CHARS, code: CHARS.toLowerCase(), Code: CHARS + [...CHARS.toLowerCase()].filter(c => !CHARS.includes(c)).join("") };
  CASES["Code!"] = CASES.Code + "!#$%()*+-/:;=?@[]_";
  const lines = (web, file) => (web || require("fs").readFileSync(__dirname + "/../software/" + file, "utf8")).split("\n").map(w => w.trim().toUpperCase()).filter(Boolean);
  const LISTS = { WORD: lines(root.WORDLIST, "words.txt"), NAME: lines(root.NAMELIST, "names.txt") }, LOTTO = [6, 49];
  const RANKS = ["ACE", "2", "3", "4", "5", "6", "7", "8", "9", "10", "JACK", "QUEEN", "KING"], SUITS = ["SPADES", "HEARTS", "DIAMONDS", "CLUBS"];
  const BALL = ["YES", "OH YES", "FOR SURE", "YES DEFINITELY", "LOOKS GOOD", "GO FOR IT", "I THINK SO", "COUNT ON IT", "NO", "NOPE", "NO WAY", "NOT A CHANCE", "I DOUBT IT", "BETTER NOT", "NOT THIS TIME", "DREAM ON",
    "MAYBE", "ASK AGAIN", "HARD TO SAY", "TOO SOON TO SAY"];
  const DATES = [["DATE", SPAN], ["TIME", 1440], ["DATE+TIME", SPAN * 1440], ["WEEKDAY", 7], ["MONTH", 12]];
  const LETTERS = [["WORD", LISTS.WORD.length], ["CODE", CHARS.length], ["LETTER", 26]];
  const PICK = "LOTTO " + LOTTO.join("/"), HATS = ["CARD", "NAME"];
  const GAMES = [["CARD", 52], ["NAME", LISTS.NAME.length], ["8 BALL", BALL.length], [PICK, LOTTO[1]]];
  DICE.push(...DATES, ...LETTERS, ...GAMES);
  const FIRST = 1, MOST = 20, SAMPLES = 512, QUIET = 0.06, LOUD = 0.60, CLIPPED = 0.02, SLEEP = 60, WARM = 0.7, LOW = 3.5, FULL = 4.1;
  const VOLT = 65535 / 3.3, MODES = ["", "ADV", "DIS"];
  const C = root.crypto || require("crypto").webcrypto;

  function measure(xs) {
    let n = xs.length, s = 0, q = 0, d = 0, clip = 0, last = xs[0], most = 0;
    const seen = new Array(256).fill(0), lo = Math.floor(0.06 * VOLT), hi = Math.floor(3.05 * VOLT);
    for (const x of xs) { s += x; q += x * x; d += (x - last) * (x - last); last = x; if (x < lo || x > hi) clip++; seen[x >> 8]++; }
    const v = n * q - s * s;
    most = Math.max(...seen);
    return [Math.sqrt(v) / n / VOLT, clip / n, v ? 1 - n * d / (2 * v) : 1, most / n];
  }
  function alike(xs, ys) {
    let n = xs.length, sx = 0, sy = 0, xx = 0, yy = 0, xy = 0;
    for (let i = 0; i < n; i++) { const x = xs[i], y = ys[i]; sx += x; sy += y; xx += x * x; yy += y * y; xy += x * y; }
    const vx = n * xx - sx * sx, vy = n * yy - sy * sy;
    return vx && vy ? Math.abs(n * xy - sx * sy) / (Math.sqrt(vx) * Math.sqrt(vy)) : 1;
  }
  function fault(xs, ys, v12) {
    if (!(10.5 < v12 && v12 < 15)) return "12V IS " + v12.toFixed(1) + "V";
    for (const [name, v] of [["A", xs], ["B", ys]]) {
      const [rms, clip, slow, same] = measure(v);
      if (rms < QUIET) return name + " TOO QUIET";
      if (clip > CLIPPED || rms > LOUD) return name + " TOO LOUD";
      if (slow > 0.8) return name + " IS HUMMING";
      if (same > 0.25) return name + " IS STUCK";
    }
    return alike(xs, ys) > 0.5 ? "A COPIES B" : null;
  }
  const sha = async (...parts) => {
    const all = new Uint8Array(parts.reduce((n, p) => n + p.byteLength, 0));
    let at = 0;
    for (const p of parts) { all.set(new Uint8Array(p.buffer || p, p.byteOffset || 0, p.byteLength), at); at += p.byteLength; }
    return new Uint8Array(await C.subtle.digest("SHA-256", all));
  };
  class Roller {
    constructor(gather, volts12) { this.gather = gather; this.volts12 = volts12; this.pool = new Uint8Array(32); this.last = null; }
    async refill() {
      let why;
      for (let k = 0; k < 3; k++) {
        const [xs, ys] = this.gather();
        why = fault(xs, ys, this.volts12());
        this.last = { a: measure(xs), b: measure(ys), same: alike(xs, ys), why };
        if (!why) { this.pool = this.last.mix = await sha(this.pool, xs, ys); return null; }
      }
      return why;
    }
    roll(sides, count) { return this.pick(Array(count).fill(sides)); }
    async pick(sides) {
      const why = await this.refill();
      if (why) return [null, why];
      const out = []; this.last.sides = sides[0];
      for (let block = 0; ; block++) {
        const w = new DataView((await sha(new Uint8Array([block]), this.pool)).buffer);
        for (let i = 0; i < 32; i += 4) {
          const v = w.getUint32(i), s = sides[out.length];
          if (v < Math.floor(4294967296 / s) * s) {
            if (!out.length) this.last.word = v;
            out.push(v % s + 1);
            if (out.length === sides.length) { this.pool = await sha(new TextEncoder().encode("next"), this.pool); return [out, null]; }
          }
        }
      }
    }
  }
  function draw(rolls, gone) {
    const now = [];
    for (let n of rolls) { for (const g of [...gone, ...now].sort((a, b) => a - b)) if (n >= g) n++; now.push(n); }
    return now;
  }
  async function play(roller, label, sides, count, mode, out) {
    if (HATS.includes(label) && !out[label]) out = { [label]: [] };
    if (label === PICK) {
      const [balls, top] = LOTTO, all = [], [dice, why] = await roller.pick(Array.from({ length: balls * count }, (_, i) => top - i % balls));
      if (why) return [null, why];
      for (let t = 0; t < dice.length; t += balls) all.push(...draw(dice.slice(t, t + balls), []).sort((a, b) => a - b));
      return [all, null];
    }
    if (LONG[label]) {
      const size = LONG[label].length, minus = label[0] === "+" ? 1 : 0, all = [], [dice, why] = await roller.pick(Array(count).fill(LONG[label]).flat());
      if (why) return [null, why];
      for (let t = 0; t < dice.length; t += size) { const d = dice.slice(t + minus, t + size); all.push((minus && dice[t] === 2 ? "-" : "") + d[0] + d.slice(1).map(n => n - 1).join("")); }
      return [all, null];
    }
    if (!out[label]) return roller.roll(sides, count * (mode ? 2 : 1));
    const gone = out[label].length < sides ? out[label] : [], left = sides - gone.length;
    let [dice, why] = await roller.pick(Array.from({ length: Math.min(count, left) }, (_, i) => left - i));
    if (why) return [null, why];
    dice = draw(dice, gone); out[label] = [...gone, ...dice];
    return [dice, null];
  }
  function swap(label, out) {
    if (out[label]) { delete out[label]; return HATS.includes(label) ? "" : "REPEATS ALLOWED"; }
    if (group(label) < 4 || HATS.includes(label)) out[label] = [];
    return "";
  }
  function prompt(label, sides, out) {
    if (CASES[label]) return { CODE: "UPPERCASE", code: "lowercase", Code: "Mixed case", "Code!": "+Symbols" }[label] + ": ROLL";
    if (LONG[label]) return label[0] === "+" ? "+ OR -: ROLL" : "+ ONLY: ROLL";
    if (HATS.includes(label)) return out[label] ? (sides - out[label].length || sides) + " LEFT: ROLL" : label === "CARD" ? "NEW DECK: ROLL" : "FULL HAT: ROLL";
    return out[label] ? "NO REPEATS: ROLL" : "Press ROLL";
  }
  const ends = (l, r) => l + " ".repeat(Math.max(1, 16 - l.length - r.length)) + r;
  const plain = label => label.includes(" to ") || label in LONG;
  const group = label => plain(label) ? 1 : CASES[label] ? 3 : DATES.some(d => d[0] === label) ? 2 : LETTERS.some(d => d[0] === label) ? 3 : GAMES.some(d => d[0] === label) ? 4 : 0;
  function jump(k) { const was = group(DICE[k][0]); while (group(DICE[k][0]) === was) k = (k + 1) % DICE.length; return k; }
  function date(n) {
    let year = YEARS[0], month = 0; n--;
    const week = DAYS[(before(year) + n) % 7], size = y => before(y + 1) - before(y);
    while (n >= size(year)) n -= size(year++);
    for (const d of [31, 28 + size(year) - 365, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]) { if (n < d) break; n -= d; month++; }
    return week.slice(0, 3) + " " + (n + 1) + " " + MONTHS[month].slice(0, 3) + " " + year;
  }
  function clock(n) {
    const h = div(n - 1, 60), m = String((n - 1) % 60).padStart(2, "0");
    return CLOCK === 24 ? String(h).padStart(2, "0") + ":" + m : (h % 12 || 12) + ":" + m + (h > 11 ? " PM" : " AM");
  }
  function spell(label, n) {
    if (LONG[label]) return n;
    if (plain(label)) return "" + (parseInt(label) + n - 1);
    if (label === "DATE") return date(n);
    if (label === "TIME") return clock(n);
    if (label === "DATE+TIME") return date(div(n - 1, 1440) + 1) + " " + clock((n - 1) % 1440 + 1);
    if (LISTS[label]) return LISTS[label][n - 1];
    if (label === "CARD") return RANKS[(n - 1) % 13] + " OF " + SUITS[div(n - 1, 13)];
    if (label === "8 BALL") return BALL[n - 1];
    if (CASES[label]) return CASES[label][n - 1];
    return label === "WEEKDAY" ? DAYS[n - 1] : label === "MONTH" ? MONTHS[n - 1] : label === "LETTER" ? String.fromCharCode(64 + n) : "" + n;
  }
  const short = n => { const r = RANKS[(n - 1) % 13]; return (/\d/.test(r) ? r : r[0]) + SUITS[div(n - 1, 13)][0]; };
  function title(label, count, mode) {
    if (plain(label) || label === "8 BALL" || label === PICK) return count === 1 ? label : count + "x " + label;
    if (CASES[label]) return label + ", " + count + " LONG";
    if (group(label)) return count === 1 ? label : count + " " + label + "S";
    const s = count === 1 ? label : label === "COIN" ? count + " COINS" : count + label;
    return s + (mode ? " " + MODES[mode] : "");
  }
  function result(label, sides, count, mode, dice) {
    const sets = [], name = title(label, count, mode);
    for (let i = 0; i < dice.length; i += count) sets.push(dice.slice(i, i + count));
    if (label === "CARD" && count > 1) return [name, dice.map(short).join(" ")];
    if (group(label)) return [name, dice.map(v => spell(label, v)).join(CASES[label] ? "" : ", ")];
    const pick = v => mode < 2 ? Math.max(...v) : Math.min(...v);
    if (label === "COIN") {
      const heads = sets.map(s => s.filter(v => v === 1).length), best = pick(heads);
      if (count === 1) return [ends(name, best ? "HEADS" : "TAILS"), mode ? heads.map(h => h ? "HEADS" : "TAILS").join(" and ") : ""];
      return [ends(name, best + "H"), mode ? heads.join(" and ") + " HEADS" : dice.map(v => v === 1 ? "H" : "T").join(" ")];
    }
    const totals = sets.map(s => s.reduce((a, b) => a + b, 0)), best = pick(totals);
    if (mode) return [ends(name, "" + best), totals.join(" and ")];
    if (count === 1) return [ends(name, "" + best), ""];
    const total = "Total " + best;
    return [ends(name, name.length + total.length < 16 ? total : "" + best), dice.join("+")];
  }
  function pages(s) {
    const sep = s.includes("+") ? "+" : s.includes(",") ? ", " : " ", out = [""], parts = s.split(sep);
    parts.forEach((word, i) => {
      if (i < parts.length - 1) word += sep;
      if (out[out.length - 1] && (out[out.length - 1] + word).trimEnd().length > 16) out.push("");
      out[out.length - 1] += word;
    });
    return out;
  }
  function screens(label, sides, count, mode, dice, left) {
    const tail = left == null ? "" : left + " LEFT";
    if (label === "CARD" && count === 1) { const [rank, suit] = spell(label, dice[0]).split(" OF "); return [[rank + " OF", tail ? ends(suit, tail) : suit]]; }
    if (CASES[label]) {
      const [one, two] = result(label, sides, count, mode, dice), out = [];
      if (count <= 16) return [[one, two]];
      for (let i = 0; i < count; i += 32) out.push([two.slice(i, i + 16), two.slice(i + 16, i + 32)]);
      return out;
    }
    if (label === PICK) {
      const out = [], balls = LOTTO[0], half = div(balls + 1, 2);
      for (let t = 0; t < dice.length; t += balls) {
        const nums = dice.slice(t, t + balls).map(n => String(n).padStart(2));
        out.push([ends(nums.slice(0, half).join(" "), count > 1 ? "#" + (t / balls + 1) : LOTTO.join("/")), nums.slice(half).join(" ")]);
      }
      return out;
    }
    if (label !== "DATE" && label !== "DATE+TIME") { let [one, two] = result(label, sides, count, mode, dice); if (tail && one.length + tail.length < 16) one = ends(one, tail); return pages(two).map(p => [one, p]); }
    return dice.map((v, i) => {
      let one = title(label, count, mode), two = spell(label, v);
      if (label === "DATE+TIME") { one = date(div(v - 1, 1440) + 1); two = clock((v - 1) % 1440 + 1); if (count > 1) one = one.slice(4); }
      return [count > 1 ? ends(one, "#" + (i + 1)) : one, two];
    });
  }
  const level = v => Math.max(0, Math.min(4, Math.trunc((v - LOW) / (FULL - LOW) * 4 + 0.5)));

  /* --- the pretend circuit --- */
  let spare = [];
  function gauss() {
    if (!spare.length) {
      const u = C.getRandomValues(new Uint32Array(512));
      for (let i = 0; i < 512; i += 2) {
        const r = Math.sqrt(-2 * Math.log((u[i] + 1) / 4294967297)), a = 2 * Math.PI * u[i + 1] / 4294967296;
        spare.push(r * Math.cos(a), r * Math.sin(a));
      }
    }
    return spare.pop();
  }
  const gain = turn => 1 + 10000 / (470 + 5000 * (1 - turn));       // R15 and R16 with RV1; turn 0 to 1 = quietest to loudest
  const adc = v => Math.max(0, Math.min(65535, Math.trunc(Math.max(0.01, Math.min(3.16, v)) * VOLT)));
  function gather(c, n = SAMPLES, t0 = 0) {
    const xs = new Uint16Array(n), ys = new Uint16Array(n), on = c.volts12 > 9;
    for (let i = 0; i < n; i++) {
      const hum = Math.sin(2 * Math.PI * 60 * (t0 + i * 120e-6));
      const a = on ? c.noiseA * gauss() : 0.0002 * gauss(), b = on ? c.noiseB * gauss() : 0.0002 * gauss();
      let va = gain(c.turnA) * (c.broken === "q1" ? 0.0002 * gauss() : c.broken === "hum" ? 0.045 * hum + 0.0008 * gauss() : a);
      let vb = gain(c.turnB) * (c.broken === "copy" ? a * 0.95 + b * 0.1 : b);
      xs[i] = adc(1.58 + va); ys[i] = adc(1.58 + vb);
    }
    return [xs, ys];
  }
  const api = { LONG, TURN, CASES, prompt, HATS, PICK, LOTTO, play, swap, draw, short, YEARS, CLOCK, HOLD, group, jump, spell, clock, screens, DICE, FIRST, MOST, SLEEP, WARM, LOW, FULL, QUIET, LOUD, CLIPPED, VOLT, measure, alike, fault, Roller, ends, plain, title, result, pages, level, gather, gain };
  if (typeof module !== "undefined") module.exports = api; else root.TRNG = api;
})(typeof window !== "undefined" ? window : globalThis);
